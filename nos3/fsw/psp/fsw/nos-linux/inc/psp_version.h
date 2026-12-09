/************************************************************************
 * NASA Docket No. GSC-19,200-1, and identified as "cFS Draco"
 *
 * Copyright (c) 2023 United States Government as represented by the
 * Administrator of the National Aeronautics and Space Administration.
 * All Rights Reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License"); you may
 * not use this file except in compliance with the License. You may obtain
 * a copy of the License at http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 ************************************************************************/

/*! @file
 *  @brief Purpose:
 *  @details Provide version identifiers for the NOS3-specific PSP (nos-linux target).
 *  See @ref cfsversions for version and build number and description.
 *  This PSP is aligned with cFS Draco v7.0.0.
 */
#ifndef PSP_VERSION_H
#define PSP_VERSION_H

/*
 * Development Build Macro Definitions
 */
#define CFE_PSP_IMPL_BUILD_NUMBER   0
#define CFE_PSP_IMPL_BUILD_BASELINE "v7.0.0"
#define CFE_PSP_BUILD_DEV_CYCLE     "v7.0.0"
#define CFE_PSP_BUILD_CODENAME      "Draco"

/*
 * Version Macros, see \ref cfsversions for definitions.
 */
#define CFE_PSP_IMPL_MAJOR_VERSION 7  /*!< @brief Major version number */
#define CFE_PSP_IMPL_MINOR_VERSION 0  /*!< @brief Minor version number */
#define CFE_PSP_IMPL_REVISION      0  /*!< @brief Revision version number. 0 = official release. */

/**
 * @brief Last official release.
 */
#define CFE_PSP_LAST_OFFICIAL "v7.0.0"

/*!
 * @brief Mission revision.
 *
 * Reserved for mission use to denote patches/customizations as needed.
 * Values 1-254 are reserved for mission use to denote patches/customizations as needed.
 * Value of 0 is reserved for official releases.
 * Value of 255 (0xFF) is reserved for development and testing versions.
 */
#define CFE_PSP_IMPL_MISSION_REV 0x0

/*
 * Tools to construct version string
 */
#define CFE_PSP_IMPL_STR_HELPER(x) #x /*!< @brief Helper function to concatenate strings from integer */
#define CFE_PSP_IMPL_STR(x) \
    CFE_PSP_IMPL_STR_HELPER(x) /*!< @brief Helper function to concatenate strings from integer */

/*! @brief Build Version Number.
 *  @details Baseline git tag + Number of commits since baseline. @n
 */
#define CFE_PSP_IMPL_VERSION CFE_PSP_IMPL_BUILD_BASELINE "+dev" CFE_PSP_IMPL_STR(CFE_PSP_IMPL_BUILD_NUMBER)

/**
 * @brief Max Version String length.
 */
#define CFE_PSP_CFG_MAX_VERSION_STR_LEN 256

#endif /* PSP_VERSION_H */
