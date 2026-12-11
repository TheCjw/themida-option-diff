#ifndef MYLIB_MYLIB_H
#define MYLIB_MYLIB_H

#include <cstdint>

#if defined(_WIN32)
#  if defined(MYLIB_EXPORTS)
#    define MYLIB_API __declspec(dllexport)
#  else
#    define MYLIB_API __declspec(dllimport)
#  endif
#else
#  define MYLIB_API
#endif

#ifdef __cplusplus
extern "C" {
#endif

MYLIB_API int mylib_read_bundled(const wchar_t* path,
                                 std::uint32_t* out_size,
                                 std::uint32_t* out_checksum);

#ifdef __cplusplus
}
#endif

#endif
