add_executable(cli
    main.cpp
    cli_core.cpp
)
target_link_libraries(cli
    PRIVATE
        ws2_32
        bcrypt
)

add_executable(cli_xbundler
    main.cpp
    cli_core.cpp
)
target_compile_definitions(cli_xbundler PRIVATE USE_MYLIB)
target_link_libraries(cli_xbundler
    PRIVATE
        ws2_32
        bcrypt
        mylib
)

add_custom_command(TARGET cli_xbundler POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_if_different
            ${CMAKE_SOURCE_DIR}/assets/data.bin
            $<TARGET_FILE_DIR:cli_xbundler>/data.bin
)
