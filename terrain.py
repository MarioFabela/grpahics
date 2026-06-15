import glfw
from OpenGL.GL import *
import numpy as np
import math
import time
import ctypes

# --- PARÁMETROS GLOBALES DEL JUEGO ---
SCR_WIDTH, SCR_HEIGHT = 1280, 720
CHUNK_SIZE = 32          # Tamaño de cada bloque de terreno (32x32 vértices)
CHUNK_SCALE = 2.0        # Distancia entre vértices
RENDER_DISTANCE = 4      # Radio de Chunks cargados alrededor del jugador

# ==========================================
# COMPONENTE 1: SISTEMA DE CONFIGURACIÓN Y VENTANA
# ==========================================
class GameWindow:
    def __init__(self, width, height, title):
        if not glfw.init():
            raise Exception("No se pudo inicializar GLFW")
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        
        self.window = glfw.create_window(width, height, title, None, None)
        if not self.window:
            glfw.terminate()
            raise Exception("No se pudo crear la ventana de GLFW")
            
        glfw.make_context_current(self.window)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE) # Optimización de hardware: no renderizar caras ocultas
        
        # Bloquear el mouse en la ventana estilo videojuego
        glfw.set_input_mode(self.window, glfw.CURSOR, glfw.CURSOR_DISABLED)

# ==========================================
# COMPONENTE 2: MOTOR DE SHADERS (GLSL)
# ==========================================
class Shader:
    def __init__(self, vertex_src, fragment_src):
        vs = glCreateShader(GL_VERTEX_SHADER)
        glShaderSource(vs, vertex_src)
        glCompileShader(vs)
        if not glGetShaderiv(vs, GL_COMPILE_STATUS):
            print(glGetShaderInfoLog(vs))

        fs = glCreateShader(GL_FRAGMENT_SHADER)
        glShaderSource(fs, fragment_src)
        glCompileShader(fs)
        if not glGetShaderiv(fs, GL_COMPILE_STATUS):
            print(glGetShaderInfoLog(fs))

        self.ID = glCreateProgram()
        glAttachShader(self.ID, vs)
        glAttachShader(self.ID, fs)
        glLinkProgram(self.ID)
        
        glDeleteShader(vs)
        glDeleteShader(fs)

    def use(self):
        glUseProgram(self.ID)
        
    def set_mat4(self, name, matrix):
        loc = glGetUniformLocation(self.ID, name)
        glUniformMatrix4fv(loc, 1, GL_FALSE, matrix)
        
    def set_vec3(self, name, x, y, z):
        loc = glGetUniformLocation(self.ID, name)
        glUniform3f(loc, x, y, z)

# ==========================================
# COMPONENTE 3: EL JUGADOR Y CÁMARA (FIRST PERSON CONTROLLER)
# ==========================================
class Player:
    def __init__(self, window):
        self.window = window
        self.pos = np.array([0.0, 15.0, 0.0], dtype=np.float32)
        self.front = np.array([0.0, 0.0, -1.0], dtype=np.float32)
        self.up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        
        self.yaw = -90.0
        self.pitch = 0.0
        self.speed = 15.0 # Unidades por segundo
        self.sensitivity = 0.1
        self.last_x, self.last_y = SCR_WIDTH / 2, SCR_HEIGHT / 2
        self.first_mouse = True
        
        glfw.set_cursor_pos_callback(window, self.mouse_callback)

    def update(self, delta_time):
        # Controles WASD convencionales de disparador en primera persona
        move_speed = self.speed * delta_time
        front_flat = np.array([self.front[0], 0.0, self.front[2]])
        if np.linalg.norm(front_flat) > 0:
            front_flat /= np.linalg.norm(front_flat)
        right = np.normalize = np.cross(front_flat, self.up)
        if np.linalg.norm(right) > 0:
            right /= np.linalg.norm(right)

        if glfw.get_key(self.window, glfw.KEY_W) == glfw.PRESS: self.pos += front_flat * move_speed
        if glfw.get_key(self.window, glfw.KEY_S) == glfw.PRESS: self.pos -= front_flat * move_speed
        if glfw.get_key(self.window, glfw.KEY_A) == glfw.PRESS: self.pos -= right * move_speed
        if glfw.get_key(self.window, glfw.KEY_D) == glfw.PRESS: self.pos += right * move_speed
        # Volar / Descender
        if glfw.get_key(self.window, glfw.KEY_SPACE) == glfw.PRESS: self.pos[1] += move_speed
        if glfw.get_key(self.window, glfw.KEY_LEFT_CONTROL) == glfw.PRESS: self.pos[1] -= move_speed

    def mouse_callback(self, window, xpos, ypos):
        if self.first_mouse:
            self.last_x, self.last_y = xpos, ypos
            self.first_mouse = False
            
        x_offset = (xpos - self.last_x) * self.sensitivity
        y_offset = (self.last_y - ypos) * self.sensitivity # Invertido en el eje Y
        self.last_x, self.last_y = xpos, ypos
        
        self.yaw += x_offset
        self.pitch += y_offset
        self.pitch = max(-89.0, min(89.0, self.pitch))
        
        direction = np.array([
            math.cos(math.radians(self.yaw)) * math.cos(math.radians(self.pitch)),
            math.sin(math.radians(self.pitch)),
            math.sin(math.radians(self.yaw)) * math.cos(math.radians(self.pitch))
        ], dtype=np.float32)
        self.front = direction / np.linalg.norm(direction)

# ==========================================
# COMPONENTE 4: GENERADOR DE RUIDO PERLIN (TERRENO INFINITO)
# ==========================================
class PerlinNoise:
    @staticmethod
    def noise(x, z):
        # Función matemática pseudo-aleatoria coherente para simular Perlin Noise infinito continuo
        X = int(math.floor(x)) & 255
        Z = int(math.floor(z)) & 255
        fx = x - math.floor(x)
        fz = z - math.floor(z)
        # Suavizado bicúbico
        u = fx * fx * (3.0 - 2.0 * fx)
        v = fz * fz * (3.0 - 2.0 * fz)
        
        # Hash simple
        n = X + Z * 57
        val1 = math.sin(n) * 43758.5453 % 1
        val2 = math.sin(n + 1) * 43758.5453 % 1
        val3 = math.sin(n + 57) * 43758.5453 % 1
        val4 = math.sin(n + 58) * 43758.5453 % 1
        
        txt1 = val1 + u * (val2 - val1)
        txt2 = val3 + u * (val4 - val3)
        return txt1 + v * (txt2 - txt1)

    @classmethod
    def get_height(cls, x, z):
        # Suma de octavas fractales de ruido para dar relieve realista
        y = cls.noise(x * 0.01, z * 0.01) * 20.0
        y += cls.noise(x * 0.05, z * 0.05) * 5.0
        return y - 5.0

# ==========================================
# COMPONENTE 5: CHUNKS DE TERRENO DINÁMICOS
# ==========================================
class Chunk:
    def __init__(self, chunk_x, chunk_z):
        self.chunk_x = chunk_x
        self.chunk_z = chunk_z
        self.vertices = []
        self.indices = []
        self.generate_mesh()
        self.setup_buffers()

    def generate_mesh(self):
        x_start = self.chunk_x * (CHUNK_SIZE - 1)
        z_start = self.chunk_z * (CHUNK_SIZE - 1)

        # Generar Vértices, Normales y Coordenadas UV de textura
        for z in range(CHUNK_SIZE):
            for x in range(CHUNK_SIZE):
                world_x = (x_start + x) * CHUNK_SCALE
                world_z = (z_start + z) * CHUNK_SCALE
                world_y = PerlinNoise.get_height(world_x, world_z)
                
                u = x / (CHUNK_SIZE - 1)
                v = z / (CHUNK_SIZE - 1)
                
                # Posición (x,y,z), Normales base (0,1,0), UV (u,v)
                self.vertices.extend([world_x, world_y, world_z, 0.0, 1.0, 0.0, u, v])

        # Generar Triángulos Indexados (EBO)
        for z in range(CHUNK_SIZE - 1):
            for x in range(CHUNK_SIZE - 1):
                top_left = z * CHUNK_SIZE + x
                top_right = top_left + 1
                bottom_left = (z + 1) * CHUNK_SIZE + x
                bottom_right = bottom_left + 1
                self.indices.extend([top_left, bottom_left, top_right])
                self.indices.extend([top_right, bottom_left, bottom_right])

        self.vertices = np.array(self.vertices, dtype=np.float32)
        self.indices = np.array(self.indices, dtype=np.uint32)

    def setup_buffers(self):
        self.VAO = glGenVertexArrays(1)
        self.VBO = glGenBuffers(1)
        self.EBO = glGenBuffers(1)

        glBindVertexArray(self.VAO)
        glBindBuffer(GL_ARRAY_BUFFER, self.VBO)
        glBufferData(GL_ARRAY_BUFFER, self.vertices.nbytes, self.vertices, GL_STATIC_DRAW)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.EBO)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, self.indices.nbytes, self.indices, GL_STATIC_DRAW)

        # Layout Atributos [Posición (3) | Normales (3) | UV (2)] = 8 floats * 4 bytes = 32 stride
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(12))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(24))
        glEnableVertexAttribArray(2)

    def draw(self):
        glBindVertexArray(self.VAO)
        glDrawElements(GL_TRIANGLES, len(self.indices), GL_UNSIGNED_INT, None)

    def destroy(self):
        glDeleteVertexArrays(1, [self.VAO])
        glDeleteBuffers(1, [self.VBO])
        glDeleteBuffers(1, [self.EBO])

# ==========================================
# COMPONENTE 6: DOMO DE CIELO PROCEDURAL (SKYBOX)
# ==========================================
class Skybox:
    def __init__(self):
        # Cubo unitario para proyectar el degradado del cielo artificial
        self.vertices = np.array([
            -1.0,  1.0, -1.0, -1.0, -1.0, -1.0,  1.0, -1.0, -1.0,  1.0, -1.0, -1.0,  1.0,  1.0, -1.0, -1.0,  1.0, -1.0,
            -1.0, -1.0,  1.0, -1.0, -1.0, -1.0, -1.0,  1.0, -1.0, -1.0,  1.0, -1.0, -1.0,  1.0,  1.0, -1.0, -1.0,  1.0,
             1.0, -1.0, -1.0,  1.0, -1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0, -1.0,  1.0, -1.0, -1.0,
            -1.0, -1.0,  1.0, -1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0, -1.0,  1.0, -1.0, -1.0,  1.0,
            -1.0,  1.0, -1.0,  1.0,  1.0, -1.0,  1.0,  1.0,  1.0,  1.0,  1.0,  1.0, -1.0,  1.0,  1.0, -1.0,  1.0, -1.0,
            -1.0, -1.0, -1.0, -1.0, -1.0,  1.0,  1.0, -1.0, -1.0,  1.0, -1.0, -1.0, -1.0, -1.0,  1.0,  1.0, -1.0,  1.0
        ], dtype=np.float32)
        
        self.VAO = glGenVertexArrays(1)
        self.VBO = glGenBuffers(1)
        glBindVertexArray(self.VAO)
        glBindBuffer(GL_ARRAY_BUFFER, self.VBO)
        glBufferData(GL_ARRAY_BUFFER, self.vertices.nbytes, self.vertices, GL_STATIC_DRAW)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)

    def draw(self):
        glDepthFunc(GL_LEQUAL) # Cambiar función de profundidad para que el cielo quede siempre al fondo
        glBindVertexArray(self.VAO)
        glDrawArrays(GL_TRIANGLES, 0, 36)
        glDepthFunc(GL_LESS)

# ==========================================
# CÓDIGO FUENTE DE LOS SOMBREANDORES (GLSL)
# ==========================================
terrain_vertex = """#version 330 core
layout (location = 0) in vec3 aPos;
layout (location = 1) in vec3 aNormal;
layout (location = 2) in vec2 aTexCoords;
out vec3 FragPos;
out vec3 Normal;
out vec2 TexCoords;
out float Height;
uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;
void main() {
    FragPos = vec3(model * vec4(aPos, 1.0));
    Normal = mat3(transpose(inverse(model))) * aNormal;
    TexCoords = aTexCoords;
    Height = aPos.y;
    gl_Position = projection * view * vec4(FragPos, 1.0);
}"""

terrain_fragment = """#version 330 core
out vec4 FragColor;
in vec3 FragPos;
in vec3 Normal;
in vec2 TexCoords;
in float Height;
uniform vec3 lightPos;
uniform vec3 lightColor;

// Generador de textura procedural corregido con funciones nativas de GLSL
float proceduralTexture(vec2 uv) {
    vec2 f = fract(sin(uv * 124.23) * 43758.54);
    return mix(0.85, 1.0, f.x * f.y);
}

void main() {
    vec3 colorBase = vec3(0.12, 0.48, 0.18); // Pasto ESCOM
    if(Height > 4.0) colorBase = mix(vec3(0.12, 0.48, 0.18), vec3(0.42, 0.32, 0.21), clamp((Height-4.0)/6.0, 0.0, 1.0)); // Roca
    if(Height > 12.0) colorBase = mix(vec3(0.42, 0.32, 0.21), vec3(0.98, 0.98, 0.98), clamp((Height-12.0)/5.0, 0.0, 1.0)); // Nieve
    
    // Inyección de la textura procedural
    colorBase *= proceduralTexture(TexCoords * 50.0);

    // Iluminación Diffuse (Lambert)
    vec3 norm = normalize(Normal);
    vec3 lightDir = normalize(lightPos - FragPos);
    float diff = max(dot(norm, lightDir), 0.0);
    vec3 diffuse = diff * lightColor;
    vec3 ambient = 0.3 * lightColor;

    FragColor = vec4((ambient + diffuse) * colorBase, 1.0);
}"""

sky_vertex = """#version 330 core
layout (location = 0) in vec3 aPos;
out vec3 TexCoords;
uniform mat4 view;
uniform mat4 projection;
void main() {
    TexCoords = aPos;
    vec4 pos = projection * view * vec4(aPos, 1.0);
    gl_Position = pos.xyww; // Forzar el cielo al plano de corte lejano z=1
}"""

sky_fragment = """#version 330 core
out vec4 FragColor;
in vec3 TexCoords;
void main() {
    // Degradado matemático procedural para simular la atmósfera del cielo
    float y = normalize(TexCoords).y;
    vec3 skyColor = mix(vec3(0.4, 0.64, 0.88), vec3(0.12, 0.28, 0.54), clamp(y, 0.0, 1.0));
    FragColor = vec4(skyColor, 1.0);
}"""

# --- MATEMÁTICAS AUXILIARES (REEMPLAZO DE GLM) ---
def perspective(fov, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov) / 2.0)
    return np.array([[f/aspect,0,0,0], [0,f,0,0], [0,0,-(far+near)/(far-near),-(2*far*near)/(far-near)], [0,0,-1,0]], dtype=np.float32).T

def look_at(eye, center, up):
    zaxis = eye - center; zaxis /= np.linalg.norm(zaxis)
    xaxis = np.cross(up, zaxis); xaxis /= np.linalg.norm(xaxis)
    yaxis = np.cross(zaxis, xaxis)
    return np.array([[xaxis[0],yaxis[0],zaxis[0],0], [xaxis[1],yaxis[1],zaxis[1],0], [xaxis[2],yaxis[2],zaxis[2],0], [-np.dot(xaxis,eye),-np.dot(yaxis,eye),-np.dot(zaxis,eye),1]], dtype=np.float32)

# ==========================================
# COMPONENTE BUCLE PRINCIPAL (GAME LOOP)
# ==========================================
def main():
    game = GameWindow(SCR_WIDTH, SCR_HEIGHT, "Simulador de Terreno Infinito Nivel Videojuego - ESCOM")
    player = Player(game.window)
    
    terrain_shader = Shader(terrain_vertex, terrain_fragment)
    sky_shader = Shader(sky_vertex, sky_fragment)
    skybox = Skybox()

    chunks = {} # Diccionario contenedor de Chunks activos en memoria RAM/VRAM
    
    last_time = time.time()
    frame_count = 0
    fps_timer = 0.0

    while not glfw.window_should_close(game.window):
        current_time = time.time()
        delta_time = current_time - last_time
        last_time = current_time
        
        # --- MONITOREO DE RENDIMIENTO (FPS NATIVOS) ---
        frame_count += 1
        fps_timer += delta_time
        if fps_timer >= 1.0:
            # Imprime directo en la barra superior de la ventana del simulador para el profesor
            glfw.set_window_title(game.window, f"Motor Gráfico ESCOM | FPS: {frame_count} | Rendimiento GPU: {delta_time*1000:.2f} ms")
            frame_count = 0
            fps_timer = 0.0

        glfw.poll_events()
        player.update(delta_time)

        # Salir con ESCAPE
        if glfw.get_key(game.window, glfw.KEY_ESCAPE) == glfw.PRESS:
            glfw.set_window_should_close(game.window, True)

        glClearColor(0.1, 0.1, 0.1, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # Matrices globales de Proyección y Vista (Cámara)
        proj = perspective(45.0, SCR_WIDTH/SCR_HEIGHT, 0.1, 300.0)
        view = look_at(player.pos, player.pos + player.front, player.up)

        # --- 1. RENDERIZAR EL CIELO (SKYBOX) ---
        sky_shader.use()
        sky_shader.set_mat4("projection", proj)
        # Quitar traslación a la matriz de vista para que el cielo siga siempre al jugador
        view_sky = np.array(view, dtype=np.float32)
        view_sky[3, 0:3] = 0.0
        sky_shader.set_mat4("view", view_sky)
        skybox.draw()

        # --- 2. GESTIÓN Y RENDERIZADO DEL TERRENO INFINITO (CHUNKS) ---
        current_chunk_x = int(math.floor(player.pos[0] / ((CHUNK_SIZE - 1) * CHUNK_SCALE)))
        current_chunk_z = int(math.floor(player.pos[2] / ((CHUNK_SIZE - 1) * CHUNK_SCALE)))

        terrain_shader.use()
        terrain_shader.set_mat4("projection", proj)
        terrain_shader.set_mat4("view", view)
        terrain_shader.set_vec3("lightPos", player.pos[0] + 30, 60.0, player.pos[2] + 30) # Luz cenital móvil con el jugador
        terrain_shader.set_vec3("lightColor", 1.0, 1.0, 0.95)

        # Cargar Chunks dentro del rango de visión
        active_coords = set()
        for z in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):
            for x in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):
                cx = current_chunk_x + x
                cz = current_chunk_z + z
                active_coords.add((cx, cz))
                
                if (cx, cz) not in chunks:
                    chunks[(cx, cz)] = Chunk(cx, cz) # Generación procedural al vuelo en tiempo real

        # Dibujar Chunks cargados
        for coord, chunk in list(chunks.items()):
            if coord in active_coords:
                model = np.identity(4, dtype=np.float32)
                terrain_shader.set_mat4("model", model)
                chunk.draw()
            else:
                # Descargar Chunks lejanos (Garbage Collector de VRAM)
                chunk.destroy()
                del chunks[coord]

        glfw.swap_buffers(game.window)

    # Limpieza final antes de cerrar el juego
    for chunk in chunks.values():
        chunk.destroy()
    glfw.terminate()

if __name__ == "__main__":
    main()