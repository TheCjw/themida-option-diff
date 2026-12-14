#ifndef WIN32_LEAN_AND_MEAN
#  define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#  define NOMINMAX
#endif

#include <windows.h>
#include <winsock2.h>
#include <ws2tcpip.h>

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>

#include "cli_core.h"

#if defined(USE_MYLIB)
#  include "mylib/mylib.h"
#endif

namespace {

void mark_begin(const char* group)
{
    char buf[128];
    std::snprintf(buf, sizeof(buf), "[cli] >>> group:%s\n", group);
    ::OutputDebugStringA(buf);
    std::printf(">>> %s\n", group);
}

void mark_end(const char* group, const char* status)
{
    char buf[160];
    std::snprintf(buf, sizeof(buf), "[cli] <<< group:%s %s\n", group, status);
    ::OutputDebugStringA(buf);
    std::printf("<<< %s %s\n", group, status);
}

std::wstring exe_dir()
{
    wchar_t path[MAX_PATH] = {};
    DWORD n = ::GetModuleFileNameW(nullptr, path, MAX_PATH);
    std::wstring s(path, n);
    const size_t pos = s.find_last_of(L"\\/");
    if (pos != std::wstring::npos) {
        s.resize(pos + 1);
    }
    return s;
}

std::wstring module_path()
{
    wchar_t path[MAX_PATH] = {};
    DWORD n = ::GetModuleFileNameW(nullptr, path, MAX_PATH);
    return std::wstring(path, n);
}

void group_console()
{
    mark_begin("console");
    std::printf("    hello from themida-option-diff cli\n");
    mark_end("console", "ok");
}

void group_time()
{
    mark_begin("time");
    const ULONGLONG ticks = ::GetTickCount64();
    LARGE_INTEGER freq = {};
    LARGE_INTEGER counter = {};
    ::QueryPerformanceFrequency(&freq);
    ::QueryPerformanceCounter(&counter);
    std::printf("    tick=%llu qpc=%lld freq=%lld\n",
                static_cast<unsigned long long>(ticks),
                static_cast<long long>(counter.QuadPart),
                static_cast<long long>(freq.QuadPart));
    mark_end("time", "ok");
}

void group_memory()
{
    mark_begin("memory");
    void* v = ::VirtualAlloc(nullptr, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    HANDLE heap = ::GetProcessHeap();
    void* h = heap ? ::HeapAlloc(heap, 0, 256) : nullptr;
    const bool ok = (v != nullptr) && (h != nullptr);
    if (h) {
        ::HeapFree(heap, 0, h);
    }
    if (v) {
        ::VirtualFree(v, 0, MEM_RELEASE);
    }
    mark_end("memory", ok ? "ok" : "fail");
}

void group_module()
{
    mark_begin("module");
    HMODULE user32 = ::LoadLibraryW(L"user32.dll");
    FARPROC proc = user32 ? ::GetProcAddress(user32, "MessageBoxW") : nullptr;
    std::printf("    user32=%p MessageBoxW=%p\n",
                static_cast<void*>(user32),
                reinterpret_cast<void*>(proc));
    if (user32) {
        ::FreeLibrary(user32);
    }
    mark_end("module", proc ? "ok" : "fail");
}

void group_snapshot()
{
    mark_begin("snapshot");
    const std::uint32_t count = cli_count_processes();
    std::printf("    process count=%lu\n", static_cast<unsigned long>(count));
    mark_end("snapshot", count > 0 ? "ok" : "fail");
}

void group_registry()
{
    mark_begin("registry");
    HKEY key = nullptr;
    LONG rc = ::RegOpenKeyExW(HKEY_LOCAL_MACHINE,
                              L"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion",
                              0,
                              KEY_READ,
                              &key);
    bool ok = false;
    if (rc == ERROR_SUCCESS) {
        wchar_t value[256] = {};
        DWORD cb = sizeof(value);
        DWORD type = 0;
        if (::RegQueryValueExW(key, L"ProductName", nullptr, &type,
                               reinterpret_cast<LPBYTE>(value), &cb) == ERROR_SUCCESS) {
            ok = true;
            std::wprintf(L"    ProductName=%s\n", value);
        }
        ::RegCloseKey(key);
    }
    mark_end("registry", ok ? "ok" : "fail");
}

void group_file()
{
    mark_begin("file");
    std::uint32_t size = 0;
    std::uint32_t checksum = 0;
#if defined(USE_MYLIB)
    const std::wstring path = exe_dir() + L"data.bin";
    const char* what = "mylib.dll -> data.bin";
    const int ok = ::mylib_read_bundled(path.c_str(), &size, &checksum);
#else
    const std::wstring path = module_path();
    const char* what = "self-exe";
    const int ok = cli_read_file(path.c_str(), &size, &checksum);
#endif
    if (ok) {
        std::printf("    read %s size=%lu checksum=0x%08lx\n",
                    what,
                    static_cast<unsigned long>(size),
                    static_cast<unsigned long>(checksum));
    } else {
        std::printf("    %s not readable\n", what);
    }
    mark_end("file", ok ? "ok" : "fail");
}

void group_crypto()
{
    mark_begin("crypto");
    const char message[] = "themida-option-diff crypto group";
    unsigned char digest[32] = {};
    const int ok = cli_sha256(message, sizeof(message) - 1, digest);
    if (ok) {
        char hex[65] = {};
        for (int i = 0; i < 32; ++i) {
            std::snprintf(hex + i * 2, 3, "%02x", digest[i]);
        }
        std::printf("    sha256=%s\n", hex);
    }
    mark_end("crypto", ok ? "ok" : "fail");
}

void group_winsock()
{
    mark_begin("winsock");
    WSADATA wsa = {};
    bool ok = false;
    if (::WSAStartup(MAKEWORD(2, 2), &wsa) == 0) {
        SOCKET s = ::socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
        if (s != INVALID_SOCKET) {
            ok = true;
            ::closesocket(s);
        }
        ::WSACleanup();
    }
    mark_end("winsock", ok ? "ok" : "fail");
}

int seh_probe()
{
    __try {
        volatile int* p = nullptr;
        return *p;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return -1;
    }
}

void group_seh()
{
    mark_begin("seh");
    const int r = seh_probe();
    mark_end("seh", r == -1 ? "ok" : "fail");
}

struct Group {
    const char* name;
    void (*fn)();
};

const Group kGroups[] = {
    {"console", group_console},
    {"time", group_time},
    {"memory", group_memory},
    {"module", group_module},
    {"snapshot", group_snapshot},
    {"registry", group_registry},
    {"file", group_file},
    {"crypto", group_crypto},
    {"winsock", group_winsock},
    {"seh", group_seh},
};

}

int main(int argc, char** argv)
{
    const char* only = nullptr;
    for (int i = 1; i < argc; ++i) {
        if (std::strcmp(argv[i], "--only") == 0 && i + 1 < argc) {
            only = argv[++i];
        } else if (std::strcmp(argv[i], "--list") == 0) {
            for (const auto& g : kGroups) {
                std::printf("%s\n", g.name);
            }
            return 0;
        }
    }

    ::OutputDebugStringA("[cli] === run begin ===\n");

    bool matched = false;
    for (const auto& g : kGroups) {
        if (only && std::strcmp(only, g.name) != 0) {
            continue;
        }
        matched = true;
        g.fn();
    }

    ::OutputDebugStringA("[cli] === run end ===\n");

    if (only && !matched) {
        std::fprintf(stderr, "unknown group: %s\n", only);
        return 2;
    }
    return 0;
}
