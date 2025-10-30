"""
Extractor de embeddings usando Wav2Vec2 de Hugging Face.
Extrae representaciones profundas de audio usando modelos transformer.
"""
import torch
import librosa
import numpy as np
import pandas as pd
import os
from transformers import Wav2Vec2Processor, Wav2Vec2Model
import warnings
warnings.filterwarnings('ignore')


class Wav2VecExtractor:
    """
    Extractor de embeddings usando Wav2Vec2.
    
    Utiliza el modelo facebook/wav2vec2-large-xlsr-53-spanish
    para extraer representaciones profundas del audio.
    """
    
    def __init__(self, model_name="facebook/wav2vec2-large-xlsr-53-spanish"):
        """
        Inicializa el extractor de Wav2Vec2.
        
        Args:
            model_name: Nombre del modelo de Hugging Face a usar
        """
        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        print(f"  [Wav2Vec2] Cargando modelo: {model_name}")
        print(f"  [Wav2Vec2] Dispositivo: {self.device}")
        
        try:
            # Cargar procesador y modelo
            self.processor = Wav2Vec2Processor.from_pretrained(model_name)
            self.model = Wav2Vec2Model.from_pretrained(model_name)
            self.model.to(self.device)
            self.model.eval()
            
            print(f"✓ Wav2Vec2 Extractor inicializado")
            
        except Exception as e:
            raise RuntimeError(f"Error al cargar modelo Wav2Vec2: {e}")
    
    def extract_embeddings_frames(self, audio_path, output_path):
        """
        Extrae embeddings frame-by-frame usando Wav2Vec2.
        
        Args:
            audio_path: Ruta al archivo de audio
            output_path: Ruta donde guardar el CSV con embeddings
            
        Returns:
            dict con 'success', 'csv_path', 'n_frames', 'embedding_dim', 'error'
        """
        if not os.path.exists(audio_path):
            return {
                'success': False,
                'csv_path': None,
                'n_frames': 0,
                'embedding_dim': 0,
                'error': f"Audio no encontrado: {audio_path}"
            }
        
        print(f"  [Wav2Vec2] Procesando (frames): {os.path.basename(audio_path)}")
        
        try:
            # Cargar audio (Wav2Vec2 usa 16kHz)
            audio, sr = librosa.load(audio_path, sr=16000)
            
            # Procesar audio
            inputs = self.processor(
                audio, 
                sampling_rate=16000, 
                return_tensors="pt",
                padding=True
            )
            
            # Mover a dispositivo
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Extraer embeddings sin calcular gradientes
            with torch.no_grad():
                outputs = self.model(**inputs)
                # Usar la última capa oculta
                embeddings = outputs.last_hidden_state.squeeze(0).cpu().numpy()
            
            # embeddings shape: (n_frames, embedding_dim)
            n_frames, embedding_dim = embeddings.shape
            
            # Crear timestamps para cada frame
            # Wav2Vec2 reduce el audio ~50x (16000Hz -> ~320Hz)
            duration = len(audio) / 16000
            timestamps = np.linspace(0, duration, n_frames)
            
            # Crear DataFrame
            df = pd.DataFrame(embeddings, columns=[f'w2v_emb_{i+1}' for i in range(embedding_dim)])
            df.insert(0, 'frame', np.arange(n_frames))
            df.insert(1, 'timestamp', timestamps)
            
            # Crear carpeta de salida
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Guardar CSV
            df.to_csv(output_path, index=False)
            
            print(f"  [Wav2Vec2] ✓ Frames: {n_frames} frames × {embedding_dim} dims")
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_frames': n_frames,
                'embedding_dim': embedding_dim,
                'error': None
            }
            
        except Exception as e:
            return {
                'success': False,
                'csv_path': None,
                'n_frames': 0,
                'embedding_dim': 0,
                'error': f"Error al procesar audio: {str(e)}"
            }
    
    def extract_embeddings_aggregated(self, audio_path, output_path):
        """
        Extrae embeddings agregados (estadísticos sobre los frames).
        
        Calcula estadísticos sobre los embeddings frame-by-frame
        para obtener un vector único representativo del audio completo.
        
        Args:
            audio_path: Ruta al archivo de audio
            output_path: Ruta donde guardar el CSV
            
        Returns:
            dict con 'success', 'csv_path', 'n_features', 'error'
        """
        if not os.path.exists(audio_path):
            return {
                'success': False,
                'csv_path': None,
                'n_features': 0,
                'error': f"Audio no encontrado: {audio_path}"
            }
        
        print(f"  [Wav2Vec2] Procesando (agregado): {os.path.basename(audio_path)}")
        
        try:
            # Cargar audio
            audio, sr = librosa.load(audio_path, sr=16000)
            
            # Procesar audio
            inputs = self.processor(
                audio, 
                sampling_rate=16000, 
                return_tensors="pt",
                padding=True
            )
            
            # Mover a dispositivo
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Extraer embeddings
            with torch.no_grad():
                outputs = self.model(**inputs)
                embeddings = outputs.last_hidden_state.squeeze(0).cpu().numpy()
            
            # Calcular estadísticos
            aggregated = self._compute_statistics(embeddings)
            
            # Convertir a DataFrame
            df_aggregated = pd.DataFrame([aggregated])
            
            # Crear carpeta de salida
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Guardar CSV
            df_aggregated.to_csv(output_path, index=False)
            
            n_features = len(aggregated)
            print(f"  [Wav2Vec2] ✓ Agregado: 1 fila × {n_features} features")
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_features': n_features,
                'error': None
            }
            
        except Exception as e:
            return {
                'success': False,
                'csv_path': None,
                'n_features': 0,
                'error': f"Error al procesar audio: {str(e)}"
            }
    
    def _compute_statistics(self, embeddings):
        """
        Calcula estadísticos agregados sobre los embeddings.
        
        Args:
            embeddings: array (n_frames, embedding_dim)
            
        Returns:
            dict con estadísticos para cada dimensión
        """
        aggregated = {}
        
        embedding_dim = embeddings.shape[1]
        
        for i in range(embedding_dim):
            dim_values = embeddings[:, i]
            
            # Estadísticos básicos
            aggregated[f'w2v_{i}_mean'] = np.mean(dim_values)
            aggregated[f'w2v_{i}_std'] = np.std(dim_values)
            aggregated[f'w2v_{i}_min'] = np.min(dim_values)
            aggregated[f'w2v_{i}_max'] = np.max(dim_values)
            aggregated[f'w2v_{i}_range'] = np.max(dim_values) - np.min(dim_values)
            
            # Percentiles
            aggregated[f'w2v_{i}_median'] = np.median(dim_values)
            aggregated[f'w2v_{i}_q25'] = np.percentile(dim_values, 25)
            aggregated[f'w2v_{i}_q75'] = np.percentile(dim_values, 75)
        
        return aggregated


# Prueba rápida del extractor
if __name__ == "__main__":
    # Test básico
    print("Inicializando extractor Wav2Vec2...")
    
    try:
        extractor = Wav2VecExtractor()
        
        # Cambia esta ruta a un audio tuyo
        test_audio = r"C:\ruta\a\tu\audio\test.wav"
        test_output_frames = r"C:\temp\wav2vec_test\test_embeddings_frames.csv"
        test_output_agg = r"C:\temp\wav2vec_test\test_embeddings_aggregated.csv"
        
        if os.path.exists(test_audio):
            # Extraer frames
            result_frames = extractor.extract_embeddings_frames(test_audio, test_output_frames)
            
            if result_frames['success']:
                print(f"\n✓ Embeddings (frames):")
                print(f"  Archivo: {result_frames['csv_path']}")
                print(f"  Frames: {result_frames['n_frames']}")
                print(f"  Dimensión: {result_frames['embedding_dim']}")
            else:
                print(f"\n✗ Error frames: {result_frames['error']}")
            
            # Extraer agregado
            result_agg = extractor.extract_embeddings_aggregated(test_audio, test_output_agg)
            
            if result_agg['success']:
                print(f"\n✓ Embeddings (agregado):")
                print(f"  Archivo: {result_agg['csv_path']}")
                print(f"  Features: {result_agg['n_features']}")
            else:
                print(f"\n✗ Error agregado: {result_agg['error']}")
        else:
            print(f"Audio de prueba no encontrado: {test_audio}")
            print("Cambia la ruta en el código para probar")
    
    except Exception as e:
        print(f"Error al inicializar Wav2Vec2: {e}")
        print("\nAsegúrate de tener instalado:")
        print("  pip install transformers torch librosa")