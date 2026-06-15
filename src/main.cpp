#include <glad/glad.h>
#include <GLFW/glfw3.h>

#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>

#include <iostream>
#include <memory>

#include "Shader.h"
#include "Camera.h"
#include "Terrain.h"

const unsigned int SCR_WIDTH = 1280;
const unsigned int SCR_HEIGHT = 720;

Camera camera(glm::vec3(0.0f, 60.0f, 150.0f));

float lastX = SCR_WIDTH / 2.0f;
float lastY = SCR_HEIGHT / 2.0f;

bool firstMouse = true;

float deltaTime = 0.0f;
float lastFrame = 0.0f;

bool wireframe = false;
bool wireframeKeyPressed = false;
bool regenerateKeyPressed = false;

std::unique_ptr<Terrain> terrain;

void framebuffer_size_callback(GLFWwindow* window, int width, int height)
{
    glViewport(0, 0, width, height);
}

void mouse_callback(GLFWwindow* window, double xposIn, double yposIn)
{
    float xpos = static_cast<float>(xposIn);
    float ypos = static_cast<float>(yposIn);

    if (firstMouse)
    {
        lastX = xpos;
        lastY = ypos;
        firstMouse = false;
    }

    float xoffset = xpos - lastX;
    float yoffset = lastY - ypos;

    lastX = xpos;
    lastY = ypos;

    camera.processMouseMovement(xoffset, yoffset);
}

void scroll_callback(GLFWwindow* window, double xoffset, double yoffset)
{
    camera.processMouseScroll(static_cast<float>(yoffset));
}

void processInput(GLFWwindow* window)
{
    if (glfwGetKey(window, GLFW_KEY_ESCAPE) == GLFW_PRESS)
        glfwSetWindowShouldClose(window, true);

    if (glfwGetKey(window, GLFW_KEY_W) == GLFW_PRESS)
        camera.processKeyboard(CameraMovement::FORWARD, deltaTime);

    if (glfwGetKey(window, GLFW_KEY_S) == GLFW_PRESS)
        camera.processKeyboard(CameraMovement::BACKWARD, deltaTime);

    if (glfwGetKey(window, GLFW_KEY_A) == GLFW_PRESS)
        camera.processKeyboard(CameraMovement::LEFT, deltaTime);

    if (glfwGetKey(window, GLFW_KEY_D) == GLFW_PRESS)
        camera.processKeyboard(CameraMovement::RIGHT, deltaTime);

    if (glfwGetKey(window, GLFW_KEY_SPACE) == GLFW_PRESS)
        camera.processKeyboard(CameraMovement::UP, deltaTime);

    if (glfwGetKey(window, GLFW_KEY_LEFT_SHIFT) == GLFW_PRESS)
        camera.processKeyboard(CameraMovement::DOWN, deltaTime);

    if (glfwGetKey(window, GLFW_KEY_F) == GLFW_PRESS)
    {
        if (!wireframeKeyPressed)
        {
            wireframe = !wireframe;
            glPolygonMode(GL_FRONT_AND_BACK,
                          wireframe ? GL_LINE : GL_FILL);
            wireframeKeyPressed = true;
        }
    }
    else
    {
        wireframeKeyPressed = false;
    }

    if (glfwGetKey(window, GLFW_KEY_R) == GLFW_PRESS)
    {
        if (!regenerateKeyPressed)
        {
            terrain->regenerate();
            regenerateKeyPressed = true;
        }
    }
    else
    {
        regenerateKeyPressed = false;
    }
}

int main()
{
    glfwInit();

    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3);
    glfwWindowHint(GLFW_OPENGL_PROFILE,
                   GLFW_OPENGL_CORE_PROFILE);

    GLFWwindow* window = glfwCreateWindow(
        SCR_WIDTH,
        SCR_HEIGHT,
        "Diamond-Square Terrain",
        nullptr,
        nullptr);

    if (!window)
    {
        std::cerr << "Failed to create GLFW window\n";
        glfwTerminate();
        return -1;
    }

    glfwMakeContextCurrent(window);

    glfwSetFramebufferSizeCallback(window,
                                   framebuffer_size_callback);

    glfwSetCursorPosCallback(window,
                             mouse_callback);

    glfwSetScrollCallback(window,
                          scroll_callback);

    glfwSetInputMode(window,
                     GLFW_CURSOR,
                     GLFW_CURSOR_DISABLED);

    if (!gladLoadGLLoader((GLADloadproc)glfwGetProcAddress))
    {
        std::cerr << "Failed to initialize GLAD\n";
        return -1;
    }

    glEnable(GL_DEPTH_TEST);

    Shader terrainShader(
        "shaders/terrain.vert",
        "shaders/terrain.frag");

    terrain = std::make_unique<Terrain>(
        128,
        0.55f,
        50.0f,
        2.0f);

    glm::vec3 lightDir(-0.4f, -1.0f, -0.3f);
    glm::vec3 lightColor(1.0f);

    while (!glfwWindowShouldClose(window))
    {
        float currentFrame =
            static_cast<float>(glfwGetTime());

        deltaTime = currentFrame - lastFrame;
        lastFrame = currentFrame;

        processInput(window);

        glClearColor(0.5f, 0.7f, 0.9f, 1.0f);

        glClear(GL_COLOR_BUFFER_BIT |
                GL_DEPTH_BUFFER_BIT);

        terrainShader.use();

        glm::mat4 projection =
            glm::perspective(
                glm::radians(camera.zoom),
                (float)SCR_WIDTH / SCR_HEIGHT,
                0.1f,
                1000.0f);

        glm::mat4 view =
            camera.getViewMatrix();

        glm::mat4 model(1.0f);

        terrainShader.setMat4("projection",
                              projection);

        terrainShader.setMat4("view",
                              view);

        terrainShader.setMat4("model",
                              model);

        terrainShader.setVec3("lightDir",
                              lightDir);

        terrainShader.setVec3("lightColor",
                              lightColor);

        terrainShader.setVec3("viewPos",
                              camera.position);

        terrainShader.setFloat(
            "minHeight",
            terrain->getMinHeight());

        terrainShader.setFloat(
            "maxHeight",
            terrain->getMaxHeight());

        terrain->draw();

        glfwSwapBuffers(window);
        glfwPollEvents();
    }

    glfwTerminate();
    return 0;
}