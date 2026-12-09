#
# Example global_build_options.cmake
# ----------------------------------
#
# This may set global definitions that apply to ALL targets in ALL scopes,
# including FSW code that is cross-compiled for a target as well as code
# built for the development host itself (native).
#
# As such, it should only invoke basic commands that have wide applicability,
# such as "add_definitions()" for macro definitions that should be set
# globally.  It should not include any compiler-specific options that might
# change between compiler vendors or target processor families.
#

# If the OMIT_DEPRECATED flag is specified, then define the respective macros
# that omit the deprecated features from the build.  This is conditional in this
# example for CI purposes, so it can be tested both ways.  Most projects would
# likely set this only one way.
set(OMIT_DEPRECATED $ENV{OMIT_DEPRECATED} CACHE STRING "Omit deprecated elements")
if (OMIT_DEPRECATED)
  message (STATUS "OMIT_DEPRECATED=true: Not including deprecated elements in build")
  add_definitions(-DCFE_OMIT_DEPRECATED_6_8 -DCFE_OMIT_DEPRECATED_6_7 -DCFE_OMIT_DEPRECATED_6_6 -DOSAL_OMIT_DEPRECATED)
  set(MISSION_RESOURCEID_MODE "STRICT") # more type safe, but less backward compatible
else()
  message (STATUS "OMIT_DEPRECATED=false: Deprecated elements included in build")
  set(MISSION_RESOURCEID_MODE "SIMPLE") # less type safe, but more backward compatible
endif (OMIT_DEPRECATED)

SET(ENV{CFS_APP_PATH} "baseline_apps:apps/sbn/modules/protocol:../components:")

# Per-app search path overrides. The ENV{CFS_APP_PATH} above is consumed by
# prepare() in mission_build.cmake, but the cmake CFS_APP_PATH cache variable
# is initialized from $ENV{CFS_APP_PATH} on the first cmake run and thereafter
# wins over later ENV updates. Use the <app>_SEARCH_PATH escape hatch (also
# read by prepare()) so sbn_tcp resolves regardless of cache state.
set(sbn_tcp_SEARCH_PATH "apps/sbn/modules/protocol")

# Suppress format-truncation warning promoted to error from upstream cFE EVS code.
# The snprintf in cfe_evs_utils.c intentionally accepts potential truncation
# (documented with "SAD: No need to check snprintf return" in the source).
add_compile_options(-Wno-error=format-truncation)

# Set the CryptoLib FSW build flags for cFS use
set(CRYPTO_LIBGCRYPT ON CACHE BOOL "Cryptography Module - Libgcrypt" FORCE)
# set(DEBUG ON CACHE BOOL "CryptoLib Debug" FORCE)
set(KEY_INTERNAL ON CACHE BOOL "Key Module - Internal" FORCE)
set(MC_INTERNAL ON CACHE BOOL "Monitoring and Control - Internal" FORCE)
# set(SA_FILE OFF CACHE BOOL "Save Security Association to File" FORCE)
set(SA_INTERNAL ON CACHE BOOL "Security Association - Internal" FORCE)
