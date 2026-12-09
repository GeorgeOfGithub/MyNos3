cmake_minimum_required(VERSION 2.6.4)
project(CFS_MGR_APP C)

include(../../../ComponentSettings.cmake)

include_directories(public_inc)
include_directories(mission_inc)
include_directories(platform_inc)
include_directories(src)

include_directories(../shared)
include_directories(${hwlib_MISSION_DIR}/fsw/public_inc)

# MGR autonomously commands ADCS mode transitions, so it needs the ADCS
# command struct, command codes, and CMD MID. Pull in only the headers
# (no link dep on the ADCS app itself - SB delivers commands by MID).
include_directories(../../../generic_adcs/fsw/cfs/src)
include_directories(../../../generic_adcs/fsw/cfs/platform_inc)

aux_source_directory(src APP_SRC_FILES)

# Create the app module
add_cfe_app(mgr ${APP_SRC_FILES})

# If UT is enabled, then add the tests from the subdirectory
# Note that this is an app, and therefore does not provide
# stub functions, as other entities would not typically make
# direct function calls into this application.
if (ENABLE_UNIT_TESTS)
  add_subdirectory(unit-test)
endif (ENABLE_UNIT_TESTS)
