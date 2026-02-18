"""
Multimodal Quality Metrics Calculator - Technical Validation
=============================================================

This module calculates all quality metrics for the multimodal mental health system:

AUDIO METRICS:
1. SNR (Signal-to-Noise Ratio) in dB
2. VAD (Voice Activity Detection) rate in %
3. Speech duration in seconds

VIDEO METRICS:
4. Face detection rate in %
5. Mean confidence (0-1)
6. AU extraction coverage in %

TEXT METRICS:
7. Word Error Rate (WER) in %

SYNCHRONIZATION METRICS:
8. Utterance retention rate in %
9. Missing data rate by modality in %
10. Temporal alignment deviation in ms

Author: Jeison Jimenez
Date: February 2026
"""

import os
import json
import numpy as np
import pandas as pd
import librosa
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

# Try to import jiwer for WER calculation
try:
    from jiwer import wer as calculate_wer_jiwer
    JIWER_AVAILABLE = True
except ImportError:
    JIWER_AVAILABLE = False
    print("[WARNING] jiwer not installed. WER calculation will be skipped.")
    print("         Install with: pip install jiwer")


class MultimodalMetricsCalculator:
    """
    Calculates all quality metrics for multimodal validation.
    
    Attributes:
        target_sr (int): Target sampling rate for audio
        frame_length (int): Frame length for RMS calculation
        hop_length (int): Hop length for frame analysis
        noise_percentile (float): Percentile for noise floor
        video_fps (float): Video frames per second
    """
    
    def __init__(self,
                 target_sr: int = 16000,
                 frame_length: int = 2048,
                 hop_length: int = 512,
                 noise_percentile: float = 20.0,
                 video_fps: float = 30.0):
        """
        Initialize metrics calculator.
        
        Args:
            target_sr: Target sampling rate (Hz)
            frame_length: Frame length for RMS
            hop_length: Hop length for analysis
            noise_percentile: Percentile for noise floor
            video_fps: Video frames per second
        """
        self.target_sr = target_sr
        self.frame_length = frame_length
        self.hop_length = hop_length
        self.noise_percentile = noise_percentile
        self.video_fps = video_fps
    
    # ============================================================================
    # AUDIO METRICS
    # ============================================================================
    
    def calculate_snr(self, audio_path: str) -> Optional[float]:
        """
        Calculate Signal-to-Noise Ratio in dB.
        
        Method:
        1. Load audio file
        2. Compute RMS energy per frame
        3. Determine noise threshold (bottom 20th percentile)
        4. Separate speech frames from noise frames
        5. Calculate SNR = 20 * log10(speech_rms / noise_rms)
        
        Args:
            audio_path: Path to WAV file
            
        Returns:
            SNR in dB, or None if calculation fails
        """
        try:
            # Load audio
            y, sr = librosa.load(audio_path, sr=self.target_sr, mono=True)
            
            # Calculate RMS energy
            rms = librosa.feature.rms(
                y=y, 
                frame_length=self.frame_length, 
                hop_length=self.hop_length
            )[0]
            
            # Determine noise threshold
            noise_threshold = np.percentile(rms, self.noise_percentile)
            
            # Separate speech and noise frames
            speech_frames = rms > noise_threshold
            noise_frames = ~speech_frames
            
            # Calculate mean RMS for speech and noise
            speech_rms = rms[speech_frames].mean()
            noise_rms = rms[noise_frames].mean()
            
            # Calculate SNR in dB
            snr_db = 20 * np.log10(speech_rms / (noise_rms + 1e-10))
            
            return float(snr_db)
            
        except Exception as e:
            print(f"[ERROR] SNR calculation failed for {audio_path}: {e}")
            return None
    
    def calculate_vad_rate(self, audio_path: str) -> Optional[float]:
        """
        Calculate Voice Activity Detection rate in %.
        
        Method:
        1. Compute RMS energy per frame
        2. Determine energy threshold (20th percentile)
        3. Classify frames as speech (above threshold) or silence
        4. Calculate percentage of speech frames
        
        Args:
            audio_path: Path to WAV file
            
        Returns:
            VAD rate in %, or None if calculation fails
        """
        try:
            # Load audio
            y, sr = librosa.load(audio_path, sr=self.target_sr, mono=True)
            
            # Calculate RMS energy
            rms = librosa.feature.rms(
                y=y, 
                frame_length=self.frame_length, 
                hop_length=self.hop_length
            )[0]
            
            # VAD threshold
            threshold = np.percentile(rms, self.noise_percentile)
            
            # Detect speech frames
            speech_frames = rms > threshold
            
            # Calculate VAD rate
            vad_rate = (speech_frames.sum() / len(speech_frames)) * 100
            
            return float(vad_rate)
            
        except Exception as e:
            print(f"[ERROR] VAD rate calculation failed for {audio_path}: {e}")
            return None
    
    def calculate_speech_duration(self, audio_path: str) -> Optional[float]:
        """
        Calculate total speech duration in seconds.
        
        Method:
        1. Detect speech frames using VAD
        2. Calculate duration of each frame
        3. Sum durations of all speech frames
        
        Args:
            audio_path: Path to WAV file
            
        Returns:
            Speech duration in seconds, or None if calculation fails
        """
        try:
            # Load audio
            y, sr = librosa.load(audio_path, sr=self.target_sr, mono=True)
            
            # Calculate RMS energy
            rms = librosa.feature.rms(
                y=y, 
                frame_length=self.frame_length, 
                hop_length=self.hop_length
            )[0]
            
            # VAD threshold
            threshold = np.percentile(rms, self.noise_percentile)
            
            # Detect speech frames
            speech_frames = rms > threshold
            
            # Calculate frame duration
            frame_duration = self.hop_length / sr
            
            # Total speech duration
            speech_duration = speech_frames.sum() * frame_duration
            
            return float(speech_duration)
            
        except Exception as e:
            print(f"[ERROR] Speech duration calculation failed for {audio_path}: {e}")
            return None
    
    def calculate_audio_metrics(self, audio_path: str) -> Dict[str, Optional[float]]:
        """
        Calculate all audio metrics for a single recording.
        
        Args:
            audio_path: Path to WAV file
            
        Returns:
            Dictionary with SNR, VAD rate, and speech duration
        """
        return {
            'snr_db': self.calculate_snr(audio_path),
            'vad_rate_pct': self.calculate_vad_rate(audio_path),
            'speech_duration_sec': self.calculate_speech_duration(audio_path)
        }
    
    # ============================================================================
    # VIDEO METRICS
    # ============================================================================
    
    def calculate_face_detection_rate(self, openface_csv: str) -> Optional[float]:
        """
        Calculate face detection rate in %.
        
        Method:
        1. Load OpenFace CSV
        2. Count frames where 'success' column = 1
        3. Calculate percentage
        
        Args:
            openface_csv: Path to OpenFace output CSV
            
        Returns:
            Face detection rate in %, or None if calculation fails
        """
        try:
            df = pd.read_csv(openface_csv)
            
            # Strip whitespace from column names (OpenFace adds spaces after commas)
            df.columns = df.columns.str.strip()
            
            total_frames = len(df)
            success_frames = df['success'].sum()
            
            detection_rate = (success_frames / total_frames) * 100
            
            return float(detection_rate)
            
        except Exception as e:
            print(f"[ERROR] Face detection rate calculation failed for {openface_csv}: {e}")
            return None
    
    def calculate_mean_confidence(self, openface_csv: str) -> Optional[float]:
        """
        Calculate mean face detection confidence.
        
        Method:
        1. Load OpenFace CSV
        2. Filter successful frames (success = 1)
        3. Calculate mean of 'confidence' column
        
        Args:
            openface_csv: Path to OpenFace output CSV
            
        Returns:
            Mean confidence (0-1), or None if calculation fails
        """
        try:
            df = pd.read_csv(openface_csv)
            
            # Strip whitespace from column names
            df.columns = df.columns.str.strip()
            
            # Filter successful frames
            successful_df = df[df['success'] == 1]
            
            if len(successful_df) == 0:
                return None
            
            mean_confidence = successful_df['confidence'].mean()
            
            return float(mean_confidence)
            
        except Exception as e:
            print(f"[ERROR] Mean confidence calculation failed for {openface_csv}: {e}")
            return None
    
    def calculate_au_coverage(self, openface_csv: str) -> Optional[float]:
        """
        Calculate Action Unit extraction coverage in %.
        
        Method:
        1. Load OpenFace CSV
        2. Filter successful frames
        3. Identify AU columns (end with '_r')
        4. Count frames with all AUs valid (no NaN)
        5. Calculate percentage
        
        Args:
            openface_csv: Path to OpenFace output CSV
            
        Returns:
            AU extraction coverage in %, or None if calculation fails
        """
        try:
            df = pd.read_csv(openface_csv)
            
            # Strip whitespace from column names
            df.columns = df.columns.str.strip()
            
            # Filter successful frames
            successful_df = df[df['success'] == 1]
            
            if len(successful_df) == 0:
                return None
            
            # Get AU columns (intensity, end with '_r')
            au_cols = [col for col in df.columns if col.startswith('AU') and col.endswith('_r')]
            
            if not au_cols:
                return None
            
            # Count frames with all AUs valid
            au_valid_frames = successful_df[au_cols].notna().all(axis=1).sum()
            au_coverage = (au_valid_frames / len(successful_df)) * 100
            
            return float(au_coverage)
            
        except Exception as e:
            print(f"[ERROR] AU coverage calculation failed for {openface_csv}: {e}")
            return None
    
    def calculate_video_metrics(self, openface_csv: str) -> Dict[str, Optional[float]]:
        """
        Calculate all video metrics for a single recording.
        
        Args:
            openface_csv: Path to OpenFace output CSV
            
        Returns:
            Dictionary with face detection rate, mean confidence, and AU coverage
        """
        return {
            'face_detection_rate_pct': self.calculate_face_detection_rate(openface_csv),
            'mean_confidence': self.calculate_mean_confidence(openface_csv),
            'au_coverage_pct': self.calculate_au_coverage(openface_csv)
        }
    
    # ============================================================================
    # TEXT METRICS
    # ============================================================================
    
    def calculate_wer(self, whisper_text: str, manual_text: str) -> Optional[float]:
        """
        Calculate Word Error Rate in %.
        
        Method:
        1. Normalize both texts (lowercase, remove extra spaces)
        2. Use jiwer library to calculate WER
        3. Convert to percentage
        
        Args:
            whisper_text: Automatic transcription from Whisper
            manual_text: Manual ground truth transcription
            
        Returns:
            WER in %, or None if calculation fails
        """
        if not JIWER_AVAILABLE:
            print("[WARNING] jiwer not installed, WER calculation skipped")
            return None
        
        try:
            # Normalize texts
            whisper_norm = ' '.join(whisper_text.lower().split())
            manual_norm = ' '.join(manual_text.lower().split())
            
            # Calculate WER
            wer_score = calculate_wer_jiwer(manual_norm, whisper_norm) * 100
            
            return float(wer_score)
            
        except Exception as e:
            print(f"[ERROR] WER calculation failed: {e}")
            return None
    
    def calculate_wer_from_files(self, 
                                 whisper_json: str, 
                                 manual_txt: str) -> Optional[float]:
        """
        Calculate WER from Whisper JSON and manual transcription file.
        
        Args:
            whisper_json: Path to Whisper transcription JSON
            manual_txt: Path to manual transcription TXT file
            
        Returns:
            WER in %, or None if calculation fails
        """
        try:
            # Load Whisper transcription
            with open(whisper_json, 'r', encoding='utf-8') as f:
                whisper_data = json.load(f)
                whisper_text = whisper_data.get('text', '')
            
            # Load manual transcription
            with open(manual_txt, 'r', encoding='utf-8') as f:
                manual_text = f.read().strip()
            
            # Calculate WER
            return self.calculate_wer(whisper_text, manual_text)
            
        except Exception as e:
            print(f"[ERROR] WER from files failed: {e}")
            return None
    
    # ============================================================================
    # SYNCHRONIZATION METRICS
    # ============================================================================
    
    def calculate_utterance_retention(self,
                                     whisper_json: str,
                                     sync_excel: str) -> Optional[float]:
        """
        Calculate utterance retention rate in %.
        
        Method:
        1. Count utterances detected by Whisper (segments in JSON)
        2. Count utterances in synchronized Excel (rows in metadata sheet)
        3. Calculate retention rate
        
        Args:
            whisper_json: Path to Whisper transcription JSON
            sync_excel: Path to synchronized features Excel
            
        Returns:
            Utterance retention rate in %, or None if calculation fails
        """
        try:
            # Count initial utterances from Whisper
            with open(whisper_json, 'r', encoding='utf-8') as f:
                whisper_data = json.load(f)
                segments = whisper_data.get('segments', [])
                initial_utterances = len(segments)
            
            if initial_utterances == 0:
                return None
            
            # Count synchronized utterances
            df_metadata = pd.read_excel(sync_excel, sheet_name='metadata')
            synchronized_utterances = len(df_metadata)
            
            # Calculate retention rate
            retention_rate = (synchronized_utterances / initial_utterances) * 100
            
            return float(retention_rate)
            
        except Exception as e:
            print(f"[ERROR] Utterance retention calculation failed: {e}")
            return None
    
    def calculate_missing_data_by_modality(self, sync_excel: str) -> Dict[str, Optional[float]]:
        """
        Calculate missing data rate for each modality in %.
        
        Method:
        1. Load each modality sheet from synchronized Excel
        2. Count NaN values
        3. Calculate percentage
        
        Args:
            sync_excel: Path to synchronized features Excel
            
        Returns:
            Dictionary with missing data rate per modality
        """
        modalities = {
            'Video': 'Video',
            'Audio_eGeMAPS': 'Audio_eGeMAPS',
            'Audio_MFCC': 'Audio_MFCC',
            'Texto': 'Texto',
            'Wav2Vec2': 'Wav2Vec2'
        }
        
        missing_rates = {}
        
        for mod_name, sheet_name in modalities.items():
            try:
                df = pd.read_excel(sync_excel, sheet_name=sheet_name)
                
                total_values = df.size
                missing_values = df.isnull().sum().sum()
                missing_rate = (missing_values / total_values) * 100
                
                missing_rates[f'{mod_name}_missing_pct'] = float(missing_rate)
                
            except Exception as e:
                print(f"[WARNING] Missing data calculation failed for {mod_name}: {e}")
                missing_rates[f'{mod_name}_missing_pct'] = None
        
        return missing_rates
    
    def calculate_temporal_deviation(self,
                                    sync_excel: str,
                                    openface_csv: str) -> Optional[Dict]:
        """
        Calculate temporal deviation between audio and video alignment (CORRECTED VERSION).
        
        IMPROVEMENTS vs original method:
        1. Uses MIDPOINT of each utterance (more robust than edges)
        2. Finds CLOSEST video frame (not first/last within range)
        3. Calculates SIGNED offset (positive = video ahead, negative = video behind)
        4. Reports both mean and SD of offset
        5. Compares SD against theoretical quantization error
        
        Method:
        1. Load Whisper timestamps (audio) and OpenFace timestamps (video)
        2. For each utterance, calculate midpoint time
        3. Find closest video frame to audio midpoint
        4. Calculate signed temporal offset
        5. Compute statistics and quality assessment
        
        Args:
            sync_excel: Path to synchronized features Excel (contains metadata sheet)
            openface_csv: Path to OpenFace output CSV (contains timestamp column)
            
        Returns:
            Dictionary with synchronization metrics:
            - mean_deviation_ms: Mean offset (positive = video ahead)
            - std_deviation_ms: Standard deviation of offset
            - abs_mean_deviation_ms: Mean of |offset|
            - quantization_error_ms: Theoretical quantization error
            - sync_quality: "excellent", "good", "acceptable", or "problematic"
            - n_utterances: Number of utterances analyzed
            
            Or None if calculation fails
        """
        try:
            # Load metadata with Whisper timestamps
            df_metadata = pd.read_excel(sync_excel, sheet_name='metadata')
            
            # Load OpenFace timestamps
            df_video = pd.read_csv(openface_csv)
            df_video.columns = df_video.columns.str.strip()
            
            if 'timestamp' not in df_video.columns:
                print("[WARNING] OpenFace CSV missing 'timestamp' column")
                return None
            
            # Calculate theoretical quantization error (half frame duration)
            frame_duration_ms = 1000.0 / self.video_fps
            quantization_error_ms = frame_duration_ms / 2  # ±16.67 ms for 30fps
            
            offsets_ms = []
            
            for idx, row in df_metadata.iterrows():
                audio_start = row['start_time']
                audio_end = row['end_time']
                
                # Use MIDPOINT of utterance (more robust than edges)
                audio_midpoint = (audio_start + audio_end) / 2
                
                # Find CLOSEST video frame to audio midpoint
                time_differences = np.abs(df_video['timestamp'] - audio_midpoint)
                closest_frame_idx = time_differences.idxmin()
                closest_frame_time = df_video.loc[closest_frame_idx, 'timestamp']
                
                # Calculate SIGNED offset (positive = video ahead, negative = video behind)
                offset_seconds = closest_frame_time - audio_midpoint
                offset_ms = offset_seconds * 1000
                
                offsets_ms.append(offset_ms)
            
            if not offsets_ms:
                print("[WARNING] No utterances found for temporal deviation calculation")
                return None
            
            offsets_array = np.array(offsets_ms)
            
            # Calculate statistics
            mean_offset = np.mean(offsets_array)
            std_offset = np.std(offsets_array, ddof=1)  # Sample SD
            abs_mean_offset = np.mean(np.abs(offsets_array))
            
            # Determine synchronization quality
            # SD should be close to quantization error if sync is good
            if std_offset <= quantization_error_ms * 1.5:
                sync_quality = "excellent"
            elif std_offset <= quantization_error_ms * 2.5:
                sync_quality = "good"
            elif std_offset <= 50:
                sync_quality = "acceptable"
            else:
                sync_quality = "problematic"
            
            results = {
                'mean_deviation_ms': round(float(mean_offset), 2),
                'std_deviation_ms': round(float(std_offset), 2),
                'abs_mean_deviation_ms': round(float(abs_mean_offset), 2),
                'quantization_error_ms': round(quantization_error_ms, 2),
                'sync_quality': sync_quality,
                'n_utterances': len(offsets_ms)
            }
            
            return results
            
        except Exception as e:
            print(f"[ERROR] Temporal deviation calculation failed: {e}")
            return None

    
    def calculate_sync_metrics(self,
                              whisper_json: str,
                              sync_excel: str,
                              openface_csv: str) -> Dict[str, Optional[float]]:
        """
        Calculate all synchronization metrics for a single recording.
        
        Args:
            whisper_json: Path to Whisper transcription JSON
            sync_excel: Path to synchronized features Excel
            openface_csv: Path to OpenFace output CSV
            
        Returns:
            Dictionary with utterance retention, missing data rates, and temporal deviation metrics
        """
        # Calculate utterance retention
        metrics = {
            'utterance_retention_pct': self.calculate_utterance_retention(whisper_json, sync_excel)
        }
        
        # Calculate temporal deviation (returns dict)
        temporal_results = self.calculate_temporal_deviation(sync_excel, openface_csv)
        
        if temporal_results:
            # Add all temporal deviation metrics
            metrics['temporal_deviation_ms'] = temporal_results['abs_mean_deviation_ms']
            metrics['temporal_mean_offset_ms'] = temporal_results['mean_deviation_ms']
            metrics['temporal_std_deviation_ms'] = temporal_results['std_deviation_ms']
            metrics['temporal_sync_quality'] = temporal_results['sync_quality']
            metrics['temporal_n_utterances'] = temporal_results['n_utterances']
        else:
            metrics['temporal_deviation_ms'] = None
            metrics['temporal_mean_offset_ms'] = None
            metrics['temporal_std_deviation_ms'] = None
            metrics['temporal_sync_quality'] = None
            metrics['temporal_n_utterances'] = None
        
        # Add missing data rates by modality
        missing_data = self.calculate_missing_data_by_modality(sync_excel)
        metrics.update(missing_data)
        
        return metrics
    
    # ============================================================================
    # COMPLETE PARTICIPANT ANALYSIS
    # ============================================================================
    
    def analyze_recording(self,
                         participant_folder: str,
                         recording_num: int,
                         manual_transcript_path: Optional[str] = None) -> Dict[str, any]:
        """
        Analyze a single recording and calculate all metrics.
        
        Args:
            participant_folder: Path to participant folder (e.g., data/UTB_001_TIMESTAMP/)
            recording_num: Recording number (1-4)
            manual_transcript_path: Optional path to manual transcription for WER
            
        Returns:
            Dictionary with all metrics for this recording
        """
        print(f"\n[ANALYZING] Recording Q{recording_num:02d}")
        
        participant_path = Path(participant_folder)
        recording_id = f"Q{recording_num:02d}"
        
        # Define file paths
        audio_path = participant_path / 'audio' / f'audio_{recording_id}.wav'
        video_csv = participant_path / 'features' / 'video' / f'video_{recording_id}.csv'
        whisper_json = participant_path / 'features' / 'transcription' / f'audio_{recording_id}_transcription.json'
        sync_excel = participant_path / 'features' / 'synchronized' / f'synchronized_{recording_id}.xlsx'
        
        # Initialize results
        results = {
            'recording': recording_id,
            'participant': participant_path.name
        }
        
        # Audio metrics
        if audio_path.exists():
            print(f"  - Calculating audio metrics...")
            audio_metrics = self.calculate_audio_metrics(str(audio_path))
            results.update(audio_metrics)
        else:
            print(f"  [WARNING] Audio file not found: {audio_path}")
        
        # Video metrics
        if video_csv.exists():
            print(f"  - Calculating video metrics...")
            video_metrics = self.calculate_video_metrics(str(video_csv))
            results.update(video_metrics)
        else:
            print(f"  [WARNING] Video CSV not found: {video_csv}")
        
        # Text metrics (WER)
        if manual_transcript_path and Path(manual_transcript_path).exists():
            if whisper_json.exists():
                print(f"  - Calculating WER...")
                wer = self.calculate_wer_from_files(str(whisper_json), manual_transcript_path)
                results['wer_pct'] = wer
            else:
                print(f"  [WARNING] Whisper JSON not found: {whisper_json}")
        else:
            print(f"  [INFO] Manual transcription not provided, WER skipped")
            results['wer_pct'] = None
        
        # Synchronization metrics
        if sync_excel.exists() and whisper_json.exists() and video_csv.exists():
            print(f"  - Calculating synchronization metrics...")
            sync_metrics = self.calculate_sync_metrics(
                str(whisper_json),
                str(sync_excel),
                str(video_csv)
            )
            results.update(sync_metrics)
        else:
            print(f"  [WARNING] Missing files for sync metrics")
        
        print(f"  ✓ Recording Q{recording_num:02d} analysis complete")
        
        return results
    
    def analyze_participant(self,
                           participant_folder: str,
                           manual_transcripts: Optional[Dict[int, str]] = None) -> pd.DataFrame:
        """
        Analyze all recordings for a participant.
        
        Args:
            participant_folder: Path to participant folder
            manual_transcripts: Optional dict mapping recording number to manual transcript path
                               Example: {1: 'manual_transcripts/UTB_001_Q01_manual.txt'}
            
        Returns:
            DataFrame with metrics for all recordings
        """
        print(f"\n{'='*60}")
        print(f"ANALYZING PARTICIPANT: {Path(participant_folder).name}")
        print(f"{'='*60}")
        
        results = []
        
        for recording_num in range(1, 5):
            manual_path = None
            if manual_transcripts and recording_num in manual_transcripts:
                manual_path = manual_transcripts[recording_num]
            
            metrics = self.analyze_recording(
                participant_folder,
                recording_num,
                manual_path
            )
            results.append(metrics)
        
        df = pd.DataFrame(results)
        
        print(f"\n{'='*60}")
        print(f"PARTICIPANT ANALYSIS COMPLETE")
        print(f"{'='*60}\n")
        
        return df
    
    def analyze_all_participants(self,
                                data_dir: str,
                                manual_transcripts_dir: Optional[str] = None) -> pd.DataFrame:
        """
        Analyze all participants in data directory.
        
        Args:
            data_dir: Path to data directory containing participant folders
            manual_transcripts_dir: Optional directory with manual transcriptions
                                   Expected format: UTB_XXX_QYY_manual.txt
            
        Returns:
            DataFrame with metrics for all participants and recordings
        """
        data_path = Path(data_dir)
        
        # Find all participant folders
        participant_folders = sorted([
            d for d in data_path.iterdir() 
            if d.is_dir() and d.name.startswith('UTB_')
        ])
        
        print(f"\n{'#'*60}")
        print(f"MULTIMODAL QUALITY METRICS CALCULATOR")
        print(f"Data Directory: {data_path}")
        print(f"Found {len(participant_folders)} participant(s)")
        print(f"{'#'*60}")
        
        all_results = []
        
        for participant_folder in participant_folders:
            # Find manual transcriptions for this participant
            manual_transcripts = None
            if manual_transcripts_dir:
                manual_dir = Path(manual_transcripts_dir)
                participant_id = participant_folder.name.split('_')[0]  # Extract UTB_XXX
                
                manual_transcripts = {}
                for q_num in range(1, 5):
                    manual_file = manual_dir / f'{participant_id}_Q{q_num:02d}_manual.txt'
                    if manual_file.exists():
                        manual_transcripts[q_num] = str(manual_file)
            
            # Analyze participant
            df_participant = self.analyze_participant(
                str(participant_folder),
                manual_transcripts
            )
            all_results.append(df_participant)
        
        # Combine all results
        df_all = pd.concat(all_results, ignore_index=True)
        
        return df_all