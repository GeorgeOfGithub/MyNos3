# CMake snippet for building elf2cfetbl (Draco v7.0.0)
#

project(CFS_TABLETOOL C)

add_executable(elf2cfetbl elf2cfetbl.c)

# Export relevant information so the parent script can invoke the tool.
# CACHE INTERNAL makes this visible at all CMake scopes (no PARENT_SCOPE needed).
set(CFS_TABLETOOL_SCRIPT_DIR "${CMAKE_CURRENT_SOURCE_DIR}/scripts" CACHE INTERNAL "CFS table tool script directory")

add_custom_target(tabletool-execute
    COMMAND $(MAKE)
        CC="${CMAKE_C_COMPILER}"
        CFLAGS="${CMAKE_C_FLAGS}"
        AR="${CMAKE_AR}"
        TBLTOOL="$<TARGET_FILE:elf2cfetbl>"
        cfetables
    WORKING_DIRECTORY
        "${MISSION_BINARY_DIR}/tables"
    DEPENDS
        mission-cfetables
        elf2cfetbl
)

add_dependencies(mission-all tabletool-execute)
add_dependencies(mission-install tabletool-execute)
add_dependencies(mission-prebuild elf2cfetbl)

install(DIRECTORY ${CMAKE_BINARY_DIR}/tables/staging/ DESTINATION .)

install(TARGETS elf2cfetbl DESTINATION host)
