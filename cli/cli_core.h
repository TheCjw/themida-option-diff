#ifndef CLI_CORE_H
#define CLI_CORE_H

#include <cstdint>

std::uint32_t cli_count_processes();

int cli_sha256(const void* data, std::uint32_t len, unsigned char* out_digest);

int cli_read_file(const wchar_t* path, std::uint32_t* out_size, std::uint32_t* out_checksum);

#endif
