"""
Configuración central del experimento
"""
import os
import pygame

# ============================================
# CONFIGURACIÓN DE PANTALLA
# ============================================
pygame.init()
SCREEN = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
SCREEN_WIDTH, SCREEN_HEIGHT = SCREEN.get_size()
FPS = 60

# ============================================
# COLORES
# ============================================
class Colors:
    BACKGROUND = (242, 245, 250)
    PRIMARY = (26, 115, 191)
    SECONDARY = (255, 255, 255)
    ACCENT = (235, 240, 250)
    TEXT_DARK = (13, 13, 13)
    TEXT_LIGHT = (77, 77, 77)
    SUCCESS = (38, 173, 97)
    BORDER = (191, 191, 191)
    BUTTON_IDLE = (235, 240, 250)
    BUTTON_HOVER = (204, 217, 242)
    BUTTON_ACTIVE = (26, 115, 191)
    CARD_SHADOW = (217, 217, 217)

# ============================================
# TIPOGRAFÍA
# ============================================
base_size = min(SCREEN_WIDTH, SCREEN_HEIGHT) / 30

class Typography:
    TITLE = int(base_size * 1.2)
    HEADING = int(base_size * 0.9)
    BODY_LARGE = int(base_size * 0.8)
    BODY_MEDIUM = int(base_size * 0.65)
    BODY_SMALL = int(base_size * 0.55)
    CAPTION = int(base_size * 0.45)

# ============================================
# RUTAS DE ASSETS
# ============================================
BASE_DIR = r'C:\IA\multimodal_instrument\assets'

class Assets:
    CHARACTERS = {
        'Ana': {
            'image': os.path.join(BASE_DIR, 'Ana', 'Ana.jpg'),
            'intro_video': os.path.join(BASE_DIR, 'Ana', 'intro.mp4'),
            'intro_audio': os.path.join(BASE_DIR, 'Ana', 'intro_audio.wav'),
            'videos': {f'q{i}': os.path.join(BASE_DIR, 'Ana', f'q{i}.mp4') for i in range(1, 5)},
            'audios': {f'q{i}': os.path.join(BASE_DIR, 'Ana', f'q{i}_audio.wav') for i in range(1, 5)},
        },
        'David': {
            'image': os.path.join(BASE_DIR, 'David', 'David.jpg'),
            'intro_video': os.path.join(BASE_DIR, 'David', 'intro.mp4'),
            'intro_audio': os.path.join(BASE_DIR, 'David', 'intro_audio.wav'),
            'videos': {f'q{i}': os.path.join(BASE_DIR, 'David', f'q{i}.mp4') for i in range(1, 5)},
            'audios': {f'q{i}': os.path.join(BASE_DIR, 'David', f'q{i}_audio.wav') for i in range(1, 5)},
        }
    }

# ============================================
# CUESTIONARIOS
# ============================================
class Questionnaires:
    INTERVIEW_QUESTIONS = [
        "¿Cómo te has sentido en general durante las últimas dos semanas?",
        "¿En qué momentos específicos te has sentido ansioso/a o preocupado/a recientemente?",
        "Reflexiona sobre cualquier cambio en tus patrones de sueño, apetito o niveles de energía.",
        "Si hay algo más que quieras compartir sobre tu bienestar emocional o mental, siéntete libre de hacerlo ahora."
    ]
    
    PHQ9_ITEMS = [
        "Poco interés o placer en hacer cosas",
        "Se ha sentido decaído(a), deprimido(a) o sin esperanzas",
        "Ha tenido dificultad para quedarse o permanecer dormido(a), o ha dormido demasiado",
        "Se ha sentido cansado(a) o con poca energía",
        "Sin apetito o ha comido en exceso",
        "Se ha sentido mal con usted mismo(a)",
        "Ha tenido dificultad para concentrarse en ciertas actividades",
        "Se ha movido o hablado tan lento que otras personas podrían haberlo notado",
        "Pensamientos de que estaría mejor muerto(a) o de lastimarse de alguna manera"
    ]
    
    GAD7_ITEMS = [
        "Se ha sentido nervioso(a), ansioso(a) o con los nervios de punta",
        "No ha sido capaz de parar o controlar su preocupación",
        "Se ha preocupado demasiado por motivos diferentes",
        "Ha tenido dificultad para relajarse",
        "Se ha sentido tan inquieto(a) que no ha podido quedarse quieto(a)",
        "Se ha molestado o irritado fácilmente",
        "Ha tenido miedo de que algo terrible fuera a pasar"
    ]
    
    LIKERT_OPTIONS = [
        "Ningún día",
        "Varios días",
        "Más de la mitad\nde los días",
        "Casi todos\nlos días"
    ]

# Variable global para el personaje seleccionado
SELECTED_CHARACTER = None