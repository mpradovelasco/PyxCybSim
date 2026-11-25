// Build with MSVC: cl /std:c++17 /EHsc /W4 /MT p1_windows_egress.cpp fwpuclnt.lib advapi32.lib
// The service lends a query-only token view and manages exact egress leases.
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <windows.h>
#include <fwpmu.h>
#include <sddl.h>
#include <aclapi.h>

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

namespace {
constexpr wchar_t name[] = L"PyxCybSimWfp";
constexpr wchar_t pipe_name[] = LR"(\\.\pipe\PyxCybSim.Wfp.v4)";
constexpr wchar_t science_pipe[] = LR"(\\.\pipe\PyxCybSim.Wfp.Science.v4)";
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
constexpr UINT16 guard_priority = 0xE000;
constexpr DWORD version = 4;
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

std::wstring scope_user(const std::wstring& sid) {
    // WFP checks capabilities as well as the user when a socket comes from
    // an AppContainer. Keep every capability ACE conditional on this account.
    const auto condition = L";(Member_of {SID(" + sid + L")}))";
    return L"(A;;CC;;;" + sid + L")" +
        L"(XA;;CC;;;WD" + condition +
        L"(XA;;CC;;;AC" + condition +
        L"(XA;;CC;;;S-1-15-2-2" + condition +
        L"(XA;;CC;;;S-1-15-3-1" + condition +
        L"(XA;;CC;;;S-1-15-3-2" + condition +
        L"(XA;;CC;;;S-1-15-3-3" + condition;
}

bool guard_descriptor(Descriptor& sd, const std::wstring& actor, const std::wstring& scientist) {
    return actor != scientist && local_user(actor) && local_user(scientist)
        && sd.parse(L"D:" + scope_user(actor) + scope_user(scientist));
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
    if (!(layer.value->flags & FWPM_SUBLAYER_FLAG_PERSISTENT) || layer.value->weight != guard_priority)
        return ERROR_INVALID_DATA;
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
        layer.weight = guard_priority;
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

bool image_matches(HANDLE process, const std::wstring& binary) {
    wchar_t path[32768];
    DWORD size = ARRAYSIZE(path);
    return QueryFullProcessImageNameW(process, 0, path, &size) && _wcsicmp(path, binary.c_str()) == 0;
}

std::wstring token_sid(HANDLE token) {
    const auto user = token_info(token, TokenUser);
    return user.empty() ? std::wstring{} : string_sid(reinterpret_cast<const TOKEN_USER*>(user.data())->User.Sid);
}

bool standard_actor(HANDLE token, const std::wstring& actor) {
    if (token_sid(token) != actor) return false;
    const auto data = token_info(token, TokenGroups);
    if (data.empty()) return false;
    const auto* groups = reinterpret_cast<const TOKEN_GROUPS*>(data.data());
    for (DWORD i = 0; i < groups->GroupCount; ++i)
        if (IsWellKnownSid(groups->Groups[i].Sid, WinBuiltinAdministratorsSid)) return false;
    return true;
}

DWORD token_access(HANDLE actor, HANDLE caller, DWORD desired) {
    Descriptor sd;
    const auto result = GetSecurityInfo(actor, SE_KERNEL_OBJECT,
        OWNER_SECURITY_INFORMATION | GROUP_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION,
        nullptr, nullptr, nullptr, nullptr, &sd.value);
    if (result) return result;
    GENERIC_MAPPING mapping{TOKEN_READ, TOKEN_WRITE, TOKEN_EXECUTE, TOKEN_ALL_ACCESS};
    alignas(PRIVILEGE_SET) std::array<BYTE, 1024> storage{};
    DWORD length = static_cast<DWORD>(storage.size()), granted = 0;
    BOOL allowed = FALSE;
    if (!AccessCheck(sd.value, caller, desired, &mapping,
        reinterpret_cast<PRIVILEGE_SET*>(storage.data()), &length, &granted, &allowed))
        return GetLastError();
    return allowed ? ERROR_SUCCESS : ERROR_ACCESS_DENIED;
}

using Address = std::array<BYTE, 16>;

DWORD permit(HANDLE engine, FWP_BYTE_BLOB& app, FWP_BYTE_BLOB& user, DWORD family, UINT16 port,
             const Address& destination, UINT64& id) {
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
    FWP_BYTE_ARRAY16 ipv6{};
    std::copy(destination.begin(), destination.end(), ipv6.byteArray16);
    conditions[4].fieldKey = FWPM_CONDITION_IP_REMOTE_ADDRESS;
    if (family == 4) {
        conditions[4].conditionValue.type = FWP_UINT32;
        conditions[4].conditionValue.uint32 = (UINT32(destination[0]) << 24) | (UINT32(destination[1]) << 16) |
            (UINT32(destination[2]) << 8) | UINT32(destination[3]);
    } else {
        conditions[4].conditionValue.type = FWP_BYTE_ARRAY16_TYPE;
        conditions[4].conditionValue.byteArray16 = &ipv6;
    }
    for (auto& condition : conditions) condition.matchType = FWP_MATCH_EQUAL;
    auto filter = rule(*guard_layers[family == 4 ? 0 : 1], FWP_ACTION_PERMIT, 15);
    filter.numFilterConditions = static_cast<UINT32>(conditions.size());
    filter.filterCondition = conditions.data();
    return FwpmFilterAdd0(engine, &filter, nullptr, &id);
}

struct Request {
    DWORD protocol, pid, port, family;
    UINT64 process, job;
    DWORD mode, ttl_ms;
    Address address;
    UINT64 tool_image;
};
struct Reply { UINT64 token; DWORD stage; DWORD error; DWORD query; DWORD duplicate; };
static_assert(sizeof(Request) == 64 && sizeof(Reply) == 24);

bool valid_tool_address(const Address& address, DWORD family) {
    auto zero = [](BYTE byte) { return byte == 0; };
    if (family == 4) {
        return address[0] > 0 && address[0] < 224 && !(address[0] == 169 && address[1] == 254) &&
            std::all_of(address.begin() + 4, address.end(), zero);
    }
    return address[0] != 0xff && !(address[0] == 0xfe && (address[1] & 0xc0) == 0x80) &&
        !std::all_of(address.begin(), address.end(), zero) &&
        !(std::all_of(address.begin(), address.begin() + 10, zero) && address[10] == 0xff && address[11] == 0xff);
}

Address relay_address(DWORD family) {
    Address result{};
    if (family == 4) result[0] = 127;
    result[family == 4 ? 3 : 15] = 1;
    return result;
}

std::wstring owner_sid, actor_sid, science_sid, codex_path;

DWORD tool_application(HANDLE client, const Request& request, const std::wstring& binary,
                       Handle& image, WfpMemory<FWP_BYTE_BLOB>& app) {
    if (!DuplicateHandle(client, reinterpret_cast<HANDLE>(request.tool_image), GetCurrentProcess(),
                         &image.value, FILE_READ_ATTRIBUTES, FALSE, 0)) return GetLastError();
    BY_HANDLE_FILE_INFORMATION info{};
    if (GetFileType(image.value) != FILE_TYPE_DISK || !GetFileInformationByHandle(image.value, &info) ||
        info.nNumberOfLinks != 1 || (info.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)))
        return ERROR_ACCESS_DENIED;
    wchar_t path[32768];
    const DWORD size = GetFinalPathNameByHandleW(image.value, path, ARRAYSIZE(path), VOLUME_NAME_DOS);
    if (!size) return GetLastError();
    if (size >= ARRAYSIZE(path) || size < 8 || wcsncmp(path, LR"(\\?\)", 4) != 0 ||
        path[5] != L':' || path[6] != L'\\') return ERROR_ACCESS_DENIED;
    std::wstring resolved(path + 4, size - 4);
    if (GetDriveTypeW(resolved.substr(0, 3).c_str()) != DRIVE_FIXED || resolved.find(L':', 2) != std::wstring::npos ||
        _wcsicmp(resolved.c_str(), binary.c_str()) == 0) return ERROR_ACCESS_DENIED;
    return FwpmGetAppIdFromFileName0(resolved.c_str(), &app.value);
}

DWORD verify_caller(HANDLE pipe, Handle& client, Handle& caller, ULONG& session) {
    ULONG pid = 0;
    if (!GetNamedPipeClientProcessId(pipe, &pid) || !GetNamedPipeClientSessionId(pipe, &session))
        return GetLastError();
    if (!ImpersonateNamedPipeClient(pipe)) return GetLastError();
    const BOOL opened = OpenThreadToken(GetCurrentThread(), TOKEN_QUERY, TRUE, &caller.value);
    const DWORD error = opened ? ERROR_SUCCESS : GetLastError();
    if (!RevertToSelf()) std::terminate();
    if (error) return error;
    if (token_sid(caller.value) != owner_sid) return ERROR_ACCESS_DENIED;
    client.value = OpenProcess(PROCESS_DUP_HANDLE | PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, FALSE, pid);
    if (!client.value) return GetLastError();
    Handle token;
    if (!OpenProcessToken(client.value, TOKEN_QUERY, &token.value)) return GetLastError();
    DWORD actual = 0;
    if (!ProcessIdToSessionId(pid, &actual)) return GetLastError();
    if (token_sid(token.value) != owner_sid || actual != session ||
        WaitForSingleObject(client.value, 0) != WAIT_TIMEOUT) return ERROR_ACCESS_DENIED;
    return ERROR_SUCCESS;
}

DWORD verify_job(HANDLE client, const Request& request, HANDLE process) {
    Handle job;
    if (!DuplicateHandle(client, reinterpret_cast<HANDLE>(request.job), GetCurrentProcess(),
                         &job.value, JOB_OBJECT_QUERY, FALSE, 0)) return GetLastError();
    BOOL member = FALSE;
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits{};
    JOBOBJECT_BASIC_ACCOUNTING_INFORMATION accounting{};
    if (!IsProcessInJob(process, job.value, &member) ||
        !QueryInformationJobObject(job.value, JobObjectExtendedLimitInformation, &limits, sizeof(limits), nullptr) ||
        !QueryInformationJobObject(job.value, JobObjectBasicAccountingInformation, &accounting,
                                  sizeof(accounting), nullptr)) return GetLastError();
    if (!member || accounting.ActiveProcesses != 1 ||
        limits.BasicLimitInformation.LimitFlags != JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        return ERROR_ACCESS_DENIED;
    return ERROR_SUCCESS;
}

DWORD wait_message(HANDLE pipe, HANDLE stop, DWORD size, DWORD interval) {
    const ULONGLONG deadline = GetTickCount64() + interval;
    for (;;) {
        DWORD available = 0;
        if (!PeekNamedPipe(pipe, nullptr, 0, nullptr, &available, nullptr)) return GetLastError();
        if (available == size) return ERROR_SUCCESS;
        if (available > size) return ERROR_INVALID_DATA;
        if (GetTickCount64() >= deadline) return ERROR_TIMEOUT;
        if (WaitForSingleObject(stop, 20) != WAIT_TIMEOUT) return ERROR_CANCELLED;
    }
}

DWORD serve_lease(HANDLE pipe, HANDLE stop, const std::wstring& actor, const std::wstring& binary,
                  FWP_BYTE_BLOB& app, FWP_BYTE_BLOB& actor_guard, bool verify_only) {
    Request request{};
    DWORD error = wait_message(pipe, stop, sizeof(request), 2000);
    if (error) return error;
    DWORD bytes = 0;
    if (!ReadFile(pipe, &request, sizeof(request), &bytes, nullptr) || bytes != sizeof(request) ||
        request.protocol != version || request.mode > 2 || verify_only != (request.mode == 1) ||
        (request.family != 4 && request.family != 6) || request.port > 65535) return ERROR_INVALID_DATA;
    const bool tool = request.mode == 2;
    if (tool ? (!request.port || !request.tool_image || !request.ttl_ms || request.ttl_ms > 60000 ||
                !valid_tool_address(request.address, request.family))
             : ((verify_only ? request.port != 0 : request.port < 1024) || request.tool_image || request.ttl_ms ||
                request.address != Address{})) return ERROR_INVALID_DATA;
    const ULONGLONG tool_deadline = GetTickCount64() + request.ttl_ms;
    Reply reply{};
    auto fail = [&](DWORD stage, DWORD error) {
        reply.stage = stage;
        reply.error = error;
        bytes = 0;
        if (WriteFile(pipe, &reply, sizeof(reply), &bytes, nullptr) && bytes == sizeof(reply)) {
            // DisconnectNamedPipe discards unread output. Give the client a
            // bounded time to read and close without blocking in a flush.
            wait_message(pipe, stop, 1, 1000);
        }
        return error;
    };
    Handle client, caller, process;
    ULONG session = 0;
    error = verify_caller(pipe, client, caller, session);
    if (error) return fail(2, error);
    if (!DuplicateHandle(client.value, reinterpret_cast<HANDLE>(request.process), GetCurrentProcess(),
                         &process.value, PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, FALSE, 0))
        return fail(3, GetLastError());
    DWORD actual_session = 0;
    if (GetProcessId(process.value) != request.pid || !ProcessIdToSessionId(request.pid, &actual_session) ||
        actual_session != session || WaitForSingleObject(process.value, 0) != WAIT_TIMEOUT)
        return fail(3, ERROR_ACCESS_DENIED);
    error = verify_job(client.value, request, process.value);
    if (error) return fail(4, error);  // The duplicate was closed before admission.
    Descriptor sd;
    Handle token, view;
    if (!image_matches(process.value, binary)) return fail(5, ERROR_ACCESS_DENIED);
    if (!OpenProcessToken(process.value, TOKEN_QUERY | TOKEN_DUPLICATE | READ_CONTROL, &token.value))
        return fail(6, GetLastError());
    if (!standard_actor(token.value, actor) || !sd.parse(L"D:" + scope_user(actor)))
        return fail(6, ERROR_ACCESS_DENIED);
    WfpMemory<FWP_BYTE_BLOB> tool_app;
    Handle tool_image;
    if (tool) {
        error = tool_application(client.value, request, binary, tool_image, tool_app);
        if (error) return fail(10, error);
    }
    reply.query = token_access(token.value, caller.value, TOKEN_QUERY);
    reply.duplicate = token_access(token.value, caller.value, TOKEN_DUPLICATE);
    if (!DuplicateTokenEx(token.value, TOKEN_QUERY, nullptr, SecurityIdentification, TokenImpersonation, &view.value))
        return fail(7, GetLastError());
    Engine engine;
    error = engine.open(true);
    if (!error) error = verify_guards(engine.value, actor_guard);
    if (error) return fail(8, error);
    HANDLE receiver = nullptr;
    if (!DuplicateHandle(GetCurrentProcess(), view.value, client.value, &receiver, TOKEN_QUERY, FALSE, 0))
        return fail(9, GetLastError());
    reply.token = reinterpret_cast<UINT64>(receiver);
    bytes = 0;
    if (!WriteFile(pipe, &reply, sizeof(reply), &bytes, nullptr) || bytes != sizeof(reply)) {
        // A message write either transfers the complete reply or no bytes.
        // Close the unpublished handle only. From delivery onward the client owns it.
        if (!bytes) {
            Handle withheld;
            DuplicateHandle(client.value, receiver, GetCurrentProcess(),
                &withheld.value, 0, FALSE, DUPLICATE_CLOSE_SOURCE | DUPLICATE_SAME_ACCESS);
        }
        return ERROR_BROKEN_PIPE;
    }
    error = wait_message(pipe, stop, 1, 30000);
    if (error) return error;
    char activate = 0;
    if (!ReadFile(pipe, &activate, 1, &bytes, nullptr) || bytes != 1 || activate != 'C' ||
        WaitForSingleObject(process.value, 0) != WAIT_TIMEOUT ||
        WaitForSingleObject(client.value, 0) != WAIT_TIMEOUT) return ERROR_ACCESS_DENIED;
    auto user_guard = sd.blob();
    UINT64 filter_id = 0;
    error = verify_guards(engine.value, actor_guard);
    if (!error && tool && GetTickCount64() >= tool_deadline) error = ERROR_TIMEOUT;
    if (!error && !verify_only) error = permit(engine.value, tool ? *tool_app.value : app, user_guard, request.family,
        static_cast<UINT16>(request.port), tool ? request.address : relay_address(request.family), filter_id);
    if (!WriteFile(pipe, &error, sizeof(error), &bytes, nullptr) || bytes != sizeof(error))
        return ERROR_BROKEN_PIPE;
    if (error) {
        wait_message(pipe, stop, 1, 1000);
        return error;
    }
    char status = heartbeat_byte;
    bool exited = false;
    do {
        if (tool && GetTickCount64() >= tool_deadline) return ERROR_TIMEOUT;
        DWORD available = 0;
        if (!PeekNamedPipe(pipe, nullptr, 0, nullptr, &available, nullptr) || available) {
            if (filter_id) FwpmFilterDeleteById0(engine.value, filter_id);
            if (WaitForSingleObject(process.value, 5000) != WAIT_OBJECT_0) return ERROR_PROCESS_ABORTED;
            return ERROR_BROKEN_PIPE;
        }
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
            const DWORD error = serve_lease(pipe, stop_event.value, verify_only ? science_sid : actor_sid,
                                            codex_path, app, guard, verify_only);
            DisconnectNamedPipe(pipe);
            if (error == ERROR_PROCESS_ABORTED) return error;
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
        PIPE_TYPE_MESSAGE | PIPE_READMODE_MESSAGE | PIPE_NOWAIT | PIPE_REJECT_REMOTE_CLIENTS,
        1, 256, 256, 0, &attributes);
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
