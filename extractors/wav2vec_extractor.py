"""
Wav2Vec2 Deep Audio Embeddings Extractor.

This module extracts deep audio representations using Wav2Vec2 transformer models
from Hugging Face. Supports both full-file and per-utterance processing modes for
flexible integration with multimodal analysis pipelines.
"""
import torch
import librosa
import numpy as np
import pandas as pd
import os
import json
from transformers import Wav2Vec2Processor, Wav2Vec2Model
import warnings
warnings.filterwarnings('ignore')


class Wav2VecExtractor:
    """
    Wav2Vec2-based deep audio feature extractor.
    
    This class provides methods to extract deep audio embeddings using pre-trained
    Wav2Vec2 models. It supports:
    - Full audio file processing (frame-by-frame and aggregated)
    - Per-utterance processing for synchronized multimodal analysis
    
    The extractor uses the facebook/wav2vec2-large-xlsr-53-spanish model by default,
    which is optimized for Spanish language audio.
    
    Attributes:
        model_name (str): Hugging Face model identifier
        device (torch.device): Computing device (cuda/cpu)
        processor (Wav2Vec2Processor): Audio preprocessor
        model (Wav2Vec2Model): Wav2Vec2 model instance
    """
    
    def __init__(self, model_name="facebook/wav2vec2-large-xlsr-53-spanish"):
        """
        Initialize the Wav2Vec2 extractor.
        
        Args:
            model_name (str): Hugging Face model name
        """
        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        print(f"  [Wav2Vec2] Loading model: {model_name}")
        print(f"  [Wav2Vec2] Device: {self.device}")
        
        try:
            self.processor = Wav2Vec2Processor.from_pretrained(model_name)
            self.model = Wav2Vec2Model.from_pretrained(model_name)
            self.model.to(self.device)
            self.model.eval()
            
            print(f"  [Wav2Vec2] Model initialized successfully")
            
        except Exception as e:
            raise RuntimeError(f"Error loading Wav2Vec2 model: {e}")
    
    def extract_embeddings_frames(self, audio_path, output_path):
        """
        Extract frame-by-frame embeddings from complete audio file.
        
        Args:
            audio_path (str): Path to audio file
            output_path (str): Output CSV path for embeddings
            
        Returns:
            dict: Result dictionary with success status, paths, dimensions
        """
        if not os.path.exists(audio_path):
            return {
                'success': False,
                'csv_path': None,
                'n_frames': 0,
                'embedding_dim': 0,
                'error': f"Audio not found: {audio_path}"
            }
        
        print(f"  [Wav2Vec2] Processing frames: {os.path.basename(audio_path)}")
        
        try:
            audio, sr = librosa.load(audio_path, sr=16000)
            
            inputs = self.processor(
                audio, 
                sampling_rate=16000, 
                return_tensors="pt",
                padding=True
            )
            
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                embeddings = outputs.last_hidden_state.squeeze(0).cpu().numpy()
            
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            
            n_frames, embedding_dim = embeddings.shape
            
            duration = len(audio) / 16000
            timestamps = np.linspace(0, duration, n_frames)
            
            df = pd.DataFrame(embeddings, columns=[f'w2v_emb_{i+1}' for i in range(embedding_dim)])
            df.insert(0, 'frame', np.arange(n_frames))
            df.insert(1, 'timestamp', timestamps)
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            df.to_csv(output_path, index=False)
            
            print(f"  [Wav2Vec2] Frames: {n_frames} frames x {embedding_dim} dims")
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_frames': n_frames,
                'embedding_dim': embedding_dim,
                'error': None
            }
            
        except Exception as e:
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            return {
                'success': False,
                'csv_path': None,
                'n_frames': 0,
                'embedding_dim': 0,
                'error': f"Error processing audio: {str(e)}"
            }
    
    def extract_embeddings_aggregated(self, audio_path, output_path):
        """
        Extract aggregated statistical embeddings from complete audio file.
        
        Computes statistics (mean, std, min, max, percentiles) over frame-by-frame
        embeddings to obtain a fixed-size representation of the entire audio.
        
        Args:
            audio_path (str): Path to audio file
            output_path (str): Output CSV path for aggregated features
            
        Returns:
            dict: Result dictionary with success status, paths, feature count
        """
        if not os.path.exists(audio_path):
            return {
                'success': False,
                'csv_path': None,
                'n_features': 0,
                'error': f"Audio not found: {audio_path}"
            }
        
        print(f"  [Wav2Vec2] Processing aggregated: {os.path.basename(audio_path)}")
        
        try:
            audio, sr = librosa.load(audio_path, sr=16000)
            
            inputs = self.processor(
                audio, 
                sampling_rate=16000, 
                return_tensors="pt",
                padding=True
            )
            
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                embeddings = outputs.last_hidden_state.squeeze(0).cpu().numpy()
            
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            
            aggregated = self._compute_statistics(embeddings)
            
            df_aggregated = pd.DataFrame([aggregated])
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            df_aggregated.to_csv(output_path, index=False)
            
            n_features = len(aggregated)
            print(f"  [Wav2Vec2] Aggregated: 1 row x {n_features} features")
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_features': n_features,
                'error': None
            }
            
        except Exception as e:
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            return {
                'success': False,
                'csv_path': None,
                'n_features': 0,
                'error': f"Error processing audio: {str(e)}"
            }
    
    def extract_embeddings_per_utterance(self, audio_path, utterances, output_path):
        """
        Extract Wav2Vec2 embeddings for each utterance segment.
        
        This method processes individual utterances identified by VAD or transcription,
        extracting deep audio embeddings for each segment. This enables synchronized
        multimodal analysis at the utterance level, similar to BETO text embeddings.
        
        The method loads the audio once and processes each utterance independently,
        computing both frame-level embeddings and aggregated statistics per utterance.
        
        Args:
            audio_path (str): Path to complete audio file
            utterances (list): List of (start_time, end_time) tuples in seconds
            output_path (str): Output CSV path for utterance-level embeddings
            
        Returns:
            dict: Result dictionary containing:
                - success (bool): Whether extraction succeeded
                - csv_path (str): Path to output CSV
                - n_utterances (int): Number of processed utterances
                - embedding_dim (int): Embedding dimensionality
                - error (str): Error message if failed
        """
        if not os.path.exists(audio_path):
            return {
                'success': False,
                'csv_path': None,
                'n_utterances': 0,
                'embedding_dim': 0,
                'error': f"Audio not found: {audio_path}"
            }
        
        if not utterances:
            return {
                'success': False,
                'csv_path': None,
                'n_utterances': 0,
                'embedding_dim': 0,
                'error': "No utterances provided"
            }
        
        print(f"  [Wav2Vec2] Processing {len(utterances)} utterances from {os.path.basename(audio_path)}")
        
        try:
            audio, sr = librosa.load(audio_path, sr=16000)
            
            utterance_embeddings = []
            
            for utt_idx, (start_time, end_time) in enumerate(utterances):
                start_sample = int(start_time * sr)
                end_sample = int(end_time * sr)
                
                audio_segment = audio[start_sample:end_sample]
                
                if len(audio_segment) < 400:
                    print(f"  [Wav2Vec2] Warning: Utterance {utt_idx + 1} too short, skipping")
                    continue
                
                inputs = self.processor(
                    audio_segment,
                    sampling_rate=16000,
                    return_tensors="pt",
                    padding=True
                )
                
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                with torch.no_grad():
                    outputs = self.model(**inputs)
                    embeddings = outputs.last_hidden_state.squeeze(0).cpu().numpy()
                
                aggregated = self._compute_statistics(embeddings)
                aggregated['utterance_id'] = utt_idx + 1
                aggregated['start_time'] = start_time
                aggregated['end_time'] = end_time
                aggregated['duration'] = end_time - start_time
                
                utterance_embeddings.append(aggregated)
            
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            
            if not utterance_embeddings:
                return {
                    'success': False,
                    'csv_path': None,
                    'n_utterances': 0,
                    'embedding_dim': 0,
                    'error': "No valid utterances processed"
                }
            
            df = pd.DataFrame(utterance_embeddings)
            
            metadata_cols = ['utterance_id', 'start_time', 'end_time', 'duration']
            feature_cols = [col for col in df.columns if col not in metadata_cols]
            ordered_cols = metadata_cols + feature_cols
            df = df[ordered_cols]
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            df.to_csv(output_path, index=False)
            
            n_utterances = len(df)
            embedding_dim = len(feature_cols)
            
            print(f"  [Wav2Vec2] Utterances: {n_utterances} utterances x {embedding_dim} features")
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_utterances': n_utterances,
                'embedding_dim': embedding_dim,
                'error': None
            }
            
        except Exception as e:
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            return {
                'success': False,
                'csv_path': None,
                'n_utterances': 0,
                'embedding_dim': 0,
                'error': f"Error processing utterances: {str(e)}"
            }
    
    def _compute_statistics(self, embeddings):
        """
        Compute aggregated statistics over frame-level embeddings.
        
        Args:
            embeddings (np.ndarray): Array of shape (n_frames, embedding_dim)
            
        Returns:
            dict: Statistical features for each embedding dimension
        """
        aggregated = {}
        
        embedding_dim = embeddings.shape[1]
        
        for i in range(embedding_dim):
            dim_values = embeddings[:, i]
            
            aggregated[f'w2v_{i}_mean'] = np.mean(dim_values)
            aggregated[f'w2v_{i}_std'] = np.std(dim_values)
            aggregated[f'w2v_{i}_min'] = np.min(dim_values)
            aggregated[f'w2v_{i}_max'] = np.max(dim_values)
            aggregated[f'w2v_{i}_median'] = np.median(dim_values)
            aggregated[f'w2v_{i}_q25'] = np.percentile(dim_values, 25)
            aggregated[f'w2v_{i}_q75'] = np.percentile(dim_values, 75)
        
        return aggregated


if __name__ == "__main__":
    print("Initializing Wav2Vec2 extractor...")
    
    try:
        extractor = Wav2VecExtractor()
        
        test_audio = r"C:\path\to\your\audio\test.wav"
        test_output_frames = r"C:\temp\wav2vec_test\test_embeddings_frames.csv"
        test_output_agg = r"C:\temp\wav2vec_test\test_embeddings_aggregated.csv"
        test_output_utterances = r"C:\temp\wav2vec_test\test_embeddings_utterances.csv"
        
        if os.path.exists(test_audio):
            result_frames = extractor.extract_embeddings_frames(test_audio, test_output_frames)
            
            if result_frames['success']:
                print(f"\nFrame embeddings:")
                print(f"  File: {result_frames['csv_path']}")
                print(f"  Frames: {result_frames['n_frames']}")
                print(f"  Dimension: {result_frames['embedding_dim']}")
            else:
                print(f"\nFrame extraction error: {result_frames['error']}")
            
            result_agg = extractor.extract_embeddings_aggregated(test_audio, test_output_agg)
            
            if result_agg['success']:
                print(f"\nAggregated embeddings:")
                print(f"  File: {result_agg['csv_path']}")
                print(f"  Features: {result_agg['n_features']}")
            else:
                print(f"\nAggregated extraction error: {result_agg['error']}")
            
            test_utterances = [(2.0, 5.0), (6.0, 10.0), (11.0, 15.0)]
            result_utt = extractor.extract_embeddings_per_utterance(
                test_audio, test_utterances, test_output_utterances
            )
            
            if result_utt['success']:
                print(f"\nUtterance embeddings:")
                print(f"  File: {result_utt['csv_path']}")
                print(f"  Utterances: {result_utt['n_utterances']}")
                print(f"  Features per utterance: {result_utt['embedding_dim']}")
            else:
                print(f"\nUtterance extraction error: {result_utt['error']}")
        else:
            print(f"Test audio not found: {test_audio}")
            print("Update the path in the code to test")
    
    except Exception as e:
        print(f"Error initializing Wav2Vec2: {e}")
        print("\nMake sure you have installed:")
        print("  pip install transformers torch librosa")