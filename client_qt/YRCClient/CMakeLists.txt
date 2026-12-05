# YRCClient - Bai 4: giao tiep robot YRC1000micro qua High-Speed Ethernet Server (Qt 6, C++17)
# Mo bang Qt Creator: File > Open File or Project... > chon file nay > chon kit (Desktop Qt 6.x MinGW 64-bit) > Configure.
cmake_minimum_required(VERSION 3.16)
project(YRCClient VERSION 1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOUIC ON)
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTORCC ON)

find_package(Qt6 REQUIRED COMPONENTS Widgets Network)

add_executable(YRCClient
    main.cpp
    constants.h
    udpconnection.h udpconnection.cpp
    yrccommand.h yrccommand.cpp
    yrccommunication.h yrccommunication.cpp
    kinematics.h kinematics.cpp
    mainwindow.h mainwindow.cpp mainwindow.ui
)
target_link_libraries(YRCClient PRIVATE Qt6::Widgets Qt6::Network)
set_target_properties(YRCClient PROPERTIES WIN32_EXECUTABLE ON)
