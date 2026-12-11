#include "mylib/mylib.h"

#ifndef WIN32_LEAN_AND_MEAN
#  define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#  define NOMINMAX
#endif
#include <windows.h>

extern "C" MYLIB_API int mylib_read_bundled(const wchar_t* path,
                                             std::uint32_t* out_size,
                                             std::uint32_t* out_checksum)
{
    if (out_size) {
        *out_size = 0;
    }
    if (out_checksum) {
        *out_checksum = 0;
    }
    if (!path) {
        return 0;
    }

    HANDLE file = ::CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, nullptr,
                                OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE) {
        return 0;
    }

    std::uint32_t total = 0;
    std::uint32_t checksum = 0;
    unsigned char buffer[4096];
    DWORD read = 0;
    while (::ReadFile(file, buffer, sizeof(buffer), &read, nullptr) && read > 0) {
        for (DWORD i = 0; i < read; ++i) {
            checksum = (checksum + buffer[i]) & 0xFFFFFFFFu;
        }
        total += read;
    }
    ::CloseHandle(file);

    if (out_size) {
        *out_size = total;
    }
    if (out_checksum) {
        *out_checksum = checksum;
    }
    return 1;
}
