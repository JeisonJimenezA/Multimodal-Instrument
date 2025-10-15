"""
Sistema de Evaluacion de Bienestar Emocional
Punto de entrada principal
"""
import pygame
import sys
from datetime import datetime

# Importar configuracion y componentes
from config import *
from screens import *
from data_manager import DataManager, get_next_participant_id

def main():
    """Funcion principal que orquesta el flujo del experimento"""
    
    # Configurar pantalla
    pygame.display.set_caption("Estudio de Bienestar Emocional")
    
    # FASE 1: DATOS DEMOGRAFICOS
    demo_screen = DemographicScreen(SCREEN)
    demo_info = demo_screen.run()
    
    # FASE 2: SELECCION DE PERSONAJE
    char_screen = CharacterScreen(SCREEN)
    selected_character = char_screen.run()
    
    # Verificar que se selecciono un personaje
    if selected_character is None:
        print("ERROR: No se selecciono ningun personaje")
        pygame.quit()
        sys.exit(1)
    
    print(f"Personaje seleccionado: {selected_character}")
    
    # FASE 3: INICIALIZAR DATA MANAGER
    participant_id = get_next_participant_id()
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    data_manager = DataManager(participant_id, timestamp, demo_info, selected_character)
    
    # FASE 4: BIENVENIDA
    welcome_text = (f"ID del Participante: {participant_id}\n\n"
                   f"Personaje: {selected_character}\n\n\n"
                   f"En este estudio exploraremos aspectos de tu bienestar emocional "
                   f"a través de una entrevista y cuestionarios estandarizados.")
    
    welcome_screen = InfoScreen(
        SCREEN, 
        "Bienvenido al Estudio",
        "Investigacion sobre Bienestar Emocional",
        welcome_text,
        "COMENZAR",
        selected_character=selected_character
    )
    welcome_screen.run()
    
    # FASE 5: PARTE 1 - ENTREVISTA
    interview_intro_text = (f"En esta seccion responderas {len(Questionnaires.INTERVIEW_QUESTIONS)} "
                           f"preguntas sobre tu bienestar emocional. {selected_character} te "
                           f"acompanara durante las respuestas con videos pregrabados.")
    
    interview_intro = InfoScreen(
        SCREEN,
        "Parte 1: Entrevista Personal",
        "Respuestas en audio y video",
        interview_intro_text,
        "CONTINUAR",
        show_video=True,
        video_type='intro',
        selected_character=selected_character
    )
    interview_intro.run()
    
    # Ejecutar cada pregunta de la entrevista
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
    
    # FASE 6: PARTE 2 - CUESTIONARIOS
    questionnaire_intro = InfoScreen(
        SCREEN,
        "Parte 2: Cuestionarios",
        "Escalas de evaluación",
        "Ahora completaras dos cuestionarios estandarizados para evaluar tu estado emocional.",
        "COMENZAR",
        selected_character=selected_character
    )
    questionnaire_intro.run()
    
    # PHQ-9
    phq9_intro = InfoScreen(
        SCREEN,
        "PHQ-9",
        "Cuestionario de evaluación",
        "Durante las ultimas 2 semanas, que tan seguido ha tenido molestias debido a los siguientes problemas?",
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
    phq9_responses = phq9_screen.run()
    phq9_score = sum(phq9_responses)
    
    # Transicion entre cuestionarios
    transition = InfoScreen(
        SCREEN,
        "Primer cuestionario completado",
        "Continuando con la evaluación",
        "Perfecto! Has completado el PHQ-9. Ahora continuaremos con el GAD-7.",
        "CONTINUAR",
        selected_character=selected_character
    )
    transition.run()
    
    # GAD-7
    gad7_intro = InfoScreen(
        SCREEN,
        "GAD-7",
        "Cuestionario de evaluación",
        "Durante las ultimas 2 semanas, que tan seguido ha tenido molestias debido a los siguientes problemas?",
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
    gad7_responses = gad7_screen.run()
    gad7_score = sum(gad7_responses)
    
    # FASE 7: GUARDAR DATOS Y FINALIZAR
    data_manager.add_scores(phq9_score, gad7_score)
    save_success = data_manager.save_to_excel()
    
    final_message = (f"{'Datos guardados exitosamente' if save_success else 'Error al guardar datos'}\n\n"
                    f"ID: {participant_id}\n"
                    f"Personaje: {selected_character}\n"
                    f"PHQ-9 Total: {phq9_score}\n"
                    f"GAD-7 Total: {gad7_score}\n\n"
                    f"Gracias por tu participación en este estudio.")
    
    completion_screen = InfoScreen(
        SCREEN,
        "Estudio Completado!",
        "Gracias por tu participación",
        final_message,
        "FINALIZAR",
        progress=1.0,
        selected_character=selected_character
    )
    completion_screen.run()
    
    # Salir limpiamente
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error critico: {e}")
        import traceback
        traceback.print_exc()
        pygame.quit()
        sys.exit(1)