"""
Feature Synchronization Module with Excel Multi-Sheet Output.

This improved version organizes synchronized features into Excel files with
separate sheets for each modality (OpenFace, OpenSmile, Wav2Vec2), making
it much easier to analyze and work with specific feature types.

Excel Structure:
    - Sheet "Metadata": Utterance info (ID, start, end, duration, transcription) (ID, start, end, duration)
    - Sheet "Video": Facial action units and head pose (from OpenFace) and head pose features
    - Sheet "Audio_eGeMAPS": Prosodic and acoustic features (from OpenSmile) features (eGeMAPS)
    - Sheet "Audio_MFCC": MFCC coefficients
    - Sheet "Texto": Text embeddings (from BETO)
    - Sheet "Wav2Vec2": Deep learning embeddings (if available)
    - Sheet "Summary": Overview statistics

Author: Jeison Jimenez
Date: January 2026
"""

import os
import numpy as np
import pandas as pd
import librosa
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')


class FeatureSynchronizerExcel:
    """
    Synchronizes multimodal features at utterance level and outputs to Excel.
    
    This enhanced version organizes features by modality in separate Excel sheets,
    providing better organization and easier analysis compared to a single CSV file.
    
    Attributes:
        vad_energy_threshold (float): Energy threshold for VAD
        vad_min_duration (float): Minimum utterance duration in seconds
        vad_min_silence (float): Minimum silence between utterances
        target_sr (int): Target sampling rate for audio processing
        output_format (str): Output format ('excel' or 'csv')
    """
    
    def __init__(self,
                 vad_energy_threshold=0.02,
                 vad_min_duration=0.5,
                 vad_min_silence=0.3,
                 target_sr=16000,
                 output_format='excel'):
        """
        Initialize the feature synchronizer with Excel output.
        
        Args:
            vad_energy_threshold (float): Energy threshold for speech detection
            vad_min_duration (float): Minimum duration of valid utterance (seconds)
            vad_min_silence (float): Minimum silence duration between utterances (seconds)
            target_sr (int): Target sampling rate for audio (Hz)
            output_format (str): Output format - 'excel' (default) or 'csv'
        """
        self.vad_energy_threshold = vad_energy_threshold
        self.vad_min_duration = vad_min_duration
        self.vad_min_silence = vad_min_silence
        self.target_sr = target_sr
        self.output_format = output_format

        print("[INFO] Feature Synchronizer (Excel Multi-Sheet) initialized")
        print(f"       Output format: {output_format.upper()}")
        print(f"       VAD energy threshold: {vad_energy_threshold}")
        print(f"       Min utterance duration: {vad_min_duration}s")
        print(f"       Min silence duration: {vad_min_silence}s")
    


    def detect_utterances(self, audio_path: str) -> List[Tuple[float, float]]:
        """
        Detect speech utterances in an audio file using energy-based VAD.
        
        Args:
            audio_path (str): Path to audio file
            
        Returns:
            list: List of (start_time, end_time) tuples for each utterance
        """
        # Load audio
        y, sr = librosa.load(audio_path, sr=self.target_sr)
        
        # Compute short-time energy
        frame_length = int(0.025 * sr)  # 25ms frames
        hop_length = int(0.010 * sr)    # 10ms hop
        
        energy = librosa.feature.rms(
            y=y,
            frame_length=frame_length,
            hop_length=hop_length
        )[0]
        
        # Normalize energy
        energy = energy / (np.max(energy) + 1e-8)
        
        # Detect speech frames
        speech_frames = energy > self.vad_energy_threshold
        
        # Convert frames to time
        times = librosa.frames_to_time(
            np.arange(len(speech_frames)),
            sr=sr,
            hop_length=hop_length
        )
        
        # Find utterance boundaries
        utterances = []
        in_utterance = False
        start_time = 0.0
        
        for i, is_speech in enumerate(speech_frames):
            if is_speech and not in_utterance:
                start_time = times[i]
                in_utterance = True
            elif not is_speech and in_utterance:
                end_time = times[i]
                duration = end_time - start_time
                
                if duration >= self.vad_min_duration:
                    utterances.append((start_time, end_time))
                
                in_utterance = False
        
        # Handle case where speech continues to end of file
        if in_utterance:
            end_time = times[-1]
            duration = end_time - start_time
            if duration >= self.vad_min_duration:
                utterances.append((start_time, end_time))
        
        # Merge utterances that are too close
        merged_utterances = []
        if utterances:
            current_start, current_end = utterances[0]
            
            for start, end in utterances[1:]:
                if start - current_end < self.vad_min_silence:
                    current_end = end
                else:
                    merged_utterances.append((current_start, current_end))
                    current_start, current_end = start, end
            
            merged_utterances.append((current_start, current_end))
        
        print(f"[VAD] Detected {len(merged_utterances)} utterances in {os.path.basename(audio_path)}")
        
        return merged_utterances
    
    def synchronize_features(self,
                            video_csv: str,
                            audio_egemaps_csv: str,
                            audio_path: str,
                            audio_mfcc_csv: Optional[str] = None,
                            wav2vec_csv: Optional[str] = None,
                            transcription_json: Optional[str] = None,
                            whisper_extractor=None,
                            wav2vec_extractor=None) -> Dict[str, pd.DataFrame]:
        """
        Synchronize features from all modalities and organize by modality.
        
        Args:
            video_csv (str): Path to video features CSV (from OpenFace)
            audio_egemaps_csv (str): Path to audio eGeMAPS features CSV (from OpenSmile)
            audio_path (str): Path to original audio file
            audio_mfcc_csv (str, optional): Path to audio MFCC frames CSV
            wav2vec_csv (str, optional): Path to Wav2Vec2 embeddings CSV (deprecated, use wav2vec_extractor)
            transcription_json (str, optional): Path to transcription JSON (from Whisper)
            whisper_extractor (WhisperExtractor, optional): Whisper extractor instance for BETO embeddings
            wav2vec_extractor (Wav2VecExtractor, optional): Wav2Vec2 extractor instance for audio embeddings
            
        Returns:
            dict: Dictionary of DataFrames, one per modality:
                - 'metadata': Utterance metadata with transcriptions
                - 'Video': Video features (from OpenFace)
                - 'Audio_eGeMAPS': Audio eGeMAPS features (from OpenSmile)
                - 'Audio_MFCC': Audio MFCC features (if available)
                - 'Texto': Text embeddings (from BETO) (if available)
                - 'wav2vec': Wav2Vec2 features (if available)
                - 'summary': Summary statistics
        """
        # Load Whisper transcriptions first
        transcription_segments = self._load_transcription(transcription_json)  # RENAMED if whisper_json else None
        
        # Detect utterances: Use Whisper VAD if available, otherwise use librosa VAD
        if transcription_segments:
            utterances = [(seg['start'], seg['end']) for seg in transcription_segments]
            print(f"[VAD] Using Whisper VAD: {len(utterances)} utterances from {os.path.basename(audio_path)}")
        else:
            utterances = self.detect_utterances(audio_path)
            print(f"[VAD] Using librosa VAD: {len(utterances)} utterances from {os.path.basename(audio_path)}")
        
        if not utterances:
            print(f"[WARNING] No utterances detected in {os.path.basename(audio_path)}")
            return {}
        
        # Load feature files
        df_video = self._load_video_features(video_csv)
        df_audio_egemaps = self._load_audio_egemaps_features(audio_egemaps_csv)
        df_audio_mfcc = self._load_audio_mfcc_features(audio_mfcc_csv) if audio_mfcc_csv else None
        
        # Load audio for Wav2Vec2 processing if extractor provided
        audio_signal = None
        if wav2vec_extractor:
            import librosa
            audio_signal, _ = librosa.load(audio_path, sr=16000)
        
        # Initialize lists for each modality
        metadata_list = []
        video_list = []
        audio_egemaps_list = []
        audio_mfcc_list = []
        wav2vec_list = []
        texto_list = []  # NEW: BETO text embeddings
        
        # Extract features for each utterance
        for utt_idx, (start_time, end_time) in enumerate(utterances):
            # Extract features from all modalities first
            video_features = self._extract_utterance_features(
                df_video, start_time, end_time, 'timestamp'
            )
            
            audio_egemaps_features = self._extract_utterance_features(
                df_audio_egemaps, start_time, end_time, 'frameTime'
            )
            
            # Check if required modalities have data (OpenFace and OpenSmile are required)
            if not video_features or not audio_egemaps_features:
                # Skip this utterance if core modalities don't have data
                continue
            
            # Metadata
            metadata = {
                'utterance_id': len(metadata_list) + 1,  # Use list length for sequential IDs
                'start_time': start_time,
                'end_time': end_time,
                'duration': end_time - start_time
            }
            
            # Add transcription if available (directly from Whisper segment)
            transcription = ""
            if transcription_segments and utt_idx < len(transcription_segments):
                transcription = transcription_segments[utt_idx].get('text', '').strip()
                metadata['transcription'] = transcription
            
            # Extract BETO embeddings from transcription using Whisper's BETO model
            if transcription and whisper_extractor:
                beto_embeddings = whisper_extractor.get_text_embeddings(transcription)
                if beto_embeddings is not None:
                    beto_features = {'utterance_id': len(metadata_list) + 1}
                    # Add each embedding dimension as a feature
                    for i, emb_val in enumerate(beto_embeddings):
                        beto_features[f'beto_{i}'] = emb_val
                    texto_list.append(beto_features)
            
            metadata_list.append(metadata)
            
            # OpenFace features
            video_features['utterance_id'] = len(metadata_list)
            video_list.append(video_features)
            
            # OpenSmile features (eGeMAPS LLDs)
            audio_egemaps_features['utterance_id'] = len(metadata_list)
            audio_egemaps_list.append(audio_egemaps_features)
            
            # MFCC features (optional but include if available)
            if df_audio_mfcc is not None:
                audio_mfcc_features = self._extract_utterance_features(
                    df_audio_mfcc, start_time, end_time, 'timestamp'
                )
                if audio_mfcc_features:  # Only add if has data
                    audio_mfcc_features['utterance_id'] = len(metadata_list)
                    audio_mfcc_list.append(audio_mfcc_features)
            
            # Wav2Vec2 features (process in memory for valid utterances only)
            if wav2vec_extractor and audio_signal is not None:
                try:
                    # Extract audio segment for this utterance
                    start_sample = int(start_time * 16000)
                    end_sample = int(end_time * 16000)
                    audio_segment = audio_signal[start_sample:end_sample]
                    
                    # Skip if segment too short
                    if len(audio_segment) >= 400:
                        # Process with Wav2Vec2
                        inputs = wav2vec_extractor.processor(
                            audio_segment,
                            sampling_rate=16000,
                            return_tensors="pt",
                            padding=True
                        )
                        inputs = {k: v.to(wav2vec_extractor.device) for k, v in inputs.items()}
                        
                        import torch
                        import numpy as np
                        with torch.no_grad():
                            outputs = wav2vec_extractor.model(**inputs)
                            embeddings = outputs.last_hidden_state.squeeze(0).cpu().numpy()
                        
                        # Compute statistics (same as wav2vec_extractor._compute_statistics)
                        wav2vec_features = {'utterance_id': len(metadata_list)}
                        
                        embedding_dim = embeddings.shape[1]
                        for i in range(embedding_dim):
                            dim_values = embeddings[:, i]
                            
                            wav2vec_features[f'w2v_{i}_mean'] = float(np.mean(dim_values))
                            wav2vec_features[f'w2v_{i}_std'] = float(np.std(dim_values))
                            wav2vec_features[f'w2v_{i}_min'] = float(np.min(dim_values))
                            wav2vec_features[f'w2v_{i}_max'] = float(np.max(dim_values))
                            wav2vec_features[f'w2v_{i}_median'] = float(np.median(dim_values))
                            wav2vec_features[f'w2v_{i}_q25'] = float(np.percentile(dim_values, 25))
                            wav2vec_features[f'w2v_{i}_q75'] = float(np.percentile(dim_values, 75))
                        
                        wav2vec_list.append(wav2vec_features)
                        
                        # Clear GPU memory if using CUDA
                        if wav2vec_extractor.device.type == 'cuda':
                            torch.cuda.empty_cache()
                except Exception as e:
                    print(f"[WARNING] Wav2Vec2 failed for utterance {len(metadata_list)}: {e}")
        
        # Create DataFrames for each modality
        result = {}
        
        # Metadata sheet
        df_metadata = pd.DataFrame(metadata_list)
        result['metadata'] = df_metadata
        
        # OpenFace sheet
        df_video_sync = pd.DataFrame(video_list)
        if not df_video_sync.empty:
            # Move utterance_id to first column
            cols = ['utterance_id'] + [c for c in df_video_sync.columns if c != 'utterance_id']
            df_video_sync = df_video_sync[cols]
        result['Video'] = df_video_sync
        
        # OpenSmile sheet (eGeMAPS LLDs)
        df_audio_egemaps_sync = pd.DataFrame(audio_egemaps_list)
        if not df_audio_egemaps_sync.empty:
            cols = ['utterance_id'] + [c for c in df_audio_egemaps_sync.columns if c != 'utterance_id']
            df_audio_egemaps_sync = df_audio_egemaps_sync[cols]
        result['Audio_eGeMAPS'] = df_audio_egemaps_sync
        
        # MFCC sheet (NEW)
        if audio_mfcc_list:
            df_audio_mfcc_sync = pd.DataFrame(audio_mfcc_list)
            if not df_audio_mfcc_sync.empty:
                cols = ['utterance_id'] + [c for c in df_audio_mfcc_sync.columns if c != 'utterance_id']
                df_audio_mfcc_sync = df_audio_mfcc_sync[cols]
            result['Audio_MFCC'] = df_audio_mfcc_sync
        
        # Wav2Vec2 sheet (optional)
        if wav2vec_list:
            df_wav2vec_sync = pd.DataFrame(wav2vec_list)
            if not df_wav2vec_sync.empty:
                cols = ['utterance_id'] + [c for c in df_wav2vec_sync.columns if c != 'utterance_id']
                df_wav2vec_sync = df_wav2vec_sync[cols]
            result['Wav2Vec2'] = df_wav2vec_sync
        
        # BETO sheet (NEW - text embeddings)
        if texto_list:
            df_texto_sync = pd.DataFrame(texto_list)
            if not df_texto_sync.empty:
                cols = ['utterance_id'] + [c for c in df_texto_sync.columns if c != 'utterance_id']
                df_texto_sync = df_texto_sync[cols]
            result['Texto'] = df_texto_sync
        


        # BETO text embeddings sheet (NEW)
        if texto_list:
            df_texto_sync = pd.DataFrame(texto_list)
            if not df_texto_sync.empty:
                cols = ['utterance_id'] + [c for c in df_texto_sync.columns if c != 'utterance_id']
                df_texto_sync = df_texto_sync[cols]
            result['Texto'] = df_texto_sync
        
        # Summary sheet
        filtered_count = len(utterances) - len(metadata_list)
        summary_data = {
            'metric': ['Detected Utterances', 'Valid Utterances', 'Filtered Utterances',
                      'Total Duration (s)', 'Avg Duration (s)', 
                      'Min Duration (s)', 'Max Duration (s)', 
                      'Video Features', 'Audio_eGeMAPS Features', 'Audio_MFCC Features', 'Wav2Vec2 Features', 'Texto Features'],
            'value': [
                len(utterances),
                len(metadata_list),
                filtered_count,
                df_metadata['duration'].sum(),
                df_metadata['duration'].mean(),
                df_metadata['duration'].min(),
                df_metadata['duration'].max(),
                len(df_video_sync.columns) - 1 if not df_video_sync.empty else 0,
                len(df_audio_egemaps_sync.columns) - 1 if not df_audio_egemaps_sync.empty else 0,
                len(result.get('Audio_MFCC', pd.DataFrame()).columns) - 1 if 'Audio_MFCC' in result else 0,
                len(result.get('Wav2Vec2', pd.DataFrame()).columns) - 1 if 'Wav2Vec2' in result else 0,
                len(result.get('Texto', pd.DataFrame()).columns) - 1 if 'Texto' in result else 0
            ]
        }
        
        df_summary = pd.DataFrame(summary_data)
        result['summary'] = df_summary
        
        print(f"[SYNC] Synchronized {len(metadata_list)} utterances")
        print(f"       Video features: {len(df_video_sync.columns) - 1}")
        print(f"       Audio_eGeMAPS features: {len(df_audio_egemaps_sync.columns) - 1}")
        if 'Audio_MFCC' in result:
            print(f"       Audio_MFCC features: {len(result['Audio_MFCC'].columns) - 1}")
        if 'Wav2Vec2' in result:
            print(f"       Wav2Vec2 features: {len(result['Wav2Vec2'].columns) - 1}")
        if 'Texto' in result:
            print(f"       Texto features: {len(result['Texto'].columns) - 1}")
        
        return result
    
    def _load_video_features(self, csv_path: str) -> pd.DataFrame:
        """Load video features CSV (from OpenFace) and exclude non-informative columns."""
        if not os.path.exists(csv_path):
            print(f"[WARNING] OpenFace CSV not found: {csv_path}")
            return pd.DataFrame()
        
        df = pd.read_csv(csv_path)
        
        # Normalize column names (remove leading spaces if any)
        df.columns = df.columns.str.strip()
        
        # Exclude metadata columns that should not be used as features
        columns_to_exclude = ['frame', 'face_id', 'confidence', 'success']
        df = df.drop(columns=[col for col in columns_to_exclude if col in df.columns])
        
        print(f"[INFO] Loaded OpenFace features: {len(df.columns)} columns")
        
        return df
    
    def _load_audio_egemaps_features(self, csv_path: str) -> pd.DataFrame:  # RENAMED: was _load_opensmile_features
        """Load audio eGeMAPS features CSV (from OpenSmile)."""
        if not os.path.exists(csv_path):
            print(f"[WARNING] OpenSmile CSV not found: {csv_path}")
            return pd.DataFrame()
        
        df = pd.read_csv(csv_path, sep=';')
        
        # Si no tiene frameTime, créala desde el índice
        if 'frameTime' not in df.columns:
            # OpenSmile MFCC frames: 10ms por frame (0.01s)
            df['frameTime'] = df.index * 0.01
            print(f"[INFO] Created frameTime column from index (10ms per frame)")
        
        return df
    
    def _load_audio_mfcc_features(self, csv_path: str) -> pd.DataFrame:  # RENAMED: was _load_mfcc_features
        """Load MFCC features CSV."""
        if not os.path.exists(csv_path):
            print(f"[WARNING] MFCC CSV not found: {csv_path}")
            return pd.DataFrame()
        
        df = pd.read_csv(csv_path)
        
        # Si no tiene timestamp, créala desde el índice
        if 'timestamp' not in df.columns:
            # MFCC frames: 10ms por frame (0.01s)
            df['timestamp'] = df.index * 0.01
            print(f"[INFO] Created timestamp column for MFCC from index (10ms per frame)")
        
        return df
    
    def _load_wav2vec_features(self, csv_path: str) -> pd.DataFrame:
        """
        Load Wav2Vec2 embeddings CSV.
        
        Supports both utterance-level and frame-level formats:
        - Utterance-level: Has utterance_id, start_time, end_time, duration columns
        - Frame-level: Has timestamp column
        """
        if not os.path.exists(csv_path):
            print(f"[WARNING] Wav2Vec2 CSV not found: {csv_path}")
            return pd.DataFrame()
        
        df = pd.read_csv(csv_path)
        
        if 'utterance_id' in df.columns:
            print(f"[INFO] Loaded Wav2Vec2 utterance-level embeddings: {len(df)} utterances")
            return df
        elif 'timestamp' in df.columns:
            print(f"[INFO] Loaded Wav2Vec2 frame-level embeddings: {len(df)} frames")
            return df
        else:
            print(f"[WARNING] Wav2Vec2 CSV has unexpected format")
            return pd.DataFrame()
    

    def _load_transcription(self, json_path: str) -> Optional[List[Dict]]:  # RENAMED: was _load_whisper_transcription
        """
        Load Whisper transcription JSON file.
        
        Args:
            json_path (str): Path to Whisper JSON file
            
        Returns:
            list: List of transcription segments with timestamps, or None if failed
        """
        if not os.path.exists(json_path):
            print(f"[WARNING] Whisper JSON not found: {json_path}")
            return None
        
        try:
            import json
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check if segments exist (with timestamps)
            if 'segments' in data and data['segments']:
                print(f"[INFO] Loaded {len(data['segments'])} Whisper segments")
                return data['segments']
            
            # If no segments, use full text (no timestamp mapping possible)
            elif 'text' in data:
                print(f"[WARNING] Whisper JSON has no segments (no timestamps)")
                return None
            
            else:
                print(f"[WARNING] Unexpected Whisper JSON format")
                return None
                
        except Exception as e:
            print(f"[ERROR] Failed to load Whisper JSON: {e}")
            return None

    def _match_transcription_to_utterance(self, 
                                         start_time: float, 
                                         end_time: float,
                                         transcription_segments: List[Dict]) -> str:
        """
        Match Whisper transcription segments to an utterance based on temporal overlap.
        
        Args:
            start_time (float): Utterance start time
            end_time (float): Utterance end time
            transcription_segments (list): List of Whisper segments with timestamps
            
        Returns:
            str: Transcription text for this utterance
        """
        if not transcription_segments:
            return ""
        
        matched_texts = []
        
        for segment in transcription_segments:
            # Whisper segment timestamps
            seg_start = segment.get('start', 0.0)
            seg_end = segment.get('end', 0.0)
            seg_text = segment.get('text', '').strip()
            
            if not seg_text:
                continue
            
            # Calculate overlap
            overlap_start = max(start_time, seg_start)
            overlap_end = min(end_time, seg_end)
            overlap_duration = max(0, overlap_end - overlap_start)
            
            # If there's significant overlap (>50% of segment or >0.1s)
            segment_duration = seg_end - seg_start
            if segment_duration > 0:
                overlap_ratio = overlap_duration / segment_duration
                
                # Include segment if >50% overlap or >0.1s overlap
                if overlap_ratio > 0.5 or overlap_duration > 0.1:
                    matched_texts.append(seg_text)
        
        # Combine all matched segments
        transcription = ' '.join(matched_texts).strip()
        
        return transcription if transcription else "[no speech detected]"

    def _extract_utterance_features(self,
                                   df: pd.DataFrame,
                                   start_time: float,
                                   end_time: float,
                                   time_column: str) -> Dict:
        """
        Extract aggregated features for a specific utterance window.
        
        ✓ FIXED: Now properly excludes timestamp column from feature aggregation
        
        Args:
            df (pd.DataFrame): Feature DataFrame
            start_time (float): Utterance start time
            end_time (float): Utterance end time
            time_column (str): Name of the time column (e.g., 'timestamp' or 'frameTime')
            
        Returns:
            dict: Aggregated features for the utterance (without timestamp)
        """
        if df.empty or time_column not in df.columns:
            return {}
        
        # Filter frames within utterance window
        mask = (df[time_column] >= start_time) & (df[time_column] <= end_time)
        df_utterance = df[mask]
        
        if df_utterance.empty:
            return {}
        
        # Exclude time/metadata columns from aggregation  
        columns_to_exclude = [time_column, 'timestamp', 'frameTime', 'frame']
        
        # Get numeric columns only
        numeric_cols = df_utterance.select_dtypes(include=[np.number]).columns.tolist()
        numeric_cols = [col for col in numeric_cols if col not in columns_to_exclude]
        
        # Compute aggregated statistics
        features = {}
        
        for col in numeric_cols:
            values = df_utterance[col].values
            
            features[f'{col}_mean'] = np.mean(values)
            features[f'{col}_std'] = np.std(values)
            features[f'{col}_min'] = np.min(values)
            features[f'{col}_max'] = np.max(values)
            features[f'{col}_median'] = np.median(values)
            features[f'{col}_q25'] = np.percentile(values, 25)
            features[f'{col}_q75'] = np.percentile(values, 75)
        
        return features
    
    def _save_to_excel(self, data_dict: Dict[str, pd.DataFrame], output_path: str):
        """
        Save synchronized features to Excel file with multiple sheets.
        
        Args:
            data_dict (dict): Dictionary of DataFrames (one per modality)
            output_path (str): Output Excel file path
        """
        print(f"\n[EXCEL] Saving to: {output_path}")
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Write each sheet
            for sheet_name, df in data_dict.items():
                if not df.empty:
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    print(f"        Sheet '{sheet_name}': {len(df)} rows × {len(df.columns)} columns")
        
        print(f"[EXCEL] ✓ Saved successfully")
    
    def _save_to_csv_folder(self, data_dict: Dict[str, pd.DataFrame], 
                           output_dir: str, base_name: str):
        """
        Save synchronized features to separate CSV files.
        
        Args:
            data_dict (dict): Dictionary of DataFrames (one per modality)
            output_dir (str): Output directory for CSV files
            base_name (str): Base name for output files
        """
        print(f"\n[CSV] Saving to: {output_dir}")
        
        for modality, df in data_dict.items():
            if not df.empty:
                csv_path = os.path.join(output_dir, f'{base_name}_{modality}.csv')
                df.to_csv(csv_path, index=False)
                print(f"[CSV] Saved: {csv_path}")
    
    def process_recording(self,
                         participant_folder: str,
                         recording_num: int,
                         output_dir: Optional[str] = None,
                         whisper_extractor=None,
                         wav2vec_extractor=None) -> bool:
        """
        Process a single recording and generate synchronized features.
        
        Args:
            participant_folder (str): Path to participant folder
            recording_num (int): Recording number (1-4)
            output_dir (str, optional): Output directory
            whisper_extractor (WhisperExtractor, optional): Whisper extractor for BETO embeddings
            wav2vec_extractor (Wav2VecExtractor, optional): Wav2Vec2 extractor for audio embeddings
            
        Returns:
            bool: True if successful, False otherwise
        """
        print(f"\n[SYNC] Processing recording Q{recording_num:02d}")
        
        # Define file paths
        video_num_str = f"Q{recording_num:02d}"
        audio_path = os.path.join(participant_folder, 'audio', f'audio_{video_num_str}.wav')
        
        features_dir = os.path.join(participant_folder, 'features')
        video_csv = os.path.join(features_dir, 'video', f'video_{video_num_str}.csv')
        audio_egemaps_csv = os.path.join(features_dir, 'audio', f'audio_{video_num_str}_eGeMAPS_LLDs.csv')
        audio_mfcc_csv = os.path.join(features_dir, 'audio', f'audio_{video_num_str}_mfcc_frames.csv')
        transcription_json = os.path.join(features_dir, 'transcription', f'audio_{video_num_str}_transcription.json')
        
        # Check required files
        if not os.path.exists(audio_path):
            print(f"[ERROR] Audio file not found: {audio_path}")
            return False
        
        if not os.path.exists(video_csv):
            print(f"[ERROR] Video CSV not found: {video_csv}")
            return False
        
        if not os.path.exists(audio_egemaps_csv):
            print(f"[ERROR] Audio eGeMAPS CSV not found: {audio_egemaps_csv}")
            return False
        
        # Set output directory
        if output_dir is None:
            output_dir = os.path.join(features_dir, 'synchronized')
        os.makedirs(output_dir, exist_ok=True)
        
        # Synchronize features
        try:
            data_dict = self.synchronize_features(
                video_csv=video_csv,
                audio_egemaps_csv=audio_egemaps_csv,
                audio_path=audio_path,
                audio_mfcc_csv=audio_mfcc_csv if os.path.exists(audio_mfcc_csv) else None,
                wav2vec_csv=None,
                transcription_json=transcription_json if os.path.exists(transcription_json) else None,
                whisper_extractor=whisper_extractor,
                wav2vec_extractor=wav2vec_extractor
            )
            
            if not data_dict:
                print(f"[ERROR] No synchronized features generated")
                return False
            
            # Save based on output format
            if self.output_format == 'excel':
                output_path = os.path.join(output_dir, f'synchronized_{video_num_str}.xlsx')
                self._save_to_excel(data_dict, output_path)
            else:  # csv
                self._save_to_csv_folder(data_dict, output_dir, f'synchronized_{video_num_str}')
            
            print(f"[SUCCESS] Features synchronized successfully")
            
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to synchronize features: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    def process_participant(self, participant_folder: str, whisper_extractor=None, wav2vec_extractor=None) -> Dict:
        """
        Process all recordings for a participant.
        
        Args:
            participant_folder (str): Path to participant folder
            whisper_extractor (WhisperExtractor, optional): Whisper extractor for BETO embeddings
            wav2vec_extractor (Wav2VecExtractor, optional): Wav2Vec2 extractor for audio embeddings
            
        Returns:
            dict: Processing statistics
        """
        print(f"\n{'='*60}")
        print(f"SYNCHRONIZING PARTICIPANT: {os.path.basename(participant_folder)}")
        print(f"{'='*60}")
        
        stats = {
            'success': 0,
            'failed': 0,
            'recordings': []
        }
        
        # Process each recording (1-4)
        for recording_num in range(1, 5):
            success = self.process_recording(participant_folder, recording_num, whisper_extractor=whisper_extractor, wav2vec_extractor=wav2vec_extractor)
            
            stats['recordings'].append({
                'recording': recording_num,
                'success': success
            })
            
            if success:
                stats['success'] += 1
            else:
                stats['failed'] += 1
        
        print(f"\n{'='*60}")
        print(f"SYNCHRONIZATION COMPLETE")
        print(f"  Success: {stats['success']}/4")
        print(f"  Failed:  {stats['failed']}/4")
        print(f"{'='*60}")
        
        return stats


def main():
    """
    Main function for testing the synchronizer.
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Synchronize multimodal features with Excel multi-sheet output'
    )
    
    parser.add_argument(
        '--participant',
        required=True,
        help='Path to participant folder (e.g., data/UTB_001_20250101_120000)'
    )
    
    parser.add_argument(
        '--recording',
        type=int,
        choices=[1, 2, 3, 4],
        help='Process specific recording (1-4). If not specified, processes all.'
    )
    
    parser.add_argument(
        '--output-format',
        choices=['excel', 'csv'],
        default='excel',
        help='Output format: excel (multi-sheet) or csv (separate files)'
    )
    
    parser.add_argument(
        '--vad-threshold',
        type=float,
        default=0.02,
        help='VAD energy threshold (default: 0.02)'
    )
    
    parser.add_argument(
        '--min-duration',
        type=float,
        default=0.5,
        help='Minimum utterance duration in seconds (default: 0.5)'
    )
    
    parser.add_argument(
        '--min-silence',
        type=float,
        default=0.3,
        help='Minimum silence between utterances in seconds (default: 0.3)'
    )
    
    args = parser.parse_args()
    
    # Initialize synchronizer
    synchronizer = FeatureSynchronizerExcel(
        vad_energy_threshold=args.vad_threshold,
        vad_min_duration=args.min_duration,
        vad_min_silence=args.min_silence,
        output_format=args.output_format
    )
    
    # Process participant
    if args.recording:
        synchronizer.process_recording(args.participant, args.recording)
    else:
        synchronizer.process_participant(args.participant)


if __name__ == "__main__":
    main()