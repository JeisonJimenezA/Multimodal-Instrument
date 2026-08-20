"""
Central configuration module for the Emotional Well-being Assessment System.

This module contains all the configuration constants and settings used throughout
the application. It includes:
- Screen and display settings
- Color schemes and UI constants
- Typography definitions
- Asset paths for multimedia resources
- Questionnaire items and text content
- Standardization protocol parameters for short-response detection

The configuration is centralized here to maintain consistency across the application
and facilitate easy modifications of the experiment parameters.

Note:
    All paths are relative to the project root directory.
    Screen dimensions are automatically detected from the system.
"""


import os
import pygame


pygame.init()
SCREEN = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
SCREEN_WIDTH, SCREEN_HEIGHT = SCREEN.get_size()
FPS = 60


class Colors:
    """
    Color definitions for the application's user interface.
    
    This class defines the color scheme used throughout the application.
    All colors are defined as RGB tuples with values from 0 to 255.
    
    Attributes:
        BACKGROUND (tuple): Main background color (242, 245, 250)
        PRIMARY (tuple): Primary brand color (26, 115, 191)
        SECONDARY (tuple): Secondary/complementary color (255, 255, 255)
        ACCENT (tuple): Accent color for highlights (235, 240, 250)
        TEXT_DARK (tuple): Primary text color (13, 13, 13)
        TEXT_LIGHT (tuple): Secondary text color (77, 77, 77)
        SUCCESS (tuple): Success/confirmation color (38, 173, 97)
        BORDER (tuple): Border color for UI elements (191, 191, 191)
        BUTTON_IDLE (tuple): Default button state color (235, 240, 250)
        BUTTON_HOVER (tuple): Button hover state color (204, 217, 242)
        BUTTON_ACTIVE (tuple): Button active state color (26, 115, 191)
        CARD_SHADOW (tuple): Shadow color for cards (217, 217, 217)
    """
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


base_size = min(SCREEN_WIDTH, SCREEN_HEIGHT) / 30

class Typography:
    """
    Typography scale for the application.
    
    Defines font sizes for different text elements, calculated relative to the screen size
    for consistent appearance across different resolutions.
    
    The base size is calculated as screen_size/30, and all other sizes are derived
    from this base using multipliers.
    
    Attributes:
        TITLE (int): Largest text size, used for main titles (base * 1.2)
        HEADING (int): Secondary heading size (base * 0.9)
        BODY_LARGE (int): Large body text (base * 0.8)
        BODY_MEDIUM (int): Standard body text (base * 0.65)
        BODY_SMALL (int): Small body text (base * 0.55)
        CAPTION (int): Smallest text size for captions (base * 0.45)
    """
    TITLE = int(base_size * 1.2)
    HEADING = int(base_size * 0.9)
    BODY_LARGE = int(base_size * 0.8)
    BODY_MEDIUM = int(base_size * 0.65)
    BODY_SMALL = int(base_size * 0.55)
    CAPTION = int(base_size * 0.45)


# Base directory for all multimedia assets, resolved relative to this file
# to ensure portability across different execution environments.
BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')


class Assets:
    """
    Asset path configuration for multimedia resources.
    
    This class defines the file paths for all multimedia assets used in the application,
    including character images, videos, and audio files.
    
    The paths are organized by character and asset type, using dictionary structures
    for easy access and modification.
    
    Attributes:
        CHARACTERS (dict): A nested dictionary containing all character-related assets:
            - 'image': Path to character's profile image
            - 'intro_video': Path to character's introduction video (Order A)
            - 'intro_audio': Path to character's introduction audio (Order A)
            - 'intro_cuestionarios_video': Path to intro for questionnaires first (Order B)
            - 'intro_cuestionarios_audio': Path to intro audio for questionnaires (Order B)
            - 'intro_entrevista_video': Path to transition to interview (Order B)
            - 'intro_entrevista_audio': Path to transition audio to interview (Order B)
            - 'formularios_video': Path to character's questionnaires transition (Order A)
            - 'formularios_audio': Path to character's questionnaires audio (Order A)
            - 'followup_video': Path to character's short-response followup prompt video
            - 'followup_audio': Path to character's short-response followup prompt audio
            - 'videos': Dictionary of paths to question videos
            - 'audios': Dictionary of paths to question audio files

    Notes on followup assets:
        The followup video and audio correspond to the standardized neutral prompt
        delivered by the avatar when a participant's response falls below the minimum
        duration threshold defined in Protocol.MIN_RESPONSE_DURATION. The avatar
        reads the text defined in Protocol.FOLLOWUP_PROMPT_TEXT.

        Expected filenames:
            assets/Ana/followup.mp4
            assets/Ana/followup_audio.wav
            assets/David/followup.mp4
            assets/David/followup_audio.wav
    """
    CHARACTERS = {
        'Ana': {
            'image': os.path.join(BASE_DIR, 'Ana', 'Ana.jpg'),
            # Order A: Interview first, then questionnaires
            'intro_video': os.path.join(BASE_DIR, 'Ana', 'intro.mp4'),
            'intro_audio': os.path.join(BASE_DIR, 'Ana', 'intro_audio.wav'),
            'intro_srt':   os.path.join(BASE_DIR, 'Ana', 'intro.srt'),
            'formularios_video': os.path.join(BASE_DIR, 'Ana', 'formularios.mp4'),
            'formularios_audio': os.path.join(BASE_DIR, 'Ana', 'formularios_audio.wav'),
            'formularios_srt':   os.path.join(BASE_DIR, 'Ana', 'formularios.srt'),
            # Order B: Questionnaires first, then interview
            'intro_cuestionarios_video': os.path.join(BASE_DIR, 'Ana', 'intro_cuestionarios.mp4'),
            'intro_cuestionarios_audio': os.path.join(BASE_DIR, 'Ana', 'intro_cuestionarios_audio.wav'),
            'intro_cuestionarios_srt':   os.path.join(BASE_DIR, 'Ana', 'intro_cuestionarios.srt'),
            'intro_entrevista_video': os.path.join(BASE_DIR, 'Ana', 'intro_entrevista.mp4'),
            'intro_entrevista_audio': os.path.join(BASE_DIR, 'Ana', 'intro_entrevista_audio.wav'),
            'intro_entrevista_srt':   os.path.join(BASE_DIR, 'Ana', 'intro_entrevista.srt'),
            # Short-response standardization followup prompt
            'followup_video': os.path.join(BASE_DIR, 'Ana', 'followup.mp4'),
            'followup_audio': os.path.join(BASE_DIR, 'Ana', 'followup_audio.wav'),
            'followup_srt':   os.path.join(BASE_DIR, 'Ana', 'followup.srt'),
            # Interview questions
            'videos': {f'q{i}': os.path.join(BASE_DIR, 'Ana', f'q{i}.mp4') for i in range(1, 5)},
            'audios': {f'q{i}': os.path.join(BASE_DIR, 'Ana', f'q{i}_audio.wav') for i in range(1, 5)},
            'srts':   {f'q{i}': os.path.join(BASE_DIR, 'Ana', f'q{i}.srt') for i in range(1, 5)},
        },
        'David': {
            'image': os.path.join(BASE_DIR, 'David', 'David.jpg'),
            # Order A: Interview first, then questionnaires
            'intro_video': os.path.join(BASE_DIR, 'David', 'intro.mp4'),
            'intro_audio': os.path.join(BASE_DIR, 'David', 'intro_audio.wav'),
            'intro_srt':   os.path.join(BASE_DIR, 'David', 'intro.srt'),
            'formularios_video': os.path.join(BASE_DIR, 'David', 'formularios.mp4'),
            'formularios_audio': os.path.join(BASE_DIR, 'David', 'formularios_audio.wav'),
            'formularios_srt':   os.path.join(BASE_DIR, 'David', 'formularios.srt'),
            # Order B: Questionnaires first, then interview
            'intro_cuestionarios_video': os.path.join(BASE_DIR, 'David', 'intro_cuestionarios.mp4'),
            'intro_cuestionarios_audio': os.path.join(BASE_DIR, 'David', 'intro_cuestionarios_audio.wav'),
            'intro_cuestionarios_srt':   os.path.join(BASE_DIR, 'David', 'intro_cuestionarios.srt'),
            'intro_entrevista_video': os.path.join(BASE_DIR, 'David', 'intro_entrevista.mp4'),
            'intro_entrevista_audio': os.path.join(BASE_DIR, 'David', 'intro_entrevista_audio.wav'),
            'intro_entrevista_srt':   os.path.join(BASE_DIR, 'David', 'intro_entrevista.srt'),
            # Short-response standardization followup prompt
            'followup_video': os.path.join(BASE_DIR, 'David', 'followup.mp4'),
            'followup_audio': os.path.join(BASE_DIR, 'David', 'followup_audio.wav'),
            'followup_srt':   os.path.join(BASE_DIR, 'David', 'followup.srt'),
            # Interview questions
            'videos': {f'q{i}': os.path.join(BASE_DIR, 'David', f'q{i}.mp4') for i in range(1, 5)},
            'audios': {f'q{i}': os.path.join(BASE_DIR, 'David', f'q{i}_audio.wav') for i in range(1, 5)},
            'srts':   {f'q{i}': os.path.join(BASE_DIR, 'David', f'q{i}.srt') for i in range(1, 5)},
        }
    }


class Protocol:
    """
    Experimental protocol parameters for the assessment session.

    This class centralizes all parameters that govern the behavioral rules
    of the data collection protocol, ensuring consistency and traceability
    across sessions. Modifying values here propagates automatically to all
    screens and recording logic without requiring code changes elsewhere.

    Attributes:
        MIN_RESPONSE_DURATION (int): Minimum acceptable response duration in seconds.
            Responses shorter than this threshold trigger the standardized followup
            prompt delivered by the avatar. This value should be agreed upon by the
            research team and documented in the study protocol.

        FOLLOWUP_PROMPT_TEXT (str): The standardized neutral text displayed on screen
            alongside the avatar video during the followup prompt. This text must match
            exactly what the avatar says in the followup audio/video assets to ensure
            consistency between the visual and auditory modalities.

            The wording follows non-directive interviewing principles: it validates the
            participant's prior response, invites elaboration without introducing new
            content, and preserves participant autonomy through open-ended phrasing.

    Notes:
        The followup prompt is triggered at most once per question. If the participant's
        extended response is also short, it is accepted without further prompting to
        avoid generating undue pressure during the assessment.

        Question 4 is exempt from the followup protocol when skipped via the OMITIR
        button, since skipping is itself a valid and pre-planned response option.
    """
    MIN_RESPONSE_DURATION = 15  # Seconds below which the followup prompt is triggered

    FOLLOWUP_PROMPT_TEXT = (
        "Entiendo. ¿Podrías contarme un poco más sobre eso?\n"
        "Tómate el tiempo que necesites."
    )


class Questionnaires:
    """
    Question banks and assessment content.
    
    This class contains all the text content for interviews and standardized
    questionnaires used in the assessment. It includes both custom interview
    questions and validated psychological assessment tools (PHQ-9 and GAD-7).
    
    Attributes:
        INTERVIEW_QUESTIONS (list): List of open-ended interview questions
        PHQ9_ITEMS (list): The 9 items of the Patient Health Questionnaire (PHQ-9)
        GAD7_ITEMS (list): The 7 items of the Generalized Anxiety Disorder scale (GAD-7)
        LIKERT_OPTIONS (list): Response options for Likert-scale items
    """
    INTERVIEW_QUESTIONS = [
        "\n ¿Cómo te has sentido en general durante las últimas dos semanas?\n ¿Has notado cambios en tu estado de ánimo o en tus emociones?",
        "\n ¿En qué momentos específicos te has sentido ansioso/a o preocupado/a recientemente? \n ¿Cómo has manejado esas situaciones?",
        "\n Reflexiona sobre cualquier cambio en tus patrones de sueño, apetito o niveles de energía. ¿Has notado algo diferente?",
        "\n Si hay algo más que quieras compartir sobre tu bienestar emocional o mental, este es tu espacio. \n Siéntete libre de expresarte con confianza."
    ]
    
    PHQ9_ITEMS = [
        "\n Poco interés o placer en hacer cosas",
        "\n Se ha sentido decaído(a), deprimido(a) o sin esperanzas",
        "\n Ha tenido dificultad para quedarse o permanecer dormido(a), o ha dormido demasiado",
        "\n Se ha sentido cansado(a) o con poca energía",
        "\n Sin apetito o ha comido en exceso",
        "\n Se ha sentido mal con usted mismo(a) – o que es un fracaso o que ha quedado mal con usted mismo(a) o con su familia",
        "\n Ha tenido dificultad para concentrarse en ciertas actividades, tales como leer o ver la televisión",
        "\n ¿Se ha movido o hablado tan lento que otras personas podrían haberlo notado? o lo contrario – muy inquieto(a) o agitado(a) que ha estado moviéndose mucho más de lo normal",
        "\n Pensamientos de que estaría mejor muerto(a) o de lastimarse de alguna manera"
    ]
    
    GAD7_ITEMS = [
        "\n Se ha sentido nervioso(a), ansioso(a) o con los nervios de punta",
        "\n No ha sido capaz de parar o controlar su preocupación",
        "\n Se ha preocupado demasiado por motivos diferentes",
        "\n Ha tenido dificultad para relajarse",
        "\n Se ha sentido tan inquieto(a) que no ha podido quedarse quieto(a)",
        "\n Se ha molestado o irritado fácilmente",
        "\n Ha tenido miedo de que algo terrible fuera a pasar"
    ]
    
    LIKERT_OPTIONS = [
        "Ningún día",
        "Varios días",
        "Más de la mitad\nde los días",
        "Casi todos\nlos días"
    ]


# Global variable to store the currently selected character
SELECTED_CHARACTER = None

# Global variable to store the experimental order assigned to the participant
# 'A': Interview first, then questionnaires
# 'B': Questionnaires first, then interview
EXPERIMENTAL_ORDER = None