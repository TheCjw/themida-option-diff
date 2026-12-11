add_library(mylib SHARED
    src/mylib.cpp
)

target_include_directories(mylib
    PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/include
)

target_compile_definitions(mylib PRIVATE MYLIB_EXPORTS)
