// Build with MSVC: cl /std:c++17 /EHsc /W4 /MT p1_windows_egress.cpp fwpuclnt.lib advapi32.lib
// The service only manages its own filters and an exact loopback relay lease.
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <windows.h>
#include <fwpmu.h>
#include <sddl.h>

#include <array>
#include <cstdio>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

namespace {
constexpr wchar_t name[] = L"PyxCybSimWfp";
constexpr wchar_t pipe_name[] = LR"(\\.\pipe\PyxCybSim.Wfp.v1)";
constexpr wchar_t science_pipe[] = LR"(\\.\pipe\PyxCybSim.Wfp.Science.v1)";
constexpr GUID sublayer_key = {0x98b018ff, 0x4d74, 0x473e, {0x97,0x7e,0x7b,0x79,0x20,0x26,0x19,0x6c}};
constexpr GUID guard_keys[] = {
    {0x4c6f8902, 0xada1, 0x4b52, {0xba,0xc6,0xee,0x62,0x18,0xa5,0x43,0x10}},
    {0x4c6f8902, 0xada1, 0x4b52, {0xba,0xc6,0xee,0x62,0x18,0xa5,0x43,0x11}},
    {0x4c6f8902, 0xada1, 0x4b52, {0xba,0xc6,0xee,0x62,0x18,0xa5,0x43,0x12}},
    {0x4c6f8902, 0xada1, 0x4b52, {0xba,0xc6,0xee,0x62,0x18,0xa5,0x43,0x13}},
};
const GUID* guard_layers[] = {
    &FWPM_LAYER_ALE_AUTH_CONNECT_V4, &FWPM_LAYER_ALE_AUTH_CONNECT_V6,
    &FWPM_LAYER_ALE_AUTH_RECV_ACCEPT_V4, &FWPM_LAYER_ALE_AUTH_RECV_ACCEPT_V6,
};
constexpr unsigned guard_count = 4;
constexpr DWORD version = 1;
constexpr char ready_byte = 'P';
constexpr char heartbeat_byte = 'H';

struct Handle {
    HANDLE value = nullptr;
    ~Handle() { if (value && value != INVALID_HANDLE_VALUE) CloseHandle(value); }
    Handle() = default;
    explicit Handle(HANDLE handle) : value(handle) {}
    Handle(const Handle&) = delete;
    Handle& operator=(const Handle&) = delete;
};

struct Engine {
    HANDLE value = nullptr;
    ~Engine() { if (value) FwpmEngineClose0(value); }
    DWORD open(bool dynamic) {
        FWPM_SESSION0 session{};
        session.displayData.name = const_cast<wchar_t*>(name);
        session.flags = dynamic ? FWPM_SESSION_FLAG_DYNAMIC : 0;
        session.txnWaitTimeoutInMSec = 1500;
        return FwpmEngineOpen0(nullptr, RPC_C_AUTHN_WINNT, nullptr, &session, &value);
    }
};

template<typename T> struct WfpMemory {
    T* value = nullptr;
    ~WfpMemory() { if (value) FwpmFreeMemory0(reinterpret_cast<void**>(&value)); }
};

struct Descriptor {
    PSECURITY_DESCRIPTOR value = nullptr;
    DWORD length = 0;
    ~Descriptor() { if (value) LocalFree(value); }
    bool parse(const std::wstring& sddl) {
        return ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl.c_str(), SDDL_REVISION_1, &value, &length) != FALSE;
    }
    FWP_BYTE_BLOB blob() const { return {length, static_cast<UINT8*>(value)}; }
};

std::wstring string_sid(PSID sid) {
    wchar_t* text = nullptr;
    if (!ConvertSidToStringSidW(sid, &text)) return {};
    std::wstring result(text);
    LocalFree(text);
    return result;
}

bool local_user(const std::wstring& sid_string) {
    PSID sid = nullptr;
    if (sid_string.rfind(L"S-1-5-21-", 0) != 0 ||
        !ConvertStringSidToSidW(sid_string.c_str(), &sid)) return false;
    wchar_t user[256], domain[256], computer[MAX_COMPUTERNAME_LENGTH + 1];
    DWORD user_len = 256, domain_len = 256, computer_len = ARRAYSIZE(computer);
    SID_NAME_USE type{};
    const bool valid = LookupAccountSidW(nullptr, sid, user, &user_len, domain, &domain_len, &type)
        && GetComputerNameW(computer, &computer_len) && type == SidTypeUser
        && _wcsicmp(domain, computer) == 0 && string_sid(sid) == sid_string;
    LocalFree(sid);
    return valid;
}

bool guard_descriptor(Descriptor& sd, const std::wstring& actor, const std::wstring& scientist) {
    return actor != scientist && local_user(actor) && local_user(scientist)
        && sd.parse(L"D:(A;;CC;;;" + actor + L")(A;;CC;;;" + scientist + L")");
}

FWPM_FILTER_CONDITION0 user_condition(FWP_BYTE_BLOB& sid) {
    FWPM_FILTER_CONDITION0 condition{};
    condition.fieldKey = FWPM_CONDITION_ALE_USER_ID;
    condition.matchType = FWP_MATCH_EQUAL;
    condition.conditionValue.type = FWP_SECURITY_DESCRIPTOR_TYPE;
    condition.conditionValue.sd = &sid;
    return condition;
}

FWPM_FILTER0 rule(const GUID& layer, FWP_ACTION_TYPE action, UINT8 weight) {
    FWPM_FILTER0 filter{};
    filter.displayData.name = const_cast<wchar_t*>(name);
    filter.layerKey = layer;
    filter.subLayerKey = sublayer_key;
    filter.action.type = action;
    filter.weight.type = FWP_UINT8;
    filter.weight.uint8 = weight;
    return filter;
}

DWORD verify_guards(HANDLE engine, FWP_BYTE_BLOB& sid) {
    WfpMemory<FWPM_SUBLAYER0> layer;
    DWORD error = FwpmSubLayerGetByKey0(engine, &sublayer_key, &layer.value);
    if (error) return error;
    if (!(layer.value->flags & FWPM_SUBLAYER_FLAG_PERSISTENT)) return ERROR_INVALID_DATA;
    for (unsigned i = 0; i < guard_count; ++i) {
        WfpMemory<FWPM_FILTER0> item;
        error = FwpmFilterGetByKey0(engine, &guard_keys[i], &item.value);
        if (error) return error;
        const auto& filter = *item.value;
        if (!(filter.flags & FWPM_FILTER_FLAG_PERSISTENT) || filter.flags & FWPM_FILTER_FLAG_DISABLED ||
            filter.action.type != FWP_ACTION_BLOCK || filter.layerKey != *guard_layers[i] ||
            filter.subLayerKey != sublayer_key || filter.numFilterConditions != 1 ||
            filter.weight.type != FWP_UINT8 || filter.weight.uint8 != 0) return ERROR_INVALID_DATA;
        const auto& condition = filter.filterCondition[0];
        if (condition.fieldKey != FWPM_CONDITION_ALE_USER_ID || condition.matchType != FWP_MATCH_EQUAL ||
            condition.conditionValue.type != FWP_SECURITY_DESCRIPTOR_TYPE) return ERROR_INVALID_DATA;
        const auto& actual = *condition.conditionValue.sd;
        if (actual.size != sid.size || memcmp(actual.data, sid.data, sid.size) != 0) return ERROR_INVALID_DATA;
    }
    return ERROR_SUCCESS;
}

DWORD configure(const std::wstring& actor, const std::wstring& scientist, bool remove) {
    Descriptor sd;
    if (!guard_descriptor(sd, actor, scientist)) return ERROR_INVALID_PARAMETER;
    auto sid = sd.blob();
    Engine engine;
    DWORD error = engine.open(false);
    if (error) return error;
    error = FwpmTransactionBegin0(engine.value, 0);
    if (error) return error;
    if (remove) {
        error = verify_guards(engine.value, sid);
        for (unsigned i = 0; i < guard_count && !error; ++i)
            error = FwpmFilterDeleteByKey0(engine.value, &guard_keys[i]);
        if (!error) error = FwpmSubLayerDeleteByKey0(engine.value, &sublayer_key);
    } else {
        FWPM_SUBLAYER0 layer{};
        layer.subLayerKey = sublayer_key;
        layer.displayData.name = const_cast<wchar_t*>(name);
        layer.flags = FWPM_SUBLAYER_FLAG_PERSISTENT;
        layer.weight = 0xE000;
        error = FwpmSubLayerAdd0(engine.value, &layer, nullptr);
        auto condition = user_condition(sid);
        for (unsigned i = 0; i < guard_count && !error; ++i) {
            auto filter = rule(*guard_layers[i], FWP_ACTION_BLOCK, 0);
            filter.filterKey = guard_keys[i];
            filter.flags = FWPM_FILTER_FLAG_PERSISTENT;
            filter.numFilterConditions = 1;
            filter.filterCondition = &condition;
            error = FwpmFilterAdd0(engine.value, &filter, nullptr, nullptr);
        }
    }
    if (!error) error = FwpmTransactionCommit0(engine.value);
    if (error) FwpmTransactionAbort0(engine.value);
    return error;
}

DWORD verify_idle(const std::wstring& actor, const std::wstring& scientist) {
    Descriptor sd;
    if (!guard_descriptor(sd, actor, scientist)) return ERROR_INVALID_PARAMETER;
    auto guard = sd.blob();
    Engine engine;
    DWORD error = engine.open(false);
    if (!error) error = verify_guards(engine.value, guard);
    if (error) return error;
    HANDLE cursor = nullptr;
    error = FwpmFilterCreateEnumHandle0(engine.value, nullptr, &cursor);
    if (error) return error;
    unsigned found = 0;
    for (;;) {
        WfpMemory<FWPM_FILTER0*> items;
        UINT32 count = 0;
        error = FwpmFilterEnum0(engine.value, cursor, 128, &items.value, &count);
        if (error || !count) break;
        for (UINT32 i = 0; i < count; ++i) {
            if (items.value[i]->subLayerKey == sublayer_key) ++found;
        }
        if (found > guard_count) break;
    }
    FwpmFilterDestroyEnumHandle0(engine.value, cursor);
    return error ? error : found == guard_count ? ERROR_SUCCESS : ERROR_INVALID_DATA;
}

std::vector<BYTE> token_info(HANDLE token, TOKEN_INFORMATION_CLASS type) {
    DWORD bytes = 0;
    GetTokenInformation(token, type, nullptr, 0, &bytes);
    std::vector<BYTE> data(bytes);
    if (!bytes || !GetTokenInformation(token, type, data.data(), bytes, &bytes)) return {};
    return data;
}

bool process_matches(HANDLE process, const std::wstring& actor, const std::wstring& binary) {
    wchar_t path[32768];
    DWORD size = ARRAYSIZE(path);
    if (!QueryFullProcessImageNameW(process, 0, path, &size) || _wcsicmp(path, binary.c_str()) != 0) return false;
    Handle token;
    if (!OpenProcessToken(process, TOKEN_QUERY, &token.value)) return false;
    auto user = token_info(token.value, TokenUser);
    return !user.empty() && string_sid(reinterpret_cast<TOKEN_USER*>(user.data())->User.Sid) == actor;
}

DWORD permit(HANDLE engine, FWP_BYTE_BLOB& app, FWP_BYTE_BLOB& user, DWORD family, UINT16 port, UINT64& id) {
    std::array<FWPM_FILTER_CONDITION0, 5> conditions{};
    conditions[0] = user_condition(user);
    conditions[1].fieldKey = FWPM_CONDITION_ALE_APP_ID;
    conditions[1].conditionValue.type = FWP_BYTE_BLOB_TYPE;
    conditions[1].conditionValue.byteBlob = &app;
    conditions[2].fieldKey = FWPM_CONDITION_IP_REMOTE_PORT;
    conditions[2].conditionValue.type = FWP_UINT16;
    conditions[2].conditionValue.uint16 = port;
    conditions[3].fieldKey = FWPM_CONDITION_IP_PROTOCOL;
    conditions[3].conditionValue.type = FWP_UINT8;
    conditions[3].conditionValue.uint8 = IPPROTO_TCP;
    FWP_BYTE_ARRAY16 loopback6{};
    loopback6.byteArray16[15] = 1;
    conditions[4].fieldKey = FWPM_CONDITION_IP_REMOTE_ADDRESS;
    if (family == 4) {
        conditions[4].conditionValue.type = FWP_UINT32;
        conditions[4].conditionValue.uint32 = 0x7F000001;
    } else {
        conditions[4].conditionValue.type = FWP_BYTE_ARRAY16_TYPE;
        conditions[4].conditionValue.byteArray16 = &loopback6;
    }
    for (auto& condition : conditions) condition.matchType = FWP_MATCH_EQUAL;
    auto filter = rule(*guard_layers[family == 4 ? 0 : 1], FWP_ACTION_PERMIT, 15);
    filter.numFilterConditions = static_cast<UINT32>(conditions.size());
    filter.filterCondition = conditions.data();
    return FwpmFilterAdd0(engine, &filter, nullptr, &id);
}

struct Request { DWORD protocol; DWORD pid; DWORD port; DWORD family; };

std::wstring owner_sid, actor_sid, science_sid, codex_path;

DWORD serve_lease(HANDLE pipe, HANDLE stop, const std::wstring& actor, const std::wstring& binary,
                  FWP_BYTE_BLOB& app, FWP_BYTE_BLOB& actor_guard, bool verify_only) {
    Request request{};
    const ULONGLONG deadline = GetTickCount64() + 2000;
    for (;;) {
        DWORD available = 0;
        if (!PeekNamedPipe(pipe, nullptr, 0, nullptr, &available, nullptr)) return GetLastError();
        if (available == sizeof(request)) break;
        if (available > sizeof(request) || GetTickCount64() >= deadline) return ERROR_INVALID_DATA;
        if (WaitForSingleObject(stop, 20) != WAIT_TIMEOUT) return ERROR_CANCELLED;
    }
    DWORD bytes = 0;
    if (!ReadFile(pipe, &request, sizeof(request), &bytes, nullptr) || bytes != sizeof(request) ||
        request.protocol != version || (verify_only ? request.port != 0 : request.port < 1024 || request.port > 65535) ||
        (request.family != 4 && request.family != 6)) return ERROR_INVALID_DATA;
    Handle process(OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, FALSE, request.pid));
    if (!process.value || WaitForSingleObject(process.value, 0) != WAIT_TIMEOUT) return ERROR_NOT_FOUND;
    Descriptor sd;
    if (!process_matches(process.value, actor, binary) || !sd.parse(L"D:(A;;CC;;;" + actor + L")"))
        return ERROR_ACCESS_DENIED;
    Engine engine;
    DWORD error = engine.open(true);
    if (!error) error = verify_guards(engine.value, actor_guard);
    auto user_guard = sd.blob();
    UINT64 filter_id = 0;
    if (!error && !verify_only) error = permit(engine.value, app, user_guard, request.family,
                                               static_cast<UINT16>(request.port), filter_id);
    if (error) return error;
    char status = ready_byte;
    bool exited = false;
    do {
        DWORD available = 0;
        if (!PeekNamedPipe(pipe, nullptr, 0, nullptr, &available, nullptr) || available) return ERROR_BROKEN_PIPE;
        if (!exited && WaitForSingleObject(process.value, 0) != WAIT_TIMEOUT) {
            if (filter_id) {
                error = FwpmFilterDeleteById0(engine.value, filter_id);
                if (error) return error;
                filter_id = 0;
            }
            char closed = 'X';
            if (!WriteFile(pipe, &closed, 1, &bytes, nullptr) || bytes != 1) return ERROR_BROKEN_PIPE;
            exited = true;
        }
        // Reserve this role until Workbench retires its NTFS grants and
        // closes the pipe. A dedicated account is reused by later leases.
        if (exited) continue;
        WfpMemory<FWPM_FILTER0> filter;
        error = verify_guards(engine.value, actor_guard);
        if (!error && !verify_only) error = FwpmFilterGetById0(engine.value, filter_id, &filter.value);
        if (error) return error;
        if (!WriteFile(pipe, &status, 1, &bytes, nullptr) || bytes != 1) return ERROR_BROKEN_PIPE;
        status = heartbeat_byte;
    } while (WaitForSingleObject(stop, 250) == WAIT_TIMEOUT);
    return ERROR_SUCCESS;
}

Handle stop_event;
SERVICE_STATUS_HANDLE status_handle = nullptr;
SERVICE_STATUS status{SERVICE_WIN32_OWN_PROCESS};

DWORD WINAPI control(DWORD code, DWORD, void*, void*) {
    if (code != SERVICE_CONTROL_STOP && code != SERVICE_CONTROL_SHUTDOWN) return ERROR_CALL_NOT_IMPLEMENTED;
    SetEvent(stop_event.value);
    return NO_ERROR;
}

DWORD listen(HANDLE pipe, FWP_BYTE_BLOB& app, FWP_BYTE_BLOB& guard, bool verify_only) {
    while (WaitForSingleObject(stop_event.value, 0) == WAIT_TIMEOUT) {
        if (ConnectNamedPipe(pipe, nullptr) || GetLastError() == ERROR_PIPE_CONNECTED) {
            serve_lease(pipe, stop_event.value, verify_only ? science_sid : actor_sid,
                        codex_path, app, guard, verify_only);
            DisconnectNamedPipe(pipe);
        } else {
            const DWORD error = GetLastError();
            if (error == ERROR_NO_DATA) DisconnectNamedPipe(pipe);
            else if (error != ERROR_PIPE_LISTENING) return error;
            WaitForSingleObject(stop_event.value, 20);
        }
    }
    return ERROR_SUCCESS;
}

HANDLE private_pipe(const wchar_t* path, SECURITY_ATTRIBUTES& attributes) {
    return CreateNamedPipeW(path, PIPE_ACCESS_DUPLEX | FILE_FLAG_FIRST_PIPE_INSTANCE,
        PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_NOWAIT | PIPE_REJECT_REMOTE_CLIENTS, 1, 256, 256, 0, &attributes);
}

DWORD serve() {
    Descriptor pipe_sd, guard_sd;
    if (owner_sid == actor_sid || owner_sid == science_sid || !local_user(owner_sid) ||
        !pipe_sd.parse(L"O:SYG:SYD:P(A;;GA;;;SY)(A;;GRGW;;;" + owner_sid + L")") ||
        !guard_descriptor(guard_sd, actor_sid, science_sid)) return ERROR_INVALID_PARAMETER;
    WfpMemory<FWP_BYTE_BLOB> app;
    auto guard = guard_sd.blob();
    Engine engine;
    DWORD error = FwpmGetAppIdFromFileName0(codex_path.c_str(), &app.value);
    if (!error) error = engine.open(false);
    if (!error) error = verify_guards(engine.value, guard);
    if (error) return error;
    SECURITY_ATTRIBUTES attributes{sizeof(attributes), pipe_sd.value, FALSE};
    Handle pipe(private_pipe(pipe_name, attributes));
    if (pipe.value == INVALID_HANDLE_VALUE) return GetLastError();
    Handle science(private_pipe(science_pipe, attributes));
    if (science.value == INVALID_HANDLE_VALUE) return GetLastError();
    status.dwCurrentState = SERVICE_RUNNING;
    status.dwControlsAccepted = SERVICE_ACCEPT_STOP | SERVICE_ACCEPT_SHUTDOWN;
    SetServiceStatus(status_handle, &status);
    DWORD science_error = ERROR_SUCCESS;
    std::thread science_listener([&] {
        science_error = listen(science.value, *app.value, guard, true);
        SetEvent(stop_event.value);
    });
    error = listen(pipe.value, *app.value, guard, false);
    SetEvent(stop_event.value);
    science_listener.join();
    return error ? error : science_error;
}

void WINAPI service_main(DWORD, wchar_t**) {
    stop_event.value = CreateEventW(nullptr, TRUE, FALSE, nullptr);
    status_handle = RegisterServiceCtrlHandlerExW(name, control, nullptr);
    if (!status_handle) return;
    status.dwCurrentState = SERVICE_START_PENDING;
    status.dwWaitHint = 3000;
    SetServiceStatus(status_handle, &status);
    const DWORD error = stop_event.value ? serve() : ERROR_GEN_FAILURE;
    status.dwCurrentState = SERVICE_STOPPED;
    status.dwControlsAccepted = 0;
    status.dwWin32ExitCode = error;
    SetServiceStatus(status_handle, &status);
}
}

int wmain(int argc, wchar_t** argv) {
    DWORD error = ERROR_INVALID_PARAMETER;
    if (argc == 4 && (wcscmp(argv[1], L"provision") == 0 || wcscmp(argv[1], L"remove") == 0))
        error = configure(argv[2], argv[3], wcscmp(argv[1], L"remove") == 0);
    if (argc == 4 && wcscmp(argv[1], L"idle") == 0) error = verify_idle(argv[2], argv[3]);
    if (argc == 6 && wcscmp(argv[1], L"service") == 0) {
        owner_sid = argv[2];
        actor_sid = argv[3];
        science_sid = argv[4];
        codex_path = argv[5];
        SERVICE_TABLE_ENTRYW table[] = {{const_cast<wchar_t*>(name), service_main}, {nullptr, nullptr}};
        error = StartServiceCtrlDispatcherW(table) ? ERROR_SUCCESS : GetLastError();
    }
    if (error) std::fwprintf(stderr, L"PyxCybSim WFP error %lu\n", error);
    return static_cast<int>(error);
}
