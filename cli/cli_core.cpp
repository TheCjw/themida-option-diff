#include "cli_core.h"

#ifndef WIN32_LEAN_AND_MEAN
#  define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#  define NOMINMAX
#endif
#include <windows.h>
#include <tlhelp32.h>
#include <bcrypt.h>

std::uint32_t cli_count_processes()
{
    HANDLE snapshot = ::CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snapshot == INVALID_HANDLE_VALUE) {
        return 0;
    }

    std::uint32_t count = 0;
    PROCESSENTRY32W entry = {};
    entry.dwSize = sizeof(entry);
    if (::Process32FirstW(snapshot, &entry)) {
        do {
            ++count;
        } while (::Process32NextW(snapshot, &entry));
    }
    ::CloseHandle(snapshot);
    return count;
}

int cli_sha256(const void* data, std::uint32_t len, unsigned char* out_digest)
{
    if (!out_digest) {
        return 0;
    }

    BCRYPT_ALG_HANDLE alg = nullptr;
    if (::BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, nullptr, 0) < 0) {
        return 0;
    }

    int ok = 0;
    BCRYPT_HASH_HANDLE hash = nullptr;
    if (::BCryptCreateHash(alg, &hash, nullptr, 0, nullptr, 0, 0) >= 0) {
        if (::BCryptHashData(hash,
                             reinterpret_cast<PUCHAR>(const_cast<void*>(data)),
                             len,
                             0) >= 0 &&
            ::BCryptFinishHash(hash, out_digest, 32, 0) >= 0) {
            ok = 1;
        }
        ::BCryptDestroyHash(hash);
    }
    ::BCryptCloseAlgorithmProvider(alg, 0);
    return ok;
}

int cli_read_file(const wchar_t* path, std::uint32_t* out_size, std::uint32_t* out_checksum)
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
