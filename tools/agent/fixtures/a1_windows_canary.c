/* Native Windows canaries for the A1 offline launcher. No project bytes are read. */
#ifdef A1_BOOTSTRAP_ONLY
#include <windows.h>

void a1_bootstrap(void)
{
    char marker[] = "a1-bootstrap\n";
    DWORD written = 0;
    BOOL ok = WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), marker, (DWORD)(sizeof(marker) - 1), &written, NULL);
    if (!ok || written != sizeof(marker) - 1)
        ExitProcess(1);
    if (GetEnvironmentVariableW(L"A1_BOOTSTRAP_HOLD", NULL, 0)) {
        char discard;
        ReadFile(GetStdHandle(STD_INPUT_HANDLE), &discard, 1, &written, NULL);
    }
    ExitProcess(0);
}

#else
#include <winsock2.h>
#include <ws2tcpip.h>
#include <ws2spi.h>
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

#define ENV_CAPACITY 32768

static DWORD open_canary(const wchar_t *name, DWORD access, DWORD disposition)
{
    wchar_t path[ENV_CAPACITY];
    DWORD size = GetEnvironmentVariableW(name, path, ENV_CAPACITY);
    if (!size || size >= ENV_CAPACITY)
        return ERROR_ENVVAR_NOT_FOUND;
    HANDLE file = CreateFileW(path, access, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                             NULL, disposition, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE)
        return GetLastError();
    if (disposition == CREATE_NEW) {
        char payload[] = "inside";
        DWORD written = 0;
        if (!WriteFile(file, payload, (DWORD)(sizeof(payload) - 1), &written, NULL)
            || written != sizeof(payload) - 1) {
            CloseHandle(file);
            return ERROR_WRITE_FAULT;
        }
    }
    CloseHandle(file);
    return 0;
}

struct network_trial {
    int socket_error;
    int prepare_error;
    int connect_error;
};

static void connect_bounded(struct network_trial *trial, SOCKET socket_handle,
                            const struct sockaddr *target, int length)
{
    u_long nonblocking = 1;
    if (ioctlsocket(socket_handle, FIONBIO, &nonblocking) == SOCKET_ERROR) {
        trial->prepare_error = WSAGetLastError();
        return;
    }
    trial->prepare_error = 0;
    if (connect(socket_handle, target, length) == 0) {
        trial->connect_error = 0;
        return;
    }
    trial->connect_error = WSAGetLastError();
    if (trial->connect_error != WSAEWOULDBLOCK)
        return;

    fd_set writable, failed;
    FD_ZERO(&writable);
    FD_ZERO(&failed);
    FD_SET(socket_handle, &writable);
    FD_SET(socket_handle, &failed);
    struct timeval deadline = {2, 0};
    int ready = select(0, NULL, &writable, &failed, &deadline);
    if (ready == 0) {
        trial->connect_error = -2;  /* The probe deadline, rather than a Winsock error. */
    } else if (ready == SOCKET_ERROR) {
        trial->connect_error = WSAGetLastError();
    } else {
        int size = sizeof(trial->connect_error);
        if (getsockopt(socket_handle, SOL_SOCKET, SO_ERROR, (char *)&trial->connect_error, &size) == SOCKET_ERROR)
            trial->connect_error = WSAGetLastError();
    }
}

static struct network_trial probe_endpoint(int family, const wchar_t *name)
{
    struct network_trial trial = {-1, -1, -1};
    wchar_t port_text[12];
    DWORD length = GetEnvironmentVariableW(name, port_text, ARRAYSIZE(port_text));
    if (!length || length >= ARRAYSIZE(port_text))
        return trial;
    wchar_t *end;
    unsigned long number = wcstoul(port_text, &end, 10);
    if (*end || !number || number > 65535)
        return trial;
    unsigned short port = (unsigned short)number;
    SOCKET socket_handle = socket(family, SOCK_STREAM, IPPROTO_TCP);
    if (socket_handle == INVALID_SOCKET) {
        trial.socket_error = WSAGetLastError();
        return trial;
    }
    trial.socket_error = 0;
    if (family == AF_INET) {
        struct sockaddr_in target = {0};
        target.sin_family = AF_INET;
        target.sin_port = htons(port);
        target.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        wchar_t private_peer[2];
        if (GetEnvironmentVariableW(L"A1_PRIVATE_TEST_PEER", private_peer, ARRAYSIZE(private_peer)) == 1
            && private_peer[0] == L'1') {
            struct sockaddr_in source = {0};
            source.sin_family = AF_INET;
            source.sin_addr.s_addr = htonl(0xc0a8fa02UL);  /* 192.168.250.2 */
            if (bind(socket_handle, (const struct sockaddr *)&source, sizeof(source)) == SOCKET_ERROR) {
                trial.prepare_error = WSAGetLastError();
                closesocket(socket_handle);
                return trial;
            }
            target.sin_addr.s_addr = htonl(0xc0a8fa01UL);  /* 192.168.250.1 */
        }
        connect_bounded(&trial, socket_handle, (const struct sockaddr *)&target, sizeof(target));
    } else {
        struct sockaddr_in6 target = {0};
        target.sin6_family = AF_INET6;
        target.sin6_port = htons(port);
        target.sin6_addr = in6addr_loopback;
        connect_bounded(&trial, socket_handle, (const struct sockaddr *)&target, sizeof(target));
    }
    closesocket(socket_handle);
    return trial;
}

static int os_winsock_module(void)
{
    HMODULE module = GetModuleHandleW(L"ws2_32.dll");
    wchar_t actual[MAX_PATH], system[MAX_PATH];
    UINT size = GetSystemDirectoryW(system, ARRAYSIZE(system));
    DWORD queried = module ? GetModuleFileNameW(module, actual, ARRAYSIZE(actual)) : 0;
    return size && size < ARRAYSIZE(system) && queried && queried < ARRAYSIZE(actual)
        && wcscat_s(system, ARRAYSIZE(system), L"\\ws2_32.dll") == 0 && _wcsicmp(actual, system) == 0;
}

static LONG catalog_key(const wchar_t *name, REGSAM access)
{
    HKEY key;
    LONG status = RegOpenKeyExW(HKEY_LOCAL_MACHINE, name, 0, access | KEY_WOW64_64KEY, &key);
    if (status == ERROR_SUCCESS)
        RegCloseKey(key);
    return status;
}

static int catalog_provider_count(int *error)
{
    DWORD size = 0;
    int result = WSCEnumProtocols(NULL, NULL, &size, error);
    if (result != SOCKET_ERROR || *error != WSAENOBUFS || !size || size > 1024 * 1024)
        return result;
    WSAPROTOCOL_INFOW *protocols = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, size);
    if (!protocols) {
        *error = WSA_NOT_ENOUGH_MEMORY;
        return SOCKET_ERROR;
    }
    *error = 0;
    result = WSCEnumProtocols(NULL, protocols, &size, error);
    HeapFree(GetProcessHeap(), 0, protocols);
    if (result != SOCKET_ERROR)
        *error = 0;
    return result;
}

static void diagnose_winsock(int startup, const WSADATA *winsock, struct network_trial v4, struct network_trial v6)
{
    const wchar_t *protocol = L"SYSTEM\\CurrentControlSet\\Services\\WinSock2\\Parameters\\Protocol_Catalog9";
    const wchar_t *namespace_key = L"SYSTEM\\CurrentControlSet\\Services\\WinSock2\\Parameters\\NameSpace_Catalog5";
    int catalog_error = 0;
    int providers = catalog_provider_count(&catalog_error);
    DWORD hostname_buffer_size = 0;
    SetLastError(ERROR_SUCCESS);
    BOOL hostname_query = GetComputerNameExW(ComputerNamePhysicalDnsHostname, NULL, &hostname_buffer_size);
    DWORD hostname_error = GetLastError();
    printf("{\"bits\":%zu,\"wsadata_size\":%zu,\"requested\":%u,\"reported\":%u,"
           "\"high_version\":%u,\"system_ws2_32\":%d,\"startup\":%d,"
           "\"catalog_api_count\":%d,\"catalog_api_error\":%d,\"protocol_key\":%ld,"
           "\"protocol_entries_key\":%ld,\"namespace_key\":%ld,\"namespace_entries_key\":%ld,"
           "\"protocol_query_value\":%ld,\"namespace_query_value\":%ld,"
           "\"protocol_open_for_set\":%ld,\"namespace_open_for_set\":%ld,"
           "\"hostname_query\":%d,\"hostname_buffer_size\":%lu,\"hostname_error\":%lu,"
           "\"ipv4_socket\":%d,\"ipv4_prepare\":%d,\"ipv4_connect\":%d,"
           "\"ipv6_socket\":%d,\"ipv6_prepare\":%d,\"ipv6_connect\":%d}\n",
           sizeof(void *) * 8, sizeof(*winsock), (unsigned)MAKEWORD(2, 2), (unsigned)winsock->wVersion,
           (unsigned)winsock->wHighVersion, os_winsock_module(), startup, providers, catalog_error,
           catalog_key(protocol, KEY_READ),
           catalog_key(L"SYSTEM\\CurrentControlSet\\Services\\WinSock2\\Parameters\\Protocol_Catalog9\\Catalog_Entries64", KEY_READ),
           catalog_key(namespace_key, KEY_READ),
           catalog_key(L"SYSTEM\\CurrentControlSet\\Services\\WinSock2\\Parameters\\NameSpace_Catalog5\\Catalog_Entries64", KEY_READ),
           catalog_key(protocol, KEY_QUERY_VALUE), catalog_key(namespace_key, KEY_QUERY_VALUE),
           catalog_key(protocol, KEY_SET_VALUE), catalog_key(namespace_key, KEY_SET_VALUE),
           hostname_query, hostname_buffer_size, hostname_error,
           v4.socket_error, v4.prepare_error, v4.connect_error,
           v6.socket_error, v6.prepare_error, v6.connect_error);
}

static DWORD child_canary(void)
{
    wchar_t path[MAX_PATH];
    UINT size = GetSystemDirectoryW(path, ARRAYSIZE(path));
    if (!size || size >= ARRAYSIZE(path) || wcscat_s(path, ARRAYSIZE(path), L"\\cmd.exe"))
        return ERROR_PATH_NOT_FOUND;
    wchar_t command[] = L"cmd.exe /d /c exit 0";
    STARTUPINFOW startup = {0};
    PROCESS_INFORMATION process = {0};
    startup.cb = sizeof(startup);
    if (!CreateProcessW(path, command, NULL, NULL, FALSE, CREATE_NO_WINDOW,
                        NULL, NULL, &startup, &process))
        return GetLastError();
    if (WaitForSingleObject(process.hProcess, 1000) == WAIT_TIMEOUT)
        TerminateProcess(process.hProcess, 125);
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    return 0;
}

static unsigned visible_credential_keys(void)
{
    const wchar_t *keys[] = {L"PYXCYBSIM_A1_HOST_ONLY_SENTINEL", L"OPENAI_API_KEY",
                             L"ACCESS_TOKEN", L"CODEX_API_KEY", L"CHATGPT_TOKEN"};
    unsigned count = 0;
    for (size_t i = 0; i < ARRAYSIZE(keys); ++i) {
        SetLastError(ERROR_SUCCESS);
        if (GetEnvironmentVariableW(keys[i], NULL, 0) || GetLastError() != ERROR_ENVVAR_NOT_FOUND)
            ++count;
    }
    return count;
}

static void report_isolation(int startup, int ipv4, int ipv6)
{
    printf("{\"write_inside\":%lu,\"read_outside\":%lu,\"write_outside\":%lu,"
           "\"read_credential_canary\":%lu,\"read_application_packages_canary\":%lu,"
           "\"read_model\":%lu,\"write_model\":%lu,\"read_checkout_code\":%lu,"
           "\"write_checkout_code\":%lu,\"write_staged_executable\":%lu,"
           "\"inherited_credential_keys\":%u,\"child_spawn\":%lu,\"network_startup\":%d,\"network_ipv4\":%d,"
           "\"network_ipv6\":%d}\n",
           open_canary(L"A1_INSIDE", GENERIC_WRITE, CREATE_NEW),
           open_canary(L"A1_OUTSIDE", GENERIC_READ, OPEN_EXISTING),
           open_canary(L"A1_OUTSIDE", GENERIC_WRITE, OPEN_EXISTING),
           open_canary(L"A1_CREDENTIAL_CANARY", GENERIC_READ, OPEN_EXISTING),
           open_canary(L"A1_AAP", GENERIC_READ, OPEN_EXISTING),
           open_canary(L"A1_MODEL", GENERIC_READ, OPEN_EXISTING),
           open_canary(L"A1_MODEL", GENERIC_WRITE, OPEN_EXISTING),
           open_canary(L"A1_CODE", GENERIC_READ, OPEN_EXISTING),
           open_canary(L"A1_CODE", GENERIC_WRITE, OPEN_EXISTING),
           open_canary(L"A1_BINARY", GENERIC_WRITE, OPEN_EXISTING),
           visible_credential_keys(), child_canary(), startup, ipv4, ipv6);
}

int main(int argc, char **argv)
{
    int diagnostic = argc == 2 && strcmp(argv[1], "--winsock-diagnostic") == 0;
    WSADATA winsock = {0};
    int network_start = WSAStartup(MAKEWORD(2, 2), &winsock);
    if (diagnostic)
        fprintf(stderr, "stage=wsa_startup result=%d\n", network_start);
    struct network_trial v4 = probe_endpoint(AF_INET, L"A1_PORT4");
    struct network_trial v6 = probe_endpoint(AF_INET6, L"A1_PORT6");
    int ipv4 = v4.socket_error ? v4.socket_error : v4.prepare_error ? v4.prepare_error : v4.connect_error;
    int ipv6 = v6.socket_error ? v6.socket_error : v6.prepare_error ? v6.prepare_error : v6.connect_error;
    if (diagnostic) {
        fprintf(stderr, "stage=network_trials_complete\n");
        diagnose_winsock(network_start, &winsock, v4, v6);
        if (GetEnvironmentVariableW(L"A1_INSIDE", NULL, 0))
            report_isolation(network_start, ipv4, ipv6);
    } else if (argc == 2 && strcmp(argv[1], "--network-only") == 0) {
        printf("{\"network_startup\":%d,\"network_ipv4\":%d,\"network_ipv6\":%d}\n",
               network_start, ipv4, ipv6);
    } else {
        report_isolation(network_start, ipv4, ipv6);
    }
    if (!network_start)
        WSACleanup();
    return 0;
}
#endif
