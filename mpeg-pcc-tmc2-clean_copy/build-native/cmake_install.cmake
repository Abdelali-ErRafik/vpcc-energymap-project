# Install script for directory: /home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy

# Set the install prefix
if(NOT DEFINED CMAKE_INSTALL_PREFIX)
  set(CMAKE_INSTALL_PREFIX "/usr/local")
endif()
string(REGEX REPLACE "/$" "" CMAKE_INSTALL_PREFIX "${CMAKE_INSTALL_PREFIX}")

# Set the install configuration name.
if(NOT DEFINED CMAKE_INSTALL_CONFIG_NAME)
  if(BUILD_TYPE)
    string(REGEX REPLACE "^[^A-Za-z0-9_]+" ""
           CMAKE_INSTALL_CONFIG_NAME "${BUILD_TYPE}")
  else()
    set(CMAKE_INSTALL_CONFIG_NAME "Release")
  endif()
  message(STATUS "Install configuration: \"${CMAKE_INSTALL_CONFIG_NAME}\"")
endif()

# Set the component getting installed.
if(NOT CMAKE_INSTALL_COMPONENT)
  if(COMPONENT)
    message(STATUS "Install component: \"${COMPONENT}\"")
    set(CMAKE_INSTALL_COMPONENT "${COMPONENT}")
  else()
    set(CMAKE_INSTALL_COMPONENT)
  endif()
endif()

# Install shared libraries without execute permission?
if(NOT DEFINED CMAKE_INSTALL_SO_NO_EXE)
  set(CMAKE_INSTALL_SO_NO_EXE "0")
endif()

# Is this installation the result of a crosscompile?
if(NOT DEFINED CMAKE_CROSSCOMPILING)
  set(CMAKE_CROSSCOMPILING "FALSE")
endif()

# Set path to fallback-tool for dependency-resolution.
if(NOT DEFINED CMAKE_OBJDUMP)
  set(CMAKE_OBJDUMP "/usr/bin/objdump")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/dependencies/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibVideoDecoder/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibVideoEncoder/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibColorConverter/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibBitstreamCommon/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibBitstreamWriter/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibBitstreamReader/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibCommon/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibDecoder/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibEncoder/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibMetrics/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/lib/PccLibConformance/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppParser/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppEncoder/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppDecoder/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppMetrics/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppConformance/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppVideoEncoder/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppVideoDecoder/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppColorConverter/cmake_install.cmake")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  # Include the install script for the subdirectory.
  include("/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/source/app/PccAppNormalGenerator/cmake_install.cmake")
endif()

string(REPLACE ";" "\n" CMAKE_INSTALL_MANIFEST_CONTENT
       "${CMAKE_INSTALL_MANIFEST_FILES}")
if(CMAKE_INSTALL_LOCAL_ONLY)
  file(WRITE "/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/install_local_manifest.txt"
     "${CMAKE_INSTALL_MANIFEST_CONTENT}")
endif()
if(CMAKE_INSTALL_COMPONENT)
  if(CMAKE_INSTALL_COMPONENT MATCHES "^[a-zA-Z0-9_.+-]+$")
    set(CMAKE_INSTALL_MANIFEST "install_manifest_${CMAKE_INSTALL_COMPONENT}.txt")
  else()
    string(MD5 CMAKE_INST_COMP_HASH "${CMAKE_INSTALL_COMPONENT}")
    set(CMAKE_INSTALL_MANIFEST "install_manifest_${CMAKE_INST_COMP_HASH}.txt")
    unset(CMAKE_INST_COMP_HASH)
  endif()
else()
  set(CMAKE_INSTALL_MANIFEST "install_manifest.txt")
endif()

if(NOT CMAKE_INSTALL_LOCAL_ONLY)
  file(WRITE "/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project/mpeg-pcc-tmc2-clean_copy/build-native/${CMAKE_INSTALL_MANIFEST}"
     "${CMAKE_INSTALL_MANIFEST_CONTENT}")
endif()
