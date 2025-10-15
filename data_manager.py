"""
Gestión de datos del experimento
"""
import os
import pandas as pd
from datetime import datetime

class DataManager:
    """Maneja guardado de respuestas y generación de Excel"""
    def __init__(self, participant_id, timestamp, demo_info, character):
        self.participant_id = participant_id
        self.timestamp = timestamp
        self.demo_info = demo_info
        self.character = character
        self.folder = f"data/{participant_id}_{timestamp}"
        
        # Crear estructura de carpetas
        os.makedirs(self.folder, exist_ok=True)
        os.makedirs(f"{self.folder}/audio", exist_ok=True)
        os.makedirs(f"{self.folder}/video", exist_ok=True)
        
        # Inicializar listas de datos
        self.demographic_data = self._initialize_demographic_data()
        self.phq9_data = []
        self.gad7_data = []
        self.interview_data = []
        self.scores_data = []
    
    def _initialize_demographic_data(self):
        """Crea diccionario con datos demográficos"""
        return {
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'Edad': self.demo_info.get('Edad', ''),
            'Sexo': self.demo_info.get('Sexo', ''),
            'Programa': self.demo_info.get('Programa', ''),
            'Semestre': self.demo_info.get('Semestre', ''),
            'Fecha_Registro': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'Personaje_Seleccionado': self.character
        }
    
    def add_phq9_response(self, question_num, item_text, response_raw, response_value):
        """Agrega respuesta de PHQ-9"""
        self.phq9_data.append({
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'Numero_Pregunta': question_num,
            'Pregunta_Texto': item_text,
            'Respuesta_Cruda': response_raw,
            'Valor_Respuesta': response_value
        })
    
    def add_gad7_response(self, question_num, item_text, response_raw, response_value):
        """Agrega respuesta de GAD-7"""
        self.gad7_data.append({
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'Numero_Pregunta': question_num,
            'Pregunta_Texto': item_text,
            'Respuesta_Cruda': response_raw,
            'Valor_Respuesta': response_value
        })
    
    def add_interview_response(self, question_num, item_text, duration, audio_file, video_file):
        """Agrega respuesta de entrevista"""
        self.interview_data.append({
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'Numero_Pregunta': question_num,
            'Pregunta_Texto': item_text,
            'Duracion_Respuesta_Segundos': round(duration, 2),
            'Archivo_Audio': audio_file,
            'Archivo_Video': video_file,
            'Personaje_Utilizado': self.character
        })
    
    def add_scores(self, phq9_total, gad7_total):
        """Agrega puntajes totales"""
        self.scores_data.append({
            'ID_Participante': self.participant_id,
            'Timestamp': self.timestamp,
            'PHQ9_Total': phq9_total,
            'GAD7_Total': gad7_total,
            'Personaje_Seleccionado': self.character
        })
    
    def save_to_excel(self):
        """Guarda todos los datos en archivo Excel"""
        try:
            excel_file = f"{self.folder}/datos_experimento_{self.participant_id}_{self.timestamp}.xlsx"
            
            with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
                if self.demographic_data:
                    pd.DataFrame([self.demographic_data]).to_excel(writer, sheet_name='Datos_Demograficos', index=False)
                if self.phq9_data:
                    pd.DataFrame(self.phq9_data).to_excel(writer, sheet_name='PHQ9_Respuestas', index=False)
                if self.gad7_data:
                    pd.DataFrame(self.gad7_data).to_excel(writer, sheet_name='GAD7_Respuestas', index=False)
                if self.interview_data:
                    pd.DataFrame(self.interview_data).to_excel(writer, sheet_name='Entrevista', index=False)
                if self.scores_data:
                    pd.DataFrame(self.scores_data).to_excel(writer, sheet_name='Puntajes_Totales', index=False)
            
            print(f"✓ Datos guardados exitosamente en: {excel_file}")
            return True
        except Exception as e:
            print(f"✗ Error al guardar datos: {e}")
            return False


def get_next_participant_id():
    """Genera el siguiente ID de participante"""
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
        except:
            continue
    
    next_num = max(numbers) + 1 if numbers else 1
    return f'UTB_{next_num:03d}'