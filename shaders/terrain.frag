d#version 330 core

in vec3 FragPos;
in vec3 Normal;
in float Height;

out vec4 FragColor;

uniform vec3 lightDir;
uniform vec3 lightColor;
uniform vec3 viewPos;
uniform float minHeight;
uniform float maxHeight;

vec3 heightColor(float h)
{
    float t = clamp((h - minHeight) / (maxHeight - minHeight), 0.0, 1.0);

    vec3 waterColor = vec3(0.05, 0.25, 0.55);
    vec3 sandColor  = vec3(0.76, 0.70, 0.50);
    vec3 grassColor = vec3(0.20, 0.55, 0.15);
    vec3 rockColor  = vec3(0.45, 0.40, 0.35);
    vec3 snowColor  = vec3(0.95, 0.95, 0.97);

    if (t < 0.30)
        return mix(waterColor, sandColor, t / 0.30);
    else if (t < 0.45)
        return mix(sandColor, grassColor, (t - 0.30) / 0.15);
    else if (t < 0.75)
        return mix(grassColor, rockColor, (t - 0.45) / 0.30);
    else
        return mix(rockColor, snowColor, (t - 0.75) / 0.25);
}

void main()
{
    vec3 norm = normalize(Normal);
    vec3 lightDirection = normalize(-lightDir);

    float ambientStrength = 0.3;
    vec3 ambient = ambientStrength * lightColor;

    float diff = max(dot(norm, lightDirection), 0.0);
    vec3 diffuse = diff * lightColor;

    vec3 viewDir = normalize(viewPos - FragPos);
    vec3 reflectDir = reflect(-lightDirection, norm);

    float spec = pow(max(dot(viewDir, reflectDir), 0.0), 16.0);
    vec3 specular = 0.2 * spec * lightColor;

    vec3 baseColor = heightColor(Height);
    vec3 result = (ambient + diffuse + specular) * baseColor;

    FragColor = vec4(result, 1.0);
}