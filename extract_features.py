"""
Feature Extraction Pipeline for Multimodal Assessment System - PARALLEL VERSION (FIXED v3).

This module provides a comprehensive pipeline for extracting audio and video
features from participant recordings. It coordinates multiple feature extractors
(OpenFace, OpenSmile, Wav2Vec2, Mel Spectrogram) and manages the processing workflow.

The pipeline:
    1. Scans participant data directories
    2. Identifies participants requiring processing
    3. Extracts video features using OpenFace (TRUE PARALLEL)
    4. Extracts audio features using OpenSmile and optionally Wav2Vec2
    5. Optionally generates Mel spectrogram visualizations
    6. Generates processing logs and statistics

Author: Jeison Jimenez
Date: October 2025
Modified: Parallel processing version (FIXED v3 - Optional 4th recording)    
"""

import os
import sys
import argparse
import json
from datetime import datetime
from pathlib import Path

# Add parent directory to path for module imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from extractors.openface_parallel import OpenFaceWrapperParallel
from extractors.opensmile_extractor import OpenSmileExtractor
from extractors.wav2vec_extractor import Wav2VecExtractor
from extractors.mel_spectrogram import MelSpectrogramExtractor
from extractors.whisper_extractor import WhisperExtractor
from extractors.beto_extractor import BETOExtractor
from extractors.feature_synchronizer import FeatureSynchronizerExcel



class FeatureExtractor:
    """
    Coordinator for multimodal feature extraction pipeline - PARALLEL VERSION (FIXED v3).
    
    This class manages the complete feature extraction workflow, including:
    - Participant scanning and status tracking
    - Video feature extraction with OpenFace (TRUE PARALLEL PROCESSING)
    - Audio feature extraction with OpenSmile
    - Optional deep learning features with Wav2Vec2
    - Optional audio transcription with Whisper
    - Progress logging and error handling
    
    Attributes:
        data_dir (str): Root directory containing participant data
        use_wav2vec (bool): Whether to extract Wav2Vec2 embeddings
        use_mel_spectrogram (bool): Whether to generate Mel spectrogram visualizations
        use_whisper (bool): Whether to transcribe audio to text
        openface (OpenFaceWrapperParallel): OpenFace parallel extraction interface
        opensmile (OpenSmileExtractor): OpenSmile extraction interface
        wav2vec (Wav2VecExtractor): Wav2Vec2 extraction interface (optional)
        mel_spectrogram (MelSpectrogramExtractor): Mel spectrogram extractor (optional)
        whisper (WhisperExtractor): Whisper transcription extractor (optional)
        max_workers (int): Maximum number of parallel workers for OpenFace
    """
    
    # Expected number of recordings per participant
    # Note: 4th recording is optional, so participants with 3+ recordings are considered complete
    MIN_REQUIRED_RECORDINGS = 3  # Minimum to consider participant complete
    EXPECTED_RECORDINGS = 4  # Maximum expected (for iteration)
    
    # File naming patterns
    VIDEO_PATTERN = "video_Q{:02d}.avi"
    AUDIO_PATTERN = "audio_Q{:02d}.wav"
    
    def __init__(self,
                 data_dir="data",
                 openface_path=r"C:\IA\OpenFace\FeatureExtraction.exe",
                 use_wav2vec=False,
                 use_mel_spectrogram=False,
                 use_whisper=True,  # CHANGED: Enabled by default for transcriptions
                 whisper_model='small',
                 whisper_timestamps=True,  # CHANGED: Enabled by default for utterance mapping
                 max_workers=None,  # FIXED: None = auto (cpu_count - 1)
                 use_sync=True,
                 sync_only=False,  # NEW: Only run synchronization (skip extraction)
                 vad_threshold=0.02,
                 vad_min_duration=0.5,
                 vad_min_silence=0.3):
        """
        Initialize the feature extraction pipeline with parallel processing.
        
        Args:
            data_dir (str): Root directory containing participant folders
            openface_path (str): Path to OpenFace FeatureExtraction executable
            use_wav2vec (bool): Enable Wav2Vec2 feature extraction (requires GPU)
            use_mel_spectrogram (bool): Enable Mel spectrogram visualization generation
            use_whisper (bool): Enable audio transcription with Whisper
            whisper_model (str): Whisper model size ('tiny', 'base', 'small', 'medium', 'large-v3')
            whisper_timestamps (bool): Include timestamps in Whisper transcriptions
            max_workers (int): Max parallel workers for OpenFace (None = cpu_count - 1)
        """
        self.data_dir = data_dir
        self.use_wav2vec = use_wav2vec
        self.use_mel_spectrogram = use_mel_spectrogram
        self.use_whisper = use_whisper
        self.max_workers = max_workers
        self.use_sync = use_sync
        self.sync_only = sync_only  # NEW: Only run synchronization

        # Initialize extractors based on mode
        if sync_only:
            self._print_header("INITIALIZING EXTRACTORS (SYNC-ONLY MODE)")
            print("[INFO] Sync-only mode: Skipping OpenFace, OpenSmile, Whisper")

            # Set extraction modules to None (not needed in sync-only mode)
            self.openface = None
            self.opensmile = None
            self.mel_spectrogram = None
            self.whisper = None

            # Initialize BETO for text embeddings
            try:
                self.beto = BETOExtractor()
                print("[INFO] BETO extractor enabled")
            except Exception as e:
                print(f"[WARNING] Failed to initialize BETO: {e}")
                print("[INFO] Continuing without BETO embeddings")
                self.beto = None

            # Wav2Vec2 for audio embeddings (if requested)
            if self.use_wav2vec:
                try:
                    self.wav2vec = Wav2VecExtractor()
                    print("[INFO] Wav2Vec2 extractor enabled")
                except Exception as e:
                    print(f"[WARNING] Failed to initialize Wav2Vec2: {e}")
                    print("[INFO] Continuing without Wav2Vec2 features")
                    self.use_wav2vec = False
                    self.wav2vec = None
            else:
                print("[INFO] Wav2Vec2 extractor disabled")
                self.wav2vec = None

            # Initialize synchronizer (always needed in sync-only mode)
            try:
                self.synchronizer = FeatureSynchronizerExcel(
                    vad_energy_threshold=vad_threshold,
                    vad_min_duration=vad_min_duration,
                    vad_min_silence=vad_min_silence,
                    output_format='excel'
                )
                print("[INFO] Feature synchronizer enabled")
            except Exception as e:
                print(f"[ERROR] Failed to initialize synchronizer: {e}")
                raise Exception("Synchronizer is required for sync-only mode")

        else:
            # Normal extraction mode
            self._print_header("INITIALIZING EXTRACTORS (PARALLEL VERSION - FIXED v3)")

            # BETO is not needed during extraction (only during sync)
            self.beto = None

            # FIXED: Use parallel version with consistent max_workers default
            # NOTE: Subsampling disabled - always use original frame rate
            self.openface = OpenFaceWrapperParallel(
                openface_exe_path=openface_path,
                use_subsampling=False,
                max_workers=max_workers  # FIXED: None will auto-select cpu_count - 1
            )

            self.opensmile = OpenSmileExtractor()

            # Wav2Vec2 is optional due to computational requirements
            if self.use_wav2vec:
                try:
                    self.wav2vec = Wav2VecExtractor()
                    print("[INFO] Wav2Vec2 extractor enabled")
                except Exception as e:
                    print(f"[WARNING] Failed to initialize Wav2Vec2: {e}")
                    print("[INFO] Continuing without Wav2Vec2 features")
                    self.use_wav2vec = False
                    self.wav2vec = None
            else:
                print("[INFO] Wav2Vec2 extractor disabled")
                self.wav2vec = None

            # Mel Spectrogram is optional for visualization
            if self.use_mel_spectrogram:
                try:
                    self.mel_spectrogram = MelSpectrogramExtractor()
                    print("[INFO] Mel Spectrogram extractor enabled")
                except Exception as e:
                    print(f"[WARNING] Failed to initialize Mel Spectrogram: {e}")
                    print("[INFO] Continuing without Mel Spectrogram visualizations")
                    self.use_mel_spectrogram = False
                    self.mel_spectrogram = None
            else:
                print("[INFO] Mel Spectrogram extractor disabled")
                self.mel_spectrogram = None

            # Whisper is optional for audio transcription
            if self.use_whisper:
                try:
                    self.whisper = WhisperExtractor(
                        model_size=whisper_model,
                        with_timestamps=whisper_timestamps,
                        language='es'
                    )
                    print("[INFO] Whisper transcription extractor enabled")
                    print(f"       Model: {whisper_model}")
                    print(f"       Timestamps: {'Enabled' if whisper_timestamps else 'Disabled'}")
                    print(f"       Language: Spanish")
                except Exception as e:
                    print(f"[WARNING] Failed to initialize Whisper: {e}")
                    print("[INFO] Continuing without Whisper transcription")
                    self.use_whisper = False
                    self.whisper = None
            else:
                print("[INFO] Whisper transcription extractor disabled")
                self.whisper = None

            # Initialize synchronizer
            if self.use_sync:
                try:
                    self.synchronizer = FeatureSynchronizerExcel(
                        vad_energy_threshold=vad_threshold,
                        vad_min_duration=vad_min_duration,
                        vad_min_silence=vad_min_silence,
                        output_format='excel'
                    )
                    print("[INFO] Feature synchronizer enabled")
                except Exception as e:
                    print(f"[WARNING] Failed to initialize synchronizer: {e}")
                    print("[INFO] Continuing without synchronization")
                    self.use_sync = False
                    self.synchronizer = None
            else:
                print("[INFO] Feature synchronizer disabled")
                self.synchronizer = None

        print()
    
    def scan_participants(self):
        """
        Scan data directory and classify participants by processing status.
        
        Participants are classified into three categories:
        - Complete: Minimum required features successfully extracted (3+ recordings)
        - Pending (full): No features directory exists
        - Pending (partial): Features directory exists but incomplete
        
        Returns:
            dict: Dictionary containing:
                - 'complete' (list): Fully processed participants
                - 'pending_full' (list): Participants needing full processing
                - 'pending_partial' (list): Participants needing partial processing
                - 'total' (int): Total number of participants found
        """
        self._print_header("SCANNING PARTICIPANTS")
        
        if not os.path.exists(self.data_dir):
            print(f"[ERROR] Data directory not found: {self.data_dir}")
            return {
                'complete': [],
                'pending_full': [],
                'pending_partial': [],
                'total': 0
            }
        
        # Identify participant folders (format: UTB_XXX_timestamp)
        all_folders = [
            f for f in os.listdir(self.data_dir)
            if f.startswith('UTB_') and 
            os.path.isdir(os.path.join(self.data_dir, f))
        ]
        
        complete = []
        pending_full = []
        pending_partial = []
        
        # Classify each participant
        for folder in all_folders:
            participant_path = os.path.join(self.data_dir, folder)
            features_path = os.path.join(participant_path, 'features')
            
            if not os.path.exists(features_path):
                # No features directory - requires full processing
                pending_full.append(folder)
            else:
                # Features directory exists - check completeness
                if self._is_complete(participant_path):
                    complete.append(folder)
                else:
                    pending_partial.append(folder)
        
        # Display summary
        print(f"\nTotal participants found: {len(all_folders)}")
        print(f"  [COMPLETE] {len(complete)} participants (3+ recordings processed)")
        print(f"  [PENDING]  {len(pending_full)} participants (no features)")
        print(f"  [PARTIAL]  {len(pending_partial)} participants (incomplete)")
        print()
        
        return {
            'complete': complete,
            'pending_full': pending_full,
            'pending_partial': pending_partial,
            'total': len(all_folders)
        }
    
    def _is_complete(self, participant_path):
        """
        Verify if sufficient features have been extracted for a participant.
        
        FIXED v3: Now checks for at least MIN_REQUIRED_RECORDINGS (3) complete recordings.
        The 4th recording is optional, so participants with 3 recordings are complete.
        
        A recording is considered complete when it has:
        - Video features: CSV file from OpenFace (video_QXX.csv)
        - Audio features (OpenSmile): 3 files (eGeMAPS, MFCC frames, MFCC agg)
        - Audio transcription (Whisper): TXT file (MANDATORY)
        - Audio features (Wav2Vec2): 2 files if enabled (optional)
        - Mel Spectrogram: PNG file if enabled (optional)
        
        Args:
            participant_path (str): Path to participant's root directory
            
        Returns:
            bool: True if at least MIN_REQUIRED_RECORDINGS complete, False otherwise
        """
        features_path = os.path.join(participant_path, 'features')
        video_path = os.path.join(features_path, 'video')  # Features from OpenFace
        audio_path = os.path.join(features_path, 'audio')  # Features from OpenSmile
        
        # Check subdirectories exist
        if not os.path.exists(video_path) or not os.path.exists(audio_path):
            return False
        
        # Count how many complete recordings exist
        complete_recordings = 0
        
        for i in range(1, self.EXPECTED_RECORDINGS + 1):
            recording_complete = True
            
            # Check video feature file (CSV named like the video: video_Q01.csv, etc.)
            csv_file = os.path.join(video_path, f'video_Q{i:02d}.csv')
            if not os.path.exists(csv_file):
                recording_complete = False
            
            # Check audio feature files from OpenSmile
            if recording_complete:
                audio_prefix = f'audio_Q{i:02d}'
                egemaps_file = os.path.join(audio_path, f'{audio_prefix}_egemaps.csv')
                mfcc_frames_file = os.path.join(audio_path, f'{audio_prefix}_mfcc_frames.csv')
                mfcc_agg_file = os.path.join(audio_path, f'{audio_prefix}_mfcc_aggregated.csv')
                
                if not all([
                    os.path.exists(egemaps_file),
                    os.path.exists(mfcc_frames_file),
                    os.path.exists(mfcc_agg_file)
                ]):
                    recording_complete = False
            
            # Note: Wav2Vec2 and Mel Spectrogram are optional features
            # They do not affect whether a recording is considered complete
            
            # Check Mel Spectrogram PNG files if enabled
            if self.use_mel_spectrogram and recording_complete:
                audio_prefix = f'audio_Q{i:02d}'
                mel_png = os.path.join(audio_path, f'{audio_prefix}_mel_spectrogram.png')
                
                if not os.path.exists(mel_png):
                    recording_complete = False
            
            # Check Whisper transcription files (MANDATORY)
            if recording_complete:
                audio_prefix = f'audio_Q{i:02d}'
                transcription_dir = os.path.join(features_path, 'transcription')
                transcription_txt = os.path.join(transcription_dir, f'{audio_prefix}_transcription.txt')
                
                if not os.path.exists(transcription_txt):
                    recording_complete = False
            
            # If this recording is complete, increment counter
            if recording_complete:
                complete_recordings += 1
        
        # Consider participant complete if they have at least MIN_REQUIRED_RECORDINGS
        return complete_recordings >= self.MIN_REQUIRED_RECORDINGS
    
    def process_all_pending(self):
        """
        Process all participants that require feature extraction.
        
        This method:
        1. Scans for pending participants
        2. Processes each participant sequentially
        3. Reports overall progress and completion status
        
        Participants with partial processing are prioritized for completion.
        """
        self._print_header("BATCH PROCESSING - ALL PENDING PARTICIPANTS")
        
        # Scan participants
        scan_results = self.scan_participants()
        
        # Combine full and partial pending participants
        if self.sync_only:
            # In sync-only mode, process ALL participants with features (including complete)
            pending = scan_results['pending_full'] + scan_results['pending_partial'] + scan_results['complete']
        else:
            pending = scan_results['pending_full'] + scan_results['pending_partial']

        if not pending:
            print("[INFO] No pending participants found. All data processed!")
            return
        
        print(f"[INFO] Starting batch processing of {len(pending)} participants")
        if self.sync_only:
            print(f"[INFO] Mode: SYNC-ONLY (skipping extraction)")
        else:
            print(f"[INFO] Parallel workers: {self.openface.max_workers}")
        print(f"[INFO] Minimum required recordings: {self.MIN_REQUIRED_RECORDINGS}")
        print()
        
        # Process each participant
        for idx, participant_folder in enumerate(pending, 1):
            print(f"\n{'='*60}")
            print(f"PARTICIPANT {idx}/{len(pending)}: {participant_folder}")
            print(f"{'='*60}\n")
            
            self.process_participant(participant_folder)
        
        # Final summary
        print("\n" + "="*60)
        print("BATCH PROCESSING COMPLETE")
        print("="*60)
        print(f"Total participants processed: {len(pending)}")
        print("="*60 + "\n")
    
    def process_participant(self, participant_folder):
        """
        Extract features for a single participant - PARALLEL VERSION (FIXED v3).
        
        This method coordinates the complete feature extraction workflow:
        1. Validates participant directory structure
        2. Identifies all video and audio files (processes up to 4)
        3. Processes ALL videos in TRUE PARALLEL using ProcessPoolExecutor
        4. Processes audio files sequentially (OpenSmile + optional Wav2Vec2)
        5. Generates detailed processing log
        
        FIXES v3:
        - Accepts 3+ recordings as complete (4th is optional)
        - Uses ProcessPoolExecutor for REAL parallelism (not threading)
        - No timeout limit on video processing
        - CSV files are named to match video files exactly
        
        PERFORMANCE:
        - Videos processed in true parallel across multiple CPU cores
        - ~3-4x speedup with 4 workers on quad-core CPU
        - Automatic load balancing across available cores
        
        Args:
            participant_folder (str): Participant folder name (e.g., UTB_001_...)
        """
        participant_path = os.path.join(self.data_dir, participant_folder)

        # Validate participant directory
        if not os.path.exists(participant_path):
            print(f"[ERROR] Participant directory not found: {participant_path}")
            return

        # ===============================================
        # SYNC-ONLY MODE: Skip extraction, go to sync
        # ===============================================
        if self.sync_only:
            self._process_sync_only(participant_path, participant_folder)
            return

        # Create feature directories with descriptive names
        features_path = os.path.join(participant_path, 'features')
        video_features_path = os.path.join(features_path, 'video')  # RENAMED: was openface
        audio_features_path = os.path.join(features_path, 'audio')  # RENAMED: was opensmile
        transcription_path = os.path.join(features_path, 'transcription')  # RENAMED: was whisper

        os.makedirs(video_features_path, exist_ok=True)
        os.makedirs(audio_features_path, exist_ok=True)
        if self.use_whisper:
            os.makedirs(transcription_path, exist_ok=True)

        # Initialize logging
        log_path = os.path.join(features_path, 'extraction_log.txt')
        log_lines = self._initialize_log(participant_folder)
        stats = self._initialize_stats()
        
        # ===============================================
        # VIDEO FEATURE EXTRACTION (TRUE PARALLEL)
        # ===============================================
        self._print_header(f"VIDEO FEATURE EXTRACTION (TRUE PARALLEL - FIXED)")
        log_lines.append("VIDEO FEATURES (OpenFace - ProcessPoolExecutor)")
        log_lines.append("-" * 60)
        
        # Collect all video paths (videos are in 'video' subdirectory)
        video_paths = []
        video_numbers = []
        video_input_dir = os.path.join(participant_path, 'video')
        
        for i in range(1, self.EXPECTED_RECORDINGS + 1):
            video_file = self.VIDEO_PATTERN.format(i)
            video_path = os.path.join(video_input_dir, video_file)
            
            if os.path.exists(video_path):
                video_paths.append(video_path)
                video_numbers.append(i)
            else:
                print(f"[INFO] Video not found: {video_file} (may be optional)")
                log_lines.append(f"Q{i}: VIDEO NOT FOUND - {video_file} (optional)")
                stats['videos_failed'] += 1
        
        # FIXED: Process all videos in TRUE PARALLEL using ProcessPoolExecutor
        if video_paths:
            print(f"\n[INFO] Processing {len(video_paths)} videos in TRUE PARALLEL...")
            print(f"[INFO] Using {self.openface.max_workers} parallel workers")
            print(f"[INFO] Method: ProcessPoolExecutor (TRUE CPU PARALLELISM)\n")
            
            # Use the concurrent method which now uses ProcessPoolExecutor
            results = self.openface.batch_extract_features_concurrent(
                video_paths=video_paths,
                output_base_dir=video_features_path
            )
            
            # FIXED: Process results - CSV files should already have correct names
            # The OpenFace wrapper now names them to match video files exactly
            for result, q_num in zip(results, video_numbers):
                if result['success']:
                    # The CSV should already be named correctly: video_Q01.csv, etc.
                    # But we verify and move if needed
                    original_csv = result['csv_path']
                    if original_csv and os.path.exists(original_csv):
                        # Expected CSV name matches video name
                        expected_csv = os.path.join(
                            video_features_path, 
                            f'video_Q{q_num:02d}.csv'
                        )
                        
                        # Move/rename file if needed
                        if original_csv != expected_csv:
                            try:
                                # Check if file already exists at expected location
                                if os.path.exists(expected_csv):
                                    os.remove(expected_csv)
                                
                                os.rename(original_csv, expected_csv)
                                result['csv_path'] = expected_csv
                                print(f"[INFO] Renamed CSV to match video name: video_Q{q_num:02d}.csv")
                            except Exception as e:
                                print(f"[WARNING] Could not rename {original_csv}: {e}")
                    
                    stats['videos_success'] += 1
                    log_lines.append(
                        f"Q{q_num}: SUCCESS - "
                        f"{'(subsampled) ' if result.get('subsampled', False) else ''}"
                        f"{Path(result['csv_path']).name if result['csv_path'] else 'N/A'}"
                    )
                else:
                    stats['videos_failed'] += 1
                    log_lines.append(f"Q{q_num}: FAILED - {result.get('error', 'Unknown error')}")
        
        log_lines.append("")
        
        # ===============================================
        # AUDIO FEATURE EXTRACTION (Sequential)
        # ===============================================
        self._print_header(f"AUDIO FEATURE EXTRACTION")
        log_lines.append("AUDIO FEATURES")
        log_lines.append("-" * 60)
        
        # Audio files are in 'audio' subdirectory
        audio_input_dir = os.path.join(participant_path, 'audio')
        
        for i in range(1, self.EXPECTED_RECORDINGS + 1):
            audio_file = self.AUDIO_PATTERN.format(i)
            audio_path = os.path.join(audio_input_dir, audio_file)
            
            log_lines.append(f"Q{i}:")
            
            if not os.path.exists(audio_path):
                print(f"[INFO] Audio not found: {audio_file} (may be optional)")
                log_lines.append(f"  Audio file not found: {audio_file} (optional)")
                stats['audios_egemaps_failed'] += 1
                stats['audios_mfcc_frames_failed'] += 1
                stats['audios_mfcc_agg_failed'] += 1
                if self.use_wav2vec:
                    stats['audios_wav2vec_frames_failed'] += 1
                    stats['audios_wav2vec_agg_failed'] += 1
                if self.use_mel_spectrogram:
                    stats['audios_mel_spectrogram_failed'] += 1
                if self.use_whisper:
                    stats['audios_whisper_failed'] += 1
                continue
            
            print(f"\n[Audio Q{i:02d}] Processing: {audio_file}")
            
            # OpenSmile features
            opensmile_results = self.opensmile.extract_all(
                audio_path, 
                audio_features_path
            )
            
            # Update stats for OpenSmile
            if opensmile_results['egemaps']['success']:
                stats['audios_egemaps_success'] += 1
                log_lines.append(f"  eGeMAPS: SUCCESS")
            else:
                stats['audios_egemaps_failed'] += 1
                log_lines.append(f"  eGeMAPS: FAILED")
            
            if opensmile_results['mfcc_frames']['success']:
                stats['audios_mfcc_frames_success'] += 1
                log_lines.append(f"  MFCC (frames): SUCCESS")
            else:
                stats['audios_mfcc_frames_failed'] += 1
                log_lines.append(f"  MFCC (frames): FAILED")
            
            if opensmile_results['mfcc_aggregated']['success']:
                stats['audios_mfcc_agg_success'] += 1
                log_lines.append(f"  MFCC (aggregated): SUCCESS")
            else:
                stats['audios_mfcc_agg_failed'] += 1
                log_lines.append(f"  MFCC (aggregated): FAILED")
            
            # Note: Wav2Vec2 is processed AFTER Whisper to use utterance boundaries
            # This will be done in a separate pass after all transcriptions are complete
            
            # Mel Spectrogram visualization (if enabled)
            if self.use_mel_spectrogram:
                try:
                    # Generate output prefix for Mel spectrogram
                    output_prefix = os.path.join(audio_features_path, f'audio_Q{i:02d}')
                    
                    success, message, png_path = self.mel_spectrogram.extract_features(
                        audio_path,
                        output_prefix
                    )
                    
                    if success:
                        stats['audios_mel_spectrogram_success'] += 1
                        log_lines.append(f"  Mel Spectrogram: SUCCESS - {Path(png_path).name}")
                    else:
                        stats['audios_mel_spectrogram_failed'] += 1
                        log_lines.append(f"  Mel Spectrogram: FAILED - {message}")
                except Exception as e:
                    stats['audios_mel_spectrogram_failed'] += 1
                    log_lines.append(f"  Mel Spectrogram: ERROR - {str(e)}")
            
            # Whisper transcription (if enabled)
            if self.use_whisper and self.whisper:
                whisper_dir = os.path.join(features_path, 'transcription')  # RENAMED: was whisper
                os.makedirs(whisper_dir, exist_ok=True)
                
                try:
                    # Generate output prefix for transcription
                    output_prefix = os.path.join(whisper_dir, f'audio_Q{i:02d}')
                    
                    success, message, txt_path = self.whisper.extract_features(
                        audio_path,
                        output_prefix
                    )
                    
                    if success:
                        stats['audios_whisper_success'] += 1
                        log_lines.append(f"  Whisper transcription: SUCCESS - {message}")
                    else:
                        stats['audios_whisper_failed'] += 1
                        log_lines.append(f"  Whisper transcription: FAILED - {message}")
                except Exception as e:
                    stats['audios_whisper_failed'] += 1
                    log_lines.append(f"  Whisper transcription: ERROR - {str(e)}")
            
            log_lines.append("")
        
# ===============================================
        # FEATURE SYNCHRONIZATION
        # ===============================================
        if self.use_sync and hasattr(self, 'synchronizer') and self.synchronizer:
            self._print_header("FEATURE SYNCHRONIZATION")
            log_lines.append("FEATURE SYNCHRONIZATION")
            log_lines.append("-" * 60)
            
            try:
                sync_stats = self.synchronizer.process_participant(
                    participant_path,
                    beto_extractor=self.beto if hasattr(self, 'beto') and self.beto else None,
                    wav2vec_extractor=self.wav2vec if self.use_wav2vec else None
                )
                
                log_lines.append(f"Synchronized: {sync_stats['success']}/4 recordings")
                log_lines.append(f"Failed: {sync_stats['failed']}/4 recordings")
                print(f"\n[SUCCESS] Synchronized {sync_stats['success']}/4 recordings")
                
            except Exception as e:
                log_lines.append(f"Synchronization FAILED: {str(e)}")
                print(f"[ERROR] Synchronization failed: {e}")
                import traceback
                traceback.print_exc()
            
            log_lines.append("")
        
        # ===============================================
        # FINALIZATION
        # ===============================================
        # Save log and display summary
        self._finalize_log(log_path, log_lines, stats)
        
        # Display completion status
        success_rate = self._calculate_success_rate(stats)
        total_recordings = stats['videos_success']
        
        # Determine status: 3+ complete recordings = COMPLETE (regardless of success_rate)
        if total_recordings >= self.MIN_REQUIRED_RECORDINGS:
            status = "COMPLETE"
        elif total_recordings >= 1 and success_rate >= 0.5:
            status = "PARTIAL"
        else:
            status = "FAILED"
        
        print(f"\n[{status}] Participant: {participant_folder}")
        print(f"[INFO] Recordings processed: {total_recordings}/{self.EXPECTED_RECORDINGS}")
        if total_recordings >= self.MIN_REQUIRED_RECORDINGS:
            print(f"[INFO] Status: Complete (minimum {self.MIN_REQUIRED_RECORDINGS} recordings met)")
        else:
            print(f"[INFO] Success rate: {success_rate:.1%}")
        print("=" * 60)

    def _process_sync_only(self, participant_path, participant_folder):
        """
        Process synchronization only (skip feature extraction).

        This method is called when --sync-only flag is used. It:
        1. Reads existing features (OpenFace, OpenSmile)
        2. Reads existing transcriptions (corrected by user)
        3. Generates BETO embeddings from transcriptions
        4. Generates Wav2Vec2 embeddings (if enabled)
        5. Creates synchronized Excel files

        Args:
            participant_path (str): Full path to participant directory
            participant_folder (str): Participant folder name
        """
        self._print_header(f"SYNC-ONLY MODE: {participant_folder}")

        features_path = os.path.join(participant_path, 'features')

        # Verify features directory exists
        if not os.path.exists(features_path):
            print(f"[ERROR] Features directory not found: {features_path}")
            print("[ERROR] Run extraction first before using --sync-only")
            return

        # Verify required subdirectories
        video_features_path = os.path.join(features_path, 'video')
        audio_features_path = os.path.join(features_path, 'audio')
        transcription_path = os.path.join(features_path, 'transcription')

        missing_dirs = []
        if not os.path.exists(video_features_path):
            missing_dirs.append('video')
        if not os.path.exists(audio_features_path):
            missing_dirs.append('audio')
        if not os.path.exists(transcription_path):
            missing_dirs.append('transcription')

        if missing_dirs:
            print(f"[ERROR] Missing feature directories: {', '.join(missing_dirs)}")
            print("[ERROR] Run extraction first before using --sync-only")
            return

        print(f"[INFO] Features directory: {features_path}")
        print(f"[INFO] BETO extractor: {'Enabled' if self.beto else 'Disabled'}")
        print(f"[INFO] Wav2Vec2 extractor: {'Enabled' if self.use_wav2vec else 'Disabled'}")
        print()

        # Run synchronization
        self._print_header("FEATURE SYNCHRONIZATION")

        try:
            sync_stats = self.synchronizer.process_participant(
                participant_path,
                beto_extractor=self.beto,
                wav2vec_extractor=self.wav2vec if self.use_wav2vec else None
            )

            print(f"\n[SUCCESS] Synchronized {sync_stats['success']}/4 recordings")
            print(f"[INFO] Failed: {sync_stats['failed']}/4 recordings")

            # Log sync-only results
            log_path = os.path.join(features_path, 'sync_only_log.txt')
            log_lines = [
                "SYNC-ONLY PROCESSING LOG",
                "=" * 60,
                f"Participant: {participant_folder}",
                f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"BETO: {'Enabled' if self.beto else 'Disabled'}",
                f"Wav2Vec2: {'Enabled' if self.use_wav2vec else 'Disabled'}",
                "=" * 60,
                "",
                "SYNCHRONIZATION RESULTS",
                "-" * 60,
                f"Synchronized: {sync_stats['success']}/4 recordings",
                f"Failed: {sync_stats['failed']}/4 recordings",
                "",
                "RECORDINGS:",
            ]

            for rec in sync_stats.get('recordings', []):
                status = "SUCCESS" if rec['success'] else "FAILED"
                log_lines.append(f"  Q{rec['recording']:02d}: {status}")

            log_lines.append("")
            log_lines.append("=" * 60)

            with open(log_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(log_lines))

            print(f"[INFO] Log saved: {log_path}")

        except Exception as e:
            print(f"[ERROR] Synchronization failed: {e}")
            import traceback
            traceback.print_exc()

        print("=" * 60)

    def _calculate_success_rate(self, stats):
        """
        Calculate overall success rate for a participant.
        
        Args:
            stats (dict): Processing statistics
            
        Returns:
            float: Success rate between 0.0 and 1.0
        """
        # Calculate based on recordings actually found/processed
        total_attempts = stats['videos_success'] + stats['videos_failed']
        
        if total_attempts == 0:
            return 0.0
        
        # Video success rate
        video_rate = stats['videos_success'] / total_attempts if total_attempts > 0 else 0
        
        # OpenSmile success rate (3 types of features)
        opensmile_success = (
            stats['audios_egemaps_success'] +
            stats['audios_mfcc_frames_success'] +
            stats['audios_mfcc_agg_success']
        )
        opensmile_total = opensmile_success + (
            stats['audios_egemaps_failed'] +
            stats['audios_mfcc_frames_failed'] +
            stats['audios_mfcc_agg_failed']
        )
        opensmile_rate = opensmile_success / opensmile_total if opensmile_total > 0 else 0
        
        # Wav2Vec2 success rate (if enabled)
        if self.use_wav2vec:
            wav2vec_success = (
                stats['audios_wav2vec_frames_success'] +
                stats['audios_wav2vec_agg_success']
            )
            wav2vec_total = wav2vec_success + (
                stats['audios_wav2vec_frames_failed'] +
                stats['audios_wav2vec_agg_failed']
            )
            wav2vec_rate = wav2vec_success / wav2vec_total if wav2vec_total > 0 else 0
            overall_rate = (video_rate + opensmile_rate + wav2vec_rate) / 3
        else:
            overall_rate = (video_rate + opensmile_rate) / 2
        
        return overall_rate
    
    def _initialize_log(self, participant_folder):
        """
        Initialize log file header.
        
        Args:
            participant_folder (str): Participant folder name
            
        Returns:
            list: Initial log lines
        """
        log_lines = []
        log_lines.append("FEATURE EXTRACTION LOG (PARALLEL VERSION - FIXED v3)")
        log_lines.append("=" * 60)
        log_lines.append(f"Participant: {participant_folder}")
        log_lines.append(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        log_lines.append(f"Parallel workers: {self.openface.max_workers}")
        log_lines.append(f"Parallelization: ProcessPoolExecutor (TRUE CPU parallelism)")
        log_lines.append(f"Min required recordings: {self.MIN_REQUIRED_RECORDINGS}")
        log_lines.append(f"Max expected recordings: {self.EXPECTED_RECORDINGS}")
        log_lines.append(f"Wav2Vec2: {'Enabled' if self.use_wav2vec else 'Disabled'}")
        log_lines.append(f"Mel Spectrogram: {'Enabled' if self.use_mel_spectrogram else 'Disabled'}")
        log_lines.append(f"Whisper: {'Enabled' if self.use_whisper else 'Disabled'}")
        log_lines.append("=" * 60)
        log_lines.append("")
        
        return log_lines
    
    def _initialize_stats(self):
        """
        Initialize statistics dictionary.
        
        Returns:
            dict: Empty statistics dictionary with all counters
        """
        return {
            'videos_success': 0,
            'videos_failed': 0,
            'audios_egemaps_success': 0,
            'audios_egemaps_failed': 0,
            'audios_mfcc_frames_success': 0,
            'audios_mfcc_frames_failed': 0,
            'audios_mfcc_agg_success': 0,
            'audios_mfcc_agg_failed': 0,
            'audios_wav2vec_frames_success': 0,
            'audios_wav2vec_frames_failed': 0,
            'audios_wav2vec_agg_success': 0,
            'audios_wav2vec_agg_failed': 0,
            'audios_mel_spectrogram_success': 0,
            'audios_mel_spectrogram_failed': 0,
            'audios_whisper_success': 0,
            'audios_whisper_failed': 0,
            'start_time': datetime.now()
        }
    
    def _finalize_log(self, log_path, log_lines, stats):
        """
        Finalize log file with summary and save to disk.
        
        Args:
            log_path (str): Path to save log file
            log_lines (list): List of log lines
            stats (dict): Processing statistics
        """
        stats['end_time'] = datetime.now()
        duration = (stats['end_time'] - stats['start_time']).total_seconds()
        minutes = int(duration // 60)
        seconds = int(duration % 60)
        
        # Calculate actual recordings found
        total_found = stats['videos_success'] + stats['videos_failed']
        
        # Add summary section
        log_lines.append("=" * 60)
        log_lines.append("PROCESSING SUMMARY")
        log_lines.append("=" * 60)
        log_lines.append("")
        log_lines.append("VIDEO FEATURES (TRUE Parallel Processing - FIXED v3):")
        log_lines.append(f"  Success: {stats['videos_success']}/{total_found}")
        log_lines.append(f"  Failed:  {stats['videos_failed']}/{total_found}")
        log_lines.append(f"  Note: Minimum {self.MIN_REQUIRED_RECORDINGS} required, {self.EXPECTED_RECORDINGS} expected")
        log_lines.append("")
        log_lines.append("AUDIO FEATURES - OpenSmile:")
        log_lines.append(f"  eGeMAPS success:        {stats['audios_egemaps_success']}/{total_found}")
        log_lines.append(f"  eGeMAPS failed:         {stats['audios_egemaps_failed']}/{total_found}")
        log_lines.append(f"  MFCC frames success:    {stats['audios_mfcc_frames_success']}/{total_found}")
        log_lines.append(f"  MFCC frames failed:     {stats['audios_mfcc_frames_failed']}/{total_found}")
        log_lines.append(f"  MFCC aggregated success: {stats['audios_mfcc_agg_success']}/{total_found}")
        log_lines.append(f"  MFCC aggregated failed:  {stats['audios_mfcc_agg_failed']}/{total_found}")
        
        if self.use_wav2vec:
            log_lines.append("")
            log_lines.append("AUDIO FEATURES - Wav2Vec2:")
            log_lines.append(f"  Frames success:     {stats['audios_wav2vec_frames_success']}/{total_found}")
            log_lines.append(f"  Frames failed:      {stats['audios_wav2vec_frames_failed']}/{total_found}")
            log_lines.append(f"  Aggregated success: {stats['audios_wav2vec_agg_success']}/{total_found}")
            log_lines.append(f"  Aggregated failed:  {stats['audios_wav2vec_agg_failed']}/{total_found}")
        
        if self.use_mel_spectrogram:
            log_lines.append("")
            log_lines.append("AUDIO VISUALIZATIONS - Mel Spectrogram:")
            log_lines.append(f"  PNG success: {stats['audios_mel_spectrogram_success']}/{total_found}")
            log_lines.append(f"  PNG failed:  {stats['audios_mel_spectrogram_failed']}/{total_found}")
        
        if self.use_whisper:
            log_lines.append("")
            log_lines.append("AUDIO TRANSCRIPTION - Whisper:")
            log_lines.append(f"  Transcription success: {stats['audios_whisper_success']}/{total_found}")
            log_lines.append(f"  Transcription failed:  {stats['audios_whisper_failed']}/{total_found}")
        
        log_lines.append("")
        log_lines.append(f"Total processing time: {minutes}m {seconds}s")
        log_lines.append(f"Parallel workers used: {self.openface.max_workers}")
        log_lines.append(f"Parallelization method: ProcessPoolExecutor (FIXED)")
        log_lines.append("=" * 60)
        
        # Save log to file
        with open(log_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(log_lines))
        
        print(f"\n[INFO] Log saved: {log_path}")
        print(f"[INFO] Processing time: {minutes}m {seconds}s")
    
    @staticmethod
    def _print_header(text):
        """
        Print a formatted header.
        
        Args:
            text (str): Header text
        """
        print("=" * 60)
        print(text)
        print("=" * 60)


def main():
    """
    Main entry point for the feature extraction script - PARALLEL VERSION (FIXED v3).
    
    Parses command-line arguments and initiates the extraction pipeline.
    Supports both single participant and batch processing modes.
    
    FIXES v3:
    - Accepts participants with 3+ recordings as complete (4th is optional)
    - Uses ProcessPoolExecutor for true parallelism
    - Consistent max_workers default (None = auto)
    - No timeout limit on video processing
    - CSV files named to match video files
    """
    parser = argparse.ArgumentParser(
        description='Extract multimodal features from participant recordings (PARALLEL - FIXED v3)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # PHASE 1: Extract features without synchronization (for manual review)
  python extract_features.py --no-sync

  # PHASE 2: After reviewing transcriptions, run sync-only with embeddings
  python extract_features.py --sync-only --use-wav2vec

  # Process all pending participants (auto parallel workers)
  python extract_features.py

  # Process with 4 parallel workers
  python extract_features.py --max-workers 4

  # Process a specific participant
  python extract_features.py --participant UTB_001_20250101_120000

  # Sync-only mode for specific participant
  python extract_features.py --sync-only --use-wav2vec --participant UTB_001_20250101_120000

  # Enable Wav2Vec2 extraction (requires GPU)
  python extract_features.py --use-wav2vec

  # Enable Mel Spectrogram visualization generation
  python extract_features.py --use-mel-spectrogram

Workflow for manual transcription review:
  1. Run: python extract_features.py --no-sync
  2. Review and correct transcriptions in features/transcription/*.json
  3. Run: python extract_features.py --sync-only --use-wav2vec

Note: Participants with 3+ recordings are considered complete (4th recording is optional)
        """
    )
    
    parser.add_argument(
        '--data-dir',
        default='data',
        help='Root directory containing participant data folders'
    )
    
    parser.add_argument(
        '--openface',
        default=r"C:\IA\OpenFace\FeatureExtraction.exe",
        help='Path to OpenFace FeatureExtraction executable'
    )
    
    parser.add_argument(
        '--participant',
        help='Process a specific participant folder (e.g., UTB_001_20250101_120000)'
    )
    
    parser.add_argument(
        '--use-wav2vec',
        action='store_true',
        help='Enable Wav2Vec2 feature extraction (GPU recommended)'
    )
    
    parser.add_argument(
        '--use-mel-spectrogram',
        action='store_true',
        help='Enable Mel Spectrogram visualization generation'
    )
    
    parser.add_argument(
        '--no-whisper',
        action='store_true',
        help='Disable audio transcription with Whisper (enabled by default)'
    )
    
    parser.add_argument(
        '--whisper-model',
        type=str,
        default='large-v3',
        choices=['tiny', 'base', 'small', 'medium', 'large-v3'],
        help='Whisper model size (default: small)'
    )
    
    parser.add_argument(
        '--no-whisper-timestamps',
        action='store_true',
        help='Disable timestamps in Whisper transcriptions (enabled by default)'
    )
    
    # FIXED: Parallel processing arguments
    parser.add_argument(
        '--max-workers',
        type=int,
        default=None,  # FIXED: None = auto (cpu_count - 1)
        help='Maximum number of parallel workers (default: auto = cpu_count - 1)'
    )
    
    # Synchronization parameters
    parser.add_argument(
        '--no-sync',
        action='store_true',
        help='Disable feature synchronization'
    )

    parser.add_argument(
        '--sync-only',
        action='store_true',
        help='Only run synchronization (skip extraction). Use after manual transcription review.'
    )

    parser.add_argument(
        '--vad-threshold',
        type=float,
        default=0.02,
        help='VAD energy threshold for utterance detection (default: 0.02)'
    )
    
    parser.add_argument(
        '--vad-min-duration',
        type=float,
        default=0.5,
        help='Minimum utterance duration in seconds (default: 0.5)'
    )
    
    parser.add_argument(
        '--vad-min-silence',
        type=float,
        default=0.3,
        help='Minimum silence between utterances in seconds (default: 0.3)'
    )

    
    args = parser.parse_args()
    
    # Initialize feature extractor with TRUE parallel support
    extractor = FeatureExtractor(
        data_dir=args.data_dir,
        openface_path=args.openface,
        use_wav2vec=args.use_wav2vec,
        use_mel_spectrogram=args.use_mel_spectrogram,
        use_whisper=not args.no_whisper,  # CHANGED: inverted logic
        whisper_model=args.whisper_model,
        whisper_timestamps=not args.no_whisper_timestamps,  # CHANGED: inverted logic
        max_workers=args.max_workers,
        use_sync=not args.no_sync or args.sync_only,  # Enable sync if sync_only
        sync_only=args.sync_only,  # NEW: sync-only mode
        vad_threshold=args.vad_threshold,
        vad_min_duration=args.vad_min_duration,
        vad_min_silence=args.vad_min_silence
    )
    
    # Process participant(s)
    if args.participant:
        # Single participant mode
        print(f"[INFO] Processing single participant: {args.participant}")
        extractor.process_participant(args.participant)
    else:
        # Batch processing mode
        extractor.process_all_pending()


if __name__ == "__main__":
    main()