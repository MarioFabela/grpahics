cmake_minimum_required(VERSION 3.16)
project(DiamondSquareTerrain CXX C)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(OpenGL REQUIRED)

add_subdirectory(external/glfw)

add_library(glad STATIC external/glad/src/glad.c)
target_include_directories(glad PUBLIC external/glad/include)

add_executable(${PROJECT_NAME}
    src/main.cpp
    src/Shader.cpp
    src/Camera.cpp
    src/Mesh.cpp
    src/Terrain.cpp
)

target_include_directories(${PROJECT_NAME} PUBLIC
    include
    external/glm
    external/glad/include
    external/glfw/include
)

target_link_libraries(${PROJECT_NAME}
    glad
    glfw
    OpenGL::GL
)

file(COPY ${CMAKE_SOURCE_DIR}/shaders DESTINATION ${CMAKE_BINARY_DIR})