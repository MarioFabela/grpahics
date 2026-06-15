#pragma once

#include "Mesh.h"
#include <vector>
#include <memory>

class Terrain {
public:
    Terrain(int size,
            float roughness,
            float heightScale,
            float cellSize);

    void regenerate();
    void draw() const;

    float getMinHeight() const { return minHeight; }
    float getMaxHeight() const { return maxHeight; }

private:
    int size;
    int gridSize;

    float roughness;
    float heightScale;
    float cellSize;

    float minHeight;
    float maxHeight;

    std::vector<std::vector<float>> heightMap;
    std::unique_ptr<Mesh> mesh;

    void diamondSquare();
    void buildMesh();
};