"""
Module for managing experimental data collection, storage, and export.
 
This module provides functionality for:
- Managing participant data and responses
- Storing questionnaire responses (PHQ-9 and GAD-7)
- Recording interview data with audio/video files
- Generating Excel reports with all collected data
- Creating unique participant IDs
"""

import os
import pandas as pd
from datetime import datetime
 
 
class DataManager:
    """
    Manage the collection and storage of experimental data and generate Excel reports.
    
    This class handles storing participant demographic information, questionnaire
    responses, interview recordings, and generating consolidated Excel reports with
    all collected data.
    
    Attributes:
        participant_id (str): Unique identifier for the participant
        timestamp (str): Timestamp when the session started
        demo_info (dict): Demographic information about the participant
        character (str): Selected virtual interviewer character
        experimental_order (str): Experimental order ('A' or 'B')
        folder (str): Path to data storage folder for this participant
        demographic_data (dict): Processed demographic information
        phq9_data (list): List of PHQ-9 questionnaire responses
        gad7_data (list): List of GAD-7 questionnaire responses
        interview_data (list): List of interview responses with media files
        scores_data (list): List of questionnaire total scores
    """
    def __init__(self, participant_id, timestamp, demo_info, character, experimental_order='A'):
        self.participant_id = participant_id
        self.timestamp = timestamp
        self.demo_info = demo_info
        self.character = character
        self.experimental_order = experimental_order
        self.folder = f"data/{participant_id}_{timestamp}"
        
        # Create folder structure for data storage
        os.makedirs(self.folder, exist_ok=True)
        os.makedirs(f"{self.folder}/audio", exist_ok=True)
        os.makedirs(f"{self.folder}/video", exist_ok=True)
        
        # Initialize data collection lists
        self.demographic_data = self._initialize_demographic_data()
        self.phq9_data = []
        self.gad7_data = []
        self.interview_data = []
        self.scores_data = []
    
    def _initialize_demographic_data(self):
        """
        Create a dictionary with participant demographic information.
        
        Returns:
            dict: Dictionary containing demographic data with keys:
                - ID_Participante: Participant's unique identifier
                - Timestamp: Session timestamp
                - Edad: Age
                - Sexo: Gender
                - Programa: Academic program
                - Semestre: Current semester
                - Antecedentes: Self-reported history of depression and/or anxiety
                    diagnosis or treatment. Possible values: 'Ninguno', 'Depresión',
                    'Ansiedad', 'Depresión y ansiedad', 'Prefiero no responder'.
                - Fecha_Registro: Registration date and time
                - Personaje_Seleccionado: Selected virtual interviewer
                - Orden_Experimental: Experimental order ('A' or 'B')
        """
        return {
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'Edad': self.demo_info.get('Edad', ''),
            'Sexo': self.demo_info.get('Sexo', ''),
            'Programa': self.demo_info.get('Programa', ''),
            'Semestre': self.demo_info.get('Semestre', ''),
            'Antecedentes': self.demo_info.get('Antecedentes', ''),
            'Fecha_Registro': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'Personaje_Seleccionado': self.character,
            'Orden_Experimental': self.experimental_order
        }
    
    def add_phq9_response(self, question_num, item_text, response_raw, response_value):
        """
        Add a response to the PHQ-9 depression screening questionnaire.
        
        Args:
            question_num (int): Question number in the PHQ-9
            item_text (str): Full text of the question
            response_raw (str): Raw text of participant's response
            response_value (int): Numeric value of the response (0-3)
        """
        self.phq9_data.append({
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'Numero_Pregunta': question_num,
            'Pregunta_Texto': item_text,
            'Respuesta_Cruda': response_raw,
            'Valor_Respuesta': response_value
        })
    
    def add_gad7_response(self, question_num, item_text, response_raw, response_value):
        """
        Add a response to the GAD-7 anxiety screening questionnaire.
        
        Args:
            question_num (int): Question number in the GAD-7
            item_text (str): Full text of the question
            response_raw (str): Raw text of participant's response
            response_value (int): Numeric value of the response (0-3)
        """
        self.gad7_data.append({
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'Numero_Pregunta': question_num,
            'Pregunta_Texto': item_text,
            'Respuesta_Cruda': response_raw,
            'Valor_Respuesta': response_value
        })
    
    def add_interview_response(self, question_num, item_text, duration,
                               audio_file, video_file, followup_applied=False):
        """
        Add a recorded interview response with associated media files.
 
        The followup_applied flag is used to track whether the short-response
        standardization protocol was triggered for this question. This information
        enables post-hoc analysis of whether followup prompts influenced the
        acoustic, visual, or linguistic features extracted from the recordings.
 
        Args:
            question_num (int): Question number in the interview (1 to 4)
            item_text (str): Full text of the question presented to the participant
            duration (float): Total response duration in seconds, including any
                extended response if the followup protocol was applied
            audio_file (str): Relative path to the final audio recording file.
                If the followup was applied, this file contains the merged audio.
                If the question was skipped, this value is the string 'OMITIDA'.
            video_file (str): Relative path to the final video recording file.
                If the followup was applied, this file contains the merged video.
                If the question was skipped, this value is the string 'OMITIDA'.
            followup_applied (bool, optional): Whether the short-response
                standardization prompt was triggered and a second recording was
                collected and merged for this question. Defaults to False.
        """
        self.interview_data.append({
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'Numero_Pregunta': question_num,
            'Pregunta_Texto': item_text,
            'Duracion_Respuesta_Segundos': round(duration, 2),
            'Archivo_Audio': audio_file,
            'Archivo_Video': video_file,
            'Personaje_Utilizado': self.character,
            'Followup_Aplicado': followup_applied
        })
    
    def add_scores(self, phq9_total, gad7_total):
        """
        Add total scores for both screening questionnaires.
        
        Args:
            phq9_total (int): Total score for PHQ-9 depression screening (0-27)
            gad7_total (int): Total score for GAD-7 anxiety screening (0-21)
        """
        self.scores_data.append({
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'PHQ9_Total': phq9_total,
            'GAD7_Total': gad7_total,
            'Personaje_Seleccionado': self.character
        })
    
    def save_to_excel(self):
        """
        Save all collected data to an Excel file with multiple sheets.
        
        The Excel file includes separate sheets for:
        - Demographic data
        - PHQ-9 responses
        - GAD-7 responses
        - Interview responses with media file paths and followup flag
        - Total scores for both questionnaires
        
        Returns:
            bool: True if save was successful, False if an error occurred.
        """
        try:
            excel_file = (
                f"{self.folder}/datos_experimento_"
                f"{self.participant_id}_{self.timestamp}.xlsx"
            )
            
            with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
                if self.demographic_data:
                    pd.DataFrame([self.demographic_data]).to_excel(
                        writer, sheet_name='Datos_Demograficos', index=False
                    )
                if self.phq9_data:
                    pd.DataFrame(self.phq9_data).to_excel(
                        writer, sheet_name='PHQ9_Respuestas', index=False
                    )
                if self.gad7_data:
                    pd.DataFrame(self.gad7_data).to_excel(
                        writer, sheet_name='GAD7_Respuestas', index=False
                    )
                if self.interview_data:
                    pd.DataFrame(self.interview_data).to_excel(
                        writer, sheet_name='Entrevista', index=False
                    )
                if self.scores_data:
                    pd.DataFrame(self.scores_data).to_excel(
                        writer, sheet_name='Puntajes_Totales', index=False
                    )
            
            print(f"Datos guardados exitosamente en: {excel_file}")
            return True
        except Exception as e:
            print(f"Error al guardar datos: {e}")
            return False
 
 
def get_next_participant_id():
    """
    Generate the next sequential participant ID.
    
    Creates a new participant ID in the format 'UTB_XXX' where XXX is a
    three-digit sequential number. The number is determined by scanning
    existing data folders and incrementing the highest found number.
    
    Returns:
        str: Next available participant ID in format 'UTB_XXX'
    """
    if not os.path.exists('data'):
        os.makedirs('data')
        return 'UTB_001'
    
    existing = [f for f in os.listdir('data') if f.startswith('UTB_')]
    if not existing:
        return 'UTB_001'
    
    numbers = []
    for f in existing:
        try:
            num = int(f.split('_')[1])
            numbers.append(num)
        except Exception:
            continue
    
    next_num = max(numbers) + 1 if numbers else 1
    return f'UTB_{next_num:03d}'