#pragma once

#include <glad/glad.h>
#include <glm/glm.hpp>
#include <vector>

struct Vertex {
    glm::vec3 position;
    glm::vec3 normal;
    float height;
};

class Mesh {
public:
    Mesh(const std::vector<Vertex>& vertices,
         const std::vector<unsigned int>& indices);

    ~Mesh();

    void draw() const;

    void update(const std::vector<Vertex>& vertices,
                const std::vector<unsigned int>& indices);

private:
    unsigned int VAO;
    unsigned int VBO;
    unsigned int EBO;

    size_t indexCount;

    void setupMesh(const std::vector<Vertex>& vertices,
                   const std::vector<unsigned int>& indices);
};