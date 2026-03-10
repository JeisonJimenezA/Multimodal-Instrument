"""
Emotional Well-being Assessment System.

This module serves as the main entry point for the application. It orchestrates the flow
of the experiment, managing different screens and data collection phases.

The application follows a sequential flow with counterbalancing:
1. Demographic data collection
2. Character selection
3. Random assignment to experimental order (A or B)
   - Order A: Video interview → PHQ-9 → GAD-7
   - Order B: PHQ-9 → GAD-7 → Video interview
4. Data storage and experiment completion

The system uses Pygame for the graphical interface and implements a screen-based
navigation system where each screen handles its own state and logic.

Author: Jeison Jimenez
Date: October 2025
Modified: Added counterbalancing support
"""
import pygame
import pyaudio
import sys
import cv2
import random
from datetime import datetime

# Import application modules
from config import *
from screens import *
from data_manager import DataManager, get_next_participant_id


def check_devices():
    """
    Verify that the camera and microphone are available before starting a session.

    Opens each device briefly to confirm it is accessible, then releases it
    immediately. If one or both devices are unavailable, displays a blocking
    error screen listing the missing devices and exits on user confirmation.
    """
    
    missing = []

    # Check camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        missing.append('Cámara')
    else:
        cap.release()

    # Check microphone
    try:
        audio = pyaudio.PyAudio()
        if audio.get_device_count() == 0:
            missing.append('Micrófono')
        else:
            try:
                stream = audio.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=44100,
                    input=True,
                    frames_per_buffer=1024
                )
                stream.close()
            except Exception:
                missing.append('Micrófono')
        audio.terminate()
    except Exception:
        missing.append('Micrófono')

    if missing:
        error_screen = DeviceErrorScreen(SCREEN, missing)
        error_screen.run()

def main():
    """
    Main function that orchestrates the experiment flow with counterbalancing.
    
    This function manages the complete lifecycle of the experiment:
    - Initializes the display and UI components
    - Collects demographic information
    - Handles character selection
    - Randomly assigns experimental order (A or B)
    - Conducts video interviews and psychological questionnaires in assigned order
    - Saves collected data
    
    The function implements counterbalancing to eliminate order effects:
    - Order A (50%): Interview → PHQ-9 → GAD-7
    - Order B (50%): PHQ-9 → GAD-7 → Interview
    
    Returns:
        None. The function exits the application upon completion.
    
    Raises:
        SystemExit: If the application is closed or encounters a critical error.
    """
    
    # Configure display window
    pygame.display.set_caption('Evaluación de Bienestar Emocional')

    # PHASE 0: Hardware Validation
    check_devices()
    
    # PHASE 1: Demographic Data Collection
    demo_screen = DemographicScreen(SCREEN)
    demo_info = demo_screen.run()
    
    # PHASE 2: Character Selection
    char_screen = CharacterScreen(SCREEN)
    selected_character = char_screen.run()
    
    # Verify character selection
    if selected_character is None:
        print("ERROR: No se seleccionó ningún personaje")
        pygame.quit()
        sys.exit(1)
    
    print(f"Personaje seleccionado: {selected_character}")
    
    # PHASE 3: Random Assignment to Experimental Order
    experimental_order = random.choice(['A', 'B'])
    print(f"Orden experimental asignado: {experimental_order}")
    
    # PHASE 4: Initialize Data Manager
    participant_id = get_next_participant_id()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    data_manager = DataManager(participant_id, timestamp, demo_info, selected_character, experimental_order)
    
    # PHASE 5: Welcome Screen
    welcome_text = (f"ID del Participante: {participant_id}\n\n"
                   f"Personaje: {selected_character}\n\n"
                   f"Orden: {'Entrevista → Cuestionarios' if experimental_order == 'A' else 'Cuestionarios → Entrevista'}\n\n\n"
                   f"En este estudio exploraremos aspectos de tu bienestar emocional "
                   f"a través de una entrevista y formularios estandarizados.")
    
    welcome_screen = InfoScreen(
        SCREEN, 
        "Bienvenido al Estudio",
        "Investigación sobre Bienestar Emocional",
        welcome_text,
        "COMENZAR",
        selected_character=selected_character
    )
    welcome_screen.run()
    
    # PHASE 6: Execute Experimental Protocol Based on Assigned Order
    if experimental_order == 'A':
        # ORDER A: Interview → Questionnaires
        run_interview_first(data_manager, selected_character)
    else:
        # ORDER B: Questionnaires → Interview
        run_questionnaires_first(data_manager, selected_character)
    
    # PHASE 7: Save Data and Finish
    phq9_score = sum([item['Valor_Respuesta'] for item in data_manager.phq9_data])
    gad7_score = sum([item['Valor_Respuesta'] for item in data_manager.gad7_data])
    data_manager.add_scores(phq9_score, gad7_score)
    save_success = data_manager.save_to_excel()
    
    final_message = (f"{'Datos guardados exitosamente' if save_success else 'Error al guardar datos'}\n\n"
                    f"ID: {participant_id}\n"
                    f"Orden: {experimental_order}\n\n"
                    f"Gracias por tu participación en este estudio.")
    
    completion_screen = InfoScreen(
        SCREEN,
        "¡Estudio Completado!",
        "Gracias por tu participación",
        final_message,
        "FINALIZAR",
        progress=1.0,
        selected_character=selected_character
    )
    completion_screen.run()
    
    # Exit cleanly
    pygame.quit()
    sys.exit()


def run_interview_first(data_manager, selected_character):
    """
    Execute experimental protocol: Interview → PHQ-9 → GAD-7 (Order A).
    
    Args:
        data_manager (DataManager): Data manager instance for storing responses
        selected_character (str): Name of selected virtual interviewer
    """
    # PART 1: Interview Introduction
    interview_intro_text = (f"En esta sección responderás {len(Questionnaires.INTERVIEW_QUESTIONS)} "
                           f"preguntas sobre tu bienestar emocional.\n{selected_character} te "
                           f"acompañará durante el desarrollo de la entrevista.")
    
    interview_intro = InfoScreen(
        SCREEN,
        "Parte 1: Entrevista Personal",
        "Respuestas en audio y video",
        interview_intro_text,
        "CONTINUAR",
        show_video=True,
        video_type='intro',  # Uses intro.mp4
        selected_character=selected_character
    )
    interview_intro.run()
    
    # Execute interview questions
    for i, question in enumerate(Questionnaires.INTERVIEW_QUESTIONS, 1):
        print(f"Iniciando pregunta {i} con personaje: {selected_character}")
        interview_screen = InterviewScreen(
            SCREEN, 
            i, 
            question, 
            data_manager, 
            selected_character
        )
        interview_screen.run()
    
    # PART 2: Questionnaires
    questionnaire_intro = InfoScreen(
        SCREEN,
        "Parte 2: Formularios",
        "PHQ-9 y GAD-7",
        "\nA continuación, completarás dos formularios estandarizados que nos ayudarán a comprender mejor cómo te has sentido durante las últimas dos semanas.",
        "COMENZAR",
        show_video=True,
        video_type='formularios',  # Uses formularios.mp4
        selected_character=selected_character
    )
    questionnaire_intro.run()
    
    # Execute questionnaires
    execute_questionnaires(data_manager, selected_character)


def run_questionnaires_first(data_manager, selected_character):
    """
    Execute experimental protocol: PHQ-9 → GAD-7 → Interview (Order B).
    
    Args:
        data_manager (DataManager): Data manager instance for storing responses
        selected_character (str): Name of selected virtual interviewer
    """
    # PART 1: Questionnaires Introduction
    questionnaire_intro = InfoScreen(
        SCREEN,
        "Parte 1: Formularios",
        "PHQ-9 y GAD-7",
        "\nA continuación, completarás dos formularios estandarizados que nos ayudarán a comprender mejor cómo te has sentido durante las últimas dos semanas.",
        "COMENZAR",
        show_video=True,
        video_type='intro_cuestionarios',  # Uses intro_cuestionarios.mp4 (NEW)
        selected_character=selected_character
    )
    questionnaire_intro.run()
    
    # Execute questionnaires
    execute_questionnaires(data_manager, selected_character)
    
    # PART 2: Interview
    interview_intro_text = (f"En esta sección responderás {len(Questionnaires.INTERVIEW_QUESTIONS)} "
                           f"preguntas sobre tu bienestar emocional.\n{selected_character} te "
                           f"acompañará durante el desarrollo de la entrevista.")
    
    interview_intro = InfoScreen(
        SCREEN,
        "Parte 2: Entrevista Personal",
        "Respuestas en audio y video",
        interview_intro_text,
        "CONTINUAR",
        show_video=True,
        video_type='intro_entrevista',  # Uses intro_entrevista.mp4 (NEW)
        selected_character=selected_character
    )
    interview_intro.run()
    
    # Execute interview questions
    for i, question in enumerate(Questionnaires.INTERVIEW_QUESTIONS, 1):
        print(f"Iniciando pregunta {i} con personaje: {selected_character}")
        interview_screen = InterviewScreen(
            SCREEN, 
            i, 
            question, 
            data_manager, 
            selected_character
        )
        interview_screen.run()


def execute_questionnaires(data_manager, selected_character):
    """
    Execute PHQ-9 and GAD-7 questionnaires (common to both orders).
    
    Args:
        data_manager (DataManager): Data manager instance for storing responses
        selected_character (str): Name of selected virtual interviewer
    """
    # PHQ-9
    phq9_intro = InfoScreen(
        SCREEN,
        "PHQ-9",
        "",
        "\nDurante las últimas 2 semanas, ¿qué tan seguido ha tenido molestias debido a los siguientes problemas?",
        "COMENZAR",
        selected_character=selected_character
    )
    phq9_intro.run()
    
    phq9_screen = QuestionnaireScreen(
        SCREEN,
        Questionnaires.PHQ9_ITEMS,
        Questionnaires.LIKERT_OPTIONS,
        "PHQ-9",
        data_manager,
        "PHQ9"
    )
    phq9_screen.run()
    
    # Transition between questionnaires
    transition = InfoScreen(
        SCREEN,
        "Primer formulario completado",
        "Continuando con la sesión",
        "¡Perfecto! Has completado el PHQ-9. Ahora continuaremos con el GAD-7.",
        "CONTINUAR",
        selected_character=selected_character
    )
    transition.run()
    
    # GAD-7
    gad7_intro = InfoScreen(
        SCREEN,
        "GAD-7",
        "",
        "\nDurante las últimas 2 semanas, ¿qué tan seguido ha tenido molestias debido a los siguientes problemas?",
        "COMENZAR",
        selected_character=selected_character
    )
    gad7_intro.run()
    
    gad7_screen = QuestionnaireScreen(
        SCREEN,
        Questionnaires.GAD7_ITEMS,
        Questionnaires.LIKERT_OPTIONS,
        "GAD-7",
        data_manager,
        "GAD7"
    )
    gad7_screen.run()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error critico: {e}")
        import traceback
        traceback.print_exc()
        pygame.quit()
        sys.exit(1)