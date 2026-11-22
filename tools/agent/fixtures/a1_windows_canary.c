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

static int loopback_canary(int family, const wchar_t *name)
{
    wchar_t port_text[12];
    if (!GetEnvironmentVariableW(name, port_text, ARRAYSIZE(port_text)))
        return -1;
    unsigned short port = (unsigned short)wcstoul(port_text, NULL, 10);
    SOCKET socket_handle = socket(family, SOCK_STREAM, IPPROTO_TCP);
    if (socket_handle == INVALID_SOCKET)
        return WSAGetLastError();
    int outcome;
    if (family == AF_INET) {
        struct sockaddr_in target = {0};
        target.sin_family = AF_INET;
        target.sin_port = htons(port);
        target.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        outcome = connect(socket_handle, (struct sockaddr *)&target, sizeof(target));
    } else {
        struct sockaddr_in6 target = {0};
        target.sin6_family = AF_INET6;
        target.sin6_port = htons(port);
        target.sin6_addr = in6addr_loopback;
        outcome = connect(socket_handle, (struct sockaddr *)&target, sizeof(target));
    }
    int result = outcome == SOCKET_ERROR ? WSAGetLastError() : 0;
    closesocket(socket_handle);
    return result;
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

int main(int argc, char **argv)
{
    WSADATA winsock;
    int network_start = WSAStartup(MAKEWORD(2, 2), &winsock);
    int ipv4 = loopback_canary(AF_INET, L"A1_PORT4");
    int ipv6 = loopback_canary(AF_INET6, L"A1_PORT6");
    if (argc == 2 && strcmp(argv[1], "--network-only") == 0) {
        printf("{\"network_startup\":%d,\"network_ipv4\":%d,\"network_ipv6\":%d}\n",
               network_start, ipv4, ipv6);
        if (!network_start)
            WSACleanup();
        return 0;
    }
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
           visible_credential_keys(), child_canary(), network_start, ipv4, ipv6);
    if (!network_start)
        WSACleanup();
    return 0;
}
#endif
