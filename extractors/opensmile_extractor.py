"""
OpenSMILE Feature Extractor Module.

This module provides a comprehensive feature extraction system using OpenSMILE.
It extracts eGeMAPSv02 (88 features) and MFCCs in both frame-level and
aggregated formats, optimized for depression and anxiety analysis.

Classes:
    OpenSmileExtractor: Main class for audio feature extraction.

Example:
    >>> extractor = OpenSmileExtractor()
    >>> results = extractor.extract_all('audio.wav', 'output_dir')
"""

import logging
import os
from typing import Dict, List, Optional, Tuple

import numpy as np
import opensmile
import pandas as pd


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)


class OpenSmileExtractor:
    """
    Complete feature extractor using OpenSMILE.
    
    This class extracts three types of features:
    1. eGeMAPSv02: 88 aggregated features (includes 4 MFCCs + pitch + 
       jitter + shimmer + HNR)
    2. MFCC frames: 14 MFCCs frame-by-frame (for OpenFace synchronization)
    3. MFCC aggregated: 14 MFCCs with statistics (for eGeMAPSv02 fusion)
    
    Optimized for depression and anxiety analysis.
    
    Attributes:
        smile_egemaps: OpenSMILE extractor for eGeMAPSv02 features.
        smile_mfcc_lld: OpenSMILE extractor for frame-level MFCCs.
    """
    
    DEFAULT_FRAME_RATE = 0.01  # 10ms per frame
    MFCC_COUNT = 14
    EGEMAPS_FEATURE_COUNT = 88
    
    def __init__(self) -> None:
        """Initialize OpenSMILE extractors."""
        # eGeMAPSv02 - Aggregated (88 features, 1 row)
        self.smile_egemaps = opensmile.Smile(
            feature_set=opensmile.FeatureSet.eGeMAPSv02,
            feature_level=opensmile.FeatureLevel.Functionals
        )
        
        # eGeMAPSv02 - LLDs frame-by-frame (NEW for synchronization)
        self.smile_egemaps_lld = opensmile.Smile(
            feature_set=opensmile.FeatureSet.eGeMAPSv02,
            feature_level=opensmile.FeatureLevel.LowLevelDescriptors
        )
        
        # ComParE for MFCCs frame-by-frame
        self.smile_mfcc_lld = opensmile.Smile(
            feature_set=opensmile.FeatureSet.ComParE_2016,
            feature_level=opensmile.FeatureLevel.LowLevelDescriptors
        )
        
        logger.info("OpenSMILE Extractor initialized")
        logger.info("  eGeMAPSv02: 88 features (pitch, jitter, shimmer, "
                   "HNR, 4 MFCCs)")
        logger.info("  ComParE MFCCs: 14 coefficients (frames + aggregated)")
        
    
    def extract_egemaps(
        self,
        audio_path: str,
        output_path: str
    ) -> Dict[str, Optional[object]]:
        """
        Extract eGeMAPSv02 features (88 aggregated features).
        
        Includes critical features for depression/anxiety analysis:
        - Pitch (F0): mean, std, range, percentiles
        - Jitter and Shimmer: vocal variability
        - HNR: voice quality
        - Formants: articulation
        - MFCCs 1-4: timbre
        - Loudness: energy
        
        Args:
            audio_path: Path to audio file.
            output_path: Path to save CSV output.
            
        Returns:
            Dictionary containing:
                - success (bool): Whether extraction succeeded
                - csv_path (str): Path to output CSV
                - n_features (int): Number of extracted features
                - error (str): Error message if failed
        """
        if not os.path.exists(audio_path):
            return self._create_error_result(
                f"Audio file not found: {audio_path}"
            )
        
        logger.info(f"Processing eGeMAPSv02: {os.path.basename(audio_path)}")
        
        try:
            features = self.smile_egemaps.process_file(audio_path)
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            features.to_csv(output_path, index=False)
            
            n_features = len(features.columns)
            logger.info(f"eGeMAPSv02 completed: 1 row x {n_features} features")
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_features': n_features,
                'error': None
            }
            
        except Exception as e:
            return self._create_error_result(
                f"Error processing audio: {str(e)}"
            )
    

    def extract_egemaps_llds(
        self,
        audio_path: str,
        output_path: str
    ) -> Dict[str, Optional[object]]:
        """
        Extract eGeMAPSv02 Low-Level Descriptors (frame-by-frame).
        
        This extracts frame-by-frame features for temporal synchronization.
        Includes all base features from eGeMAPSv02 before aggregation:
        - F0 (pitch)
        - Loudness
        - Spectral features
        - Voice quality (jitter, shimmer, HNR)
        
        Args:
            audio_path: Path to audio file.
            output_path: Path to save CSV output.
            
        Returns:
            Dictionary containing:
                - success (bool): Whether extraction succeeded
                - csv_path (str): Path to output CSV
                - n_frames (int): Number of frames
                - n_features (int): Number of LLD features
                - error (str): Error message if failed
        """
        if not os.path.exists(audio_path):
            return self._create_error_result(
                f"Audio file not found: {audio_path}",
                include_frames=True
            )
        
        logger.info(
            f"Processing eGeMAPSv02 LLDs (frames): {os.path.basename(audio_path)}"
        )
        
        try:
            # Extract LLDs
            features = self.smile_egemaps_lld.process_file(audio_path)
            
            # Get or create timestamp column
            timestamp_col = self._get_or_create_timestamp(features)
            
            # Get all feature columns (exclude metadata if any)
            feature_cols = [col for col in features.columns if col != timestamp_col]
            
            # Reorder: timestamp first, then features
            selected_cols = [timestamp_col] + feature_cols
            egemaps_features = features[selected_cols].copy()
            
            # Rename timestamp column for consistency
            egemaps_features.rename(columns={timestamp_col: 'frameTime'}, inplace=True)
            
            # Save to CSV
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            egemaps_features.to_csv(output_path, sep=';', index=False)
            
            n_frames = len(egemaps_features)
            n_features = len(feature_cols)
            
            logger.info(
                f"eGeMAPSv02 LLDs completed: {n_frames} frames x "
                f"{n_features} features"
            )
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_frames': n_frames,
                'n_features': n_features,
                'error': None
            }
            
        except Exception as e:
            return self._create_error_result(
                f"Error processing audio: {str(e)}",
                include_frames=True
            )

    def extract_mfcc_frames(
        self,
        audio_path: str,
        output_path: str
    ) -> Dict[str, Optional[object]]:
        """
        Extract frame-by-frame MFCCs (14 coefficients).
        
        For temporal synchronization with OpenFace.
        
        Args:
            audio_path: Path to audio file.
            output_path: Path to save CSV output.
            
        Returns:
            Dictionary containing:
                - success (bool): Whether extraction succeeded
                - csv_path (str): Path to output CSV
                - n_frames (int): Number of frames
                - n_features (int): Number of MFCC coefficients
                - error (str): Error message if failed
        """
        if not os.path.exists(audio_path):
            return self._create_error_result(
                f"Audio file not found: {audio_path}",
                include_frames=True
            )
        
        logger.info(
            f"Processing MFCCs (frames): {os.path.basename(audio_path)}"
        )
        
        try:
            features = self.smile_mfcc_lld.process_file(audio_path)
            
            mfcc_cols = [
                col for col in features.columns 
                if 'mfcc' in col.lower()
            ]
            
            timestamp_col = self._get_or_create_timestamp(features)
            selected_cols = [timestamp_col] + mfcc_cols
            
            mfcc_features = features[selected_cols].copy()
            mfcc_features.columns = ['timestamp'] + [
                f'mfcc_{i}' for i in range(len(mfcc_cols))
            ]
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            mfcc_features.to_csv(output_path, index=False)
            
            n_frames = len(mfcc_features)
            n_features = len(mfcc_cols)
            
            logger.info(
                f"MFCCs (frames) completed: {n_frames} frames x "
                f"{n_features} MFCCs"
            )
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_frames': n_frames,
                'n_features': n_features,
                'error': None
            }
            
        except Exception as e:
            return self._create_error_result(
                f"Error processing audio: {str(e)}",
                include_frames=True
            )
    
    def extract_mfcc_aggregated(
        self,
        audio_path: str,
        output_path: str
    ) -> Dict[str, Optional[object]]:
        """
        Extract aggregated MFCCs (statistics of 14 MFCCs).
        
        Computes statistics over frame-by-frame MFCCs:
        mean, std, min, max, range, percentiles, skewness, kurtosis, etc.
        
        For fusion with eGeMAPSv02 (both are single vectors).
        
        Args:
            audio_path: Path to audio file.
            output_path: Path to save CSV output.
            
        Returns:
            Dictionary containing:
                - success (bool): Whether extraction succeeded
                - csv_path (str): Path to output CSV
                - n_features (int): Number of aggregated features
                - error (str): Error message if failed
        """
        if not os.path.exists(audio_path):
            return self._create_error_result(
                f"Audio file not found: {audio_path}"
            )
        
        logger.info(
            f"Processing MFCCs (aggregated): {os.path.basename(audio_path)}"
        )
        
        try:
            features = self.smile_mfcc_lld.process_file(audio_path)
            
            mfcc_cols = [
                col for col in features.columns 
                if 'mfcc' in col.lower()
            ]
            mfcc_data = features[mfcc_cols].values
            
            aggregated = self._compute_statistics(mfcc_data, mfcc_cols)
            df_aggregated = pd.DataFrame([aggregated])
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            df_aggregated.to_csv(output_path, index=False)
            
            n_features = len(aggregated)
            logger.info(
                f"MFCCs (aggregated) completed: 1 row x {n_features} features"
            )
            
            return {
                'success': True,
                'csv_path': output_path,
                'n_features': n_features,
                'error': None
            }
            
        except Exception as e:
            return self._create_error_result(
                f"Error processing audio: {str(e)}"
            )
    
    def extract_all(
        self,
        audio_path: str,
        output_dir: str
    ) -> Dict[str, Dict[str, Optional[object]]]:
        """
        Extract all features at once: eGeMAPSv02 + MFCCs (frames + aggregated).
        
        Generates 3 CSV files:
        1. eGeMAPSv02: 88 aggregated features
        2. MFCC frames: N frames x 14 MFCCs
        3. MFCC aggregated: 1 row x ~182 features (14 MFCCs x 13 statistics)
        
        Args:
            audio_path: Path to audio file.
            output_dir: Directory to save CSV outputs.
            
        Returns:
            Dictionary with results from all three extractions:
                - egemaps: eGeMAPSv02 extraction results
                - mfcc_frames: Frame-level MFCC results
                - mfcc_aggregated: Aggregated MFCC results
        """
        audio_name = os.path.splitext(os.path.basename(audio_path))[0]
        
        egemaps_path = os.path.join(output_dir, f"{audio_name}_egemaps.csv")
        mfcc_frames_path = os.path.join(
            output_dir, f"{audio_name}_mfcc_frames.csv"
        )
        mfcc_agg_path = os.path.join(
            output_dir, f"{audio_name}_mfcc_aggregated.csv"
        )
        
        logger.info(f"Processing audio file: {audio_name}")
        
        # NEW: eGeMAPS LLDs path
        egemaps_llds_path = os.path.join(
            output_dir, f"{audio_name}_eGeMAPS_LLDs.csv"
        )
        
        results = {
            'egemaps': self.extract_egemaps(audio_path, egemaps_path),
            'egemaps_llds': self.extract_egemaps_llds(audio_path, egemaps_llds_path),  # NEW
            'mfcc_frames': self.extract_mfcc_frames(
                audio_path, mfcc_frames_path
            ),
            'mfcc_aggregated': self.extract_mfcc_aggregated(
                audio_path, mfcc_agg_path
            )
        }
        
        success_count = sum(1 for r in results.values() if r['success'])
        logger.info(
            f"Extraction completed: {success_count}/4 successful extractions"  # Changed from 3 to 4
        )
        
        return results
    
    def _get_or_create_timestamp(
        self,
        features: pd.DataFrame
    ) -> str:
        """
        Get existing timestamp column or create one.
        
        Args:
            features: DataFrame containing audio features.
            
        Returns:
            Name of timestamp column.
        """
        if 'frameTime' in features.columns:
            return 'frameTime'
        elif 'start' in features.columns:
            return 'start'
        else:
            features['timestamp'] = (
                np.arange(len(features)) * self.DEFAULT_FRAME_RATE
            )
            return 'timestamp'
    
    def _compute_statistics(
        self,
        features_matrix: np.ndarray,
        feature_names: List[str]
    ) -> Dict[str, float]:
        """
        Compute aggregated statistics for each feature.
        
        Applies the same functionals that eGeMAPSv02 uses internally.
        
        Args:
            features_matrix: Array of shape (n_frames, n_features).
            feature_names: List of feature names.
            
        Returns:
            Dictionary with statistics for each feature.
        """
        aggregated = {}
        
        for i, feature_name in enumerate(feature_names):
            coef = features_matrix[:, i]
            clean_name = feature_name.replace('_sma3', '').replace('_sma', '')
            
            # Basic statistics
            aggregated[f'{clean_name}_mean'] = np.mean(coef)
            aggregated[f'{clean_name}_std'] = np.std(coef)
            aggregated[f'{clean_name}_min'] = np.min(coef)
            aggregated[f'{clean_name}_max'] = np.max(coef)
            aggregated[f'{clean_name}_range'] = np.max(coef) - np.min(coef)
            
            # Percentiles
            aggregated[f'{clean_name}_median'] = np.median(coef)
            aggregated[f'{clean_name}_q25'] = np.percentile(coef, 25)
            aggregated[f'{clean_name}_q75'] = np.percentile(coef, 75)
            aggregated[f'{clean_name}_iqr'] = (
                np.percentile(coef, 75) - np.percentile(coef, 25)
            )
            
            # Higher order moments
            aggregated[f'{clean_name}_skewness'] = pd.Series(coef).skew()
            aggregated[f'{clean_name}_kurtosis'] = pd.Series(coef).kurtosis()
            
            # Temporal information (position of max/min)
            aggregated[f'{clean_name}_max_pos'] = np.argmax(coef) / len(coef)
            aggregated[f'{clean_name}_min_pos'] = np.argmin(coef) / len(coef)
            
            # Coefficient of variation
            mean_val = np.mean(coef)
            if mean_val != 0:
                aggregated[f'{clean_name}_coeffvar'] = (
                    np.std(coef) / np.abs(mean_val)
                )
            else:
                aggregated[f'{clean_name}_coeffvar'] = 0.0
        
        return aggregated
    
    @staticmethod
    def _create_error_result(
        error_message: str,
        include_frames: bool = False
    ) -> Dict[str, Optional[object]]:
        """
        Create a standardized error result dictionary.
        
        Args:
            error_message: Description of the error.
            include_frames: Whether to include n_frames key.
            
        Returns:
            Dictionary with error information.
        """
        result = {
            'success': False,
            'csv_path': None,
            'n_features': 0,
            'error': error_message
        }
        
        if include_frames:
            result['n_frames'] = 0
        
        return result


def main() -> None:
    """
    Main function for testing the extractor.
    
    This function demonstrates basic usage of the OpenSmileExtractor class.
    Modify the audio path to test with your own audio files.
    """
    extractor = OpenSmileExtractor()
    
    # Update these paths for testing
    test_audio = r"C:\path\to\your\audio\test.wav"
    test_output = r"C:\temp\opensmile_test"
    
    if not os.path.exists(test_audio):
        logger.warning(f"Test audio file not found: {test_audio}")
        logger.info("Please update the path in the code to test")
        return
    
    results = extractor.extract_all(test_audio, test_output)
    
    logger.info("=" * 50)
    logger.info("EXTRACTION SUMMARY")
    logger.info("=" * 50)
    
    # eGeMAPSv02 results
    if results['egemaps']['success']:
        logger.info("eGeMAPSv02 extraction successful")
        logger.info(f"  File: {results['egemaps']['csv_path']}")
        logger.info(f"  Features: {results['egemaps']['n_features']}")
    else:
        logger.error(f"eGeMAPSv02 failed: {results['egemaps']['error']}")
    
    # MFCC frames results
    if results['mfcc_frames']['success']:
        logger.info("MFCC (frames) extraction successful")
        logger.info(f"  File: {results['mfcc_frames']['csv_path']}")
        logger.info(f"  Frames: {results['mfcc_frames']['n_frames']}")
        logger.info(f"  MFCCs: {results['mfcc_frames']['n_features']}")
    else:
        logger.error(
            f"MFCC frames failed: {results['mfcc_frames']['error']}"
        )
    
    # MFCC aggregated results
    if results['mfcc_aggregated']['success']:
        logger.info("MFCC (aggregated) extraction successful")
        logger.info(f"  File: {results['mfcc_aggregated']['csv_path']}")
        logger.info(f"  Features: {results['mfcc_aggregated']['n_features']}")
    else:
        logger.error(
            f"MFCC aggregated failed: {results['mfcc_aggregated']['error']}"
        )


if __name__ == "__main__":
    main()