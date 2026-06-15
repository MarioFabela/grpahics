#include "Terrain.h"

#include <random>
#include <cmath>
#include <algorithm>

Terrain::Terrain(int size,
                 float roughness,
                 float heightScale,
                 float cellSize)
    : size(size),
      roughness(roughness),
      heightScale(heightScale),
      cellSize(cellSize),
      minHeight(0.0f),
      maxHeight(0.0f)
{
    gridSize = size + 1;

    heightMap.resize(
        gridSize,
        std::vector<float>(gridSize, 0.0f)
    );

    diamondSquare();
    buildMesh();
}

void Terrain::diamondSquare()
{
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_real_distribution<float> dist(-1.0f, 1.0f);

    for (auto& row : heightMap)
        std::fill(row.begin(), row.end(), 0.0f);

    heightMap[0][0] = dist(gen) * heightScale;
    heightMap[0][size] = dist(gen) * heightScale;
    heightMap[size][0] = dist(gen) * heightScale;
    heightMap[size][size] = dist(gen) * heightScale;

    int stepSize = size;
    float scale = heightScale;

    while (stepSize > 1)
    {
        int half = stepSize / 2;

        // Diamond Step
        for (int y = 0; y < size; y += stepSize)
        {
            for (int x = 0; x < size; x += stepSize)
            {
                float a = heightMap[y][x];
                float b = heightMap[y][x + stepSize];
                float c = heightMap[y + stepSize][x];
                float d = heightMap[y + stepSize][x + stepSize];

                float avg = (a + b + c + d) / 4.0f;

                heightMap[y + half][x + half] =
                    avg + dist(gen) * scale;
            }
        }

        // Square Step
        for (int y = 0; y <= size; y += half)
        {
            for (int x = (y + half) % stepSize;
                 x <= size;
                 x += stepSize)
            {
                float sum = 0.0f;
                int count = 0;

                if (x - half >= 0)
                {
                    sum += heightMap[y][x - half];
                    count++;
                }

                if (x + half <= size)
                {
                    sum += heightMap[y][x + half];
                    count++;
                }

                if (y - half >= 0)
                {
                    sum += heightMap[y - half][x];
                    count++;
                }

                if (y + half <= size)
                {
                    sum += heightMap[y + half][x];
                    count++;
                }

                heightMap[y][x] =
                    sum / count + dist(gen) * scale;
            }
        }

        stepSize /= 2;
        scale *= roughness;
    }

    minHeight = heightMap[0][0];
    maxHeight = heightMap[0][0];

    for (int y = 0; y <= size; ++y)
    {
        for (int x = 0; x <= size; ++x)
        {
            minHeight = std::min(minHeight, heightMap[y][x]);
            maxHeight = std::max(maxHeight, heightMap[y][x]);
        }
    }
}
void Terrain::buildMesh() {
    std::vector<Vertex> vertices(static_cast<size_t>(gridSize) * gridSize);
    std::vector<unsigned int> indices;
    indices.reserve(static_cast<size_t>(size) * size * 6);

    float halfExtent = (gridSize - 1) * cellSize * 0.5f;

    // Crear vértices
    for (int z = 0; z < gridSize; ++z) {
        for (int x = 0; x < gridSize; ++x) {
            int idx = z * gridSize + x;

            float worldX = x * cellSize - halfExtent;
            float worldZ = z * cellSize - halfExtent;
            float worldY = heightMap[z][x];

            vertices[idx].position = glm::vec3(worldX, worldY, worldZ);
            vertices[idx].height = worldY;
            vertices[idx].normal = glm::vec3(0.0f, 1.0f, 0.0f);
        }
    }

    // Crear índices
    for (int z = 0; z < size; ++z) {
        for (int x = 0; x < size; ++x) {
            unsigned int topLeft = z * gridSize + x;
            unsigned int topRight = topLeft + 1;
            unsigned int bottomLeft = (z + 1) * gridSize + x;
            unsigned int bottomRight = bottomLeft + 1;

            indices.push_back(topLeft);
            indices.push_back(bottomLeft);
            indices.push_back(topRight);

            indices.push_back(topRight);
            indices.push_back(bottomLeft);
            indices.push_back(bottomRight);
        }
    }

    // Calcular normales
    for (int z = 0; z < gridSize; ++z) {
        for (int x = 0; x < gridSize; ++x) {
            int idx = z * gridSize + x;

            float hL = heightMap[z][std::max(x - 1, 0)];
            float hR = heightMap[z][std::min(x + 1, size)];
            float hD = heightMap[std::min(z + 1, size)][x];
            float hU = heightMap[std::max(z - 1, 0)][x];

            glm::vec3 normal;
            normal.x = hL - hR;
            normal.z = hU - hD;
            normal.y = 2.0f * cellSize;

            vertices[idx].normal = glm::normalize(normal);
        }
    }

    if (!mesh)
        mesh = std::make_unique<Mesh>(vertices, indices);
    else
        mesh->update(vertices, indices);
}

void Terrain::regenerate() {
    diamondSquare();
    buildMesh();
}

void Terrain::draw() const {
    mesh->draw();
}