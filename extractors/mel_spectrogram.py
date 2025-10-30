"""
Mel Spectrogram Visualizer for Multimodal Assessment System.

This module provides functionality to generate Mel spectrogram visualizations
from audio recordings. Mel spectrograms are visual representations of the 
frequency content of audio signals, which are useful for audio analysis.

The extractor:
    1. Loads audio files and resamples if necessary
    2. Generates Mel spectrogram representations
    3. Saves visualization as PNG (waveform + spectrogram heatmap)

Note: Only PNG visualization is generated. For numeric features, use the
existing MFCC extraction in OpenSmile.

Author: Jeison Jimenez
Date: October 2025
"""

import os
import numpy as np
import librosa
import librosa.display
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path


class MelSpectrogramExtractor:
    """
    Extractor for Mel spectrogram visualizations from audio recordings.
    
    This class generates Mel spectrogram visualizations (PNG images) that 
    represent the power spectrum of audio signals using the Mel scale 
    (a perceptual scale that better matches human auditory perception).
    
    Note: This extractor only generates PNG visualizations. Numeric features
    are already extracted by OpenSmile's MFCC extraction.
    
    Attributes:
        sr (int): Target sampling rate for audio processing
        n_mels (int): Number of Mel frequency bins
        n_fft (int): FFT window size
        hop_length (int): Number of samples between successive frames
        fmin (float): Minimum frequency in Hz
        fmax (float): Maximum frequency in Hz
    """
    
    def __init__(self,
                 sr=16000,
                 n_mels=128,
                 n_fft=2048,
                 hop_length=512,
                 fmin=80.0,
                 fmax=8000.0):
        """
        Initialize the Mel spectrogram extractor.
        
        Args:
            sr (int): Target sampling rate (default: 16000 Hz)
            n_mels (int): Number of Mel bands (default: 128)
            n_fft (int): FFT window size (default: 2048)
            hop_length (int): Hop length between frames (default: 512)
            fmin (float): Minimum frequency (default: 80.0 Hz)
            fmax (float): Maximum frequency (default: 8000.0 Hz)
        """
        self.sr = sr
        self.n_mels = n_mels
        self.n_fft = n_fft
        self.hop_length = hop_length
        self.fmin = fmin
        self.fmax = fmax
        
        print(f"[INFO] Mel Spectrogram Visualizer initialized")
        print(f"       - Output: PNG visualizations only")
        print(f"       - Sampling rate: {sr} Hz")
        print(f"       - Mel bands: {n_mels}")
        print(f"       - FFT size: {n_fft}")
        print(f"       - Hop length: {hop_length}")
        print(f"       - Frequency range: {fmin}-{fmax} Hz")
    
    def extract_features(self, audio_path, output_prefix):
        """
        Extract Mel spectrogram visualization from an audio file.
        
        Generates only visualization output:
        - Visualization (PNG): Mel spectrogram heatmap with waveform
        
        Args:
            audio_path (str): Path to input audio file
            output_prefix (str): Prefix for output files (without extension)
            
        Returns:
            tuple: (success: bool, message: str, output_path: str)
                - success: True if extraction succeeded
                - message: Status or error message
                - output_path: Path to generated PNG file
        """
        try:
            # Validate input file
            if not os.path.exists(audio_path):
                return False, f"Audio file not found: {audio_path}", ""
            
            # Load audio file
            try:
                y, sr_orig = librosa.load(audio_path, sr=self.sr, mono=True)
            except Exception as e:
                return False, f"Failed to load audio: {str(e)}", ""
            
            # Check if audio is valid
            if len(y) == 0:
                return False, "Audio file is empty", ""
            
            # Generate Mel spectrogram
            mel_spec = librosa.feature.melspectrogram(
                y=y,
                sr=self.sr,
                n_mels=self.n_mels,
                n_fft=self.n_fft,
                hop_length=self.hop_length,
                fmin=self.fmin,
                fmax=self.fmax
            )
            
            # Convert to log scale (dB)
            mel_spec_db = librosa.power_to_db(mel_spec, ref=np.max)
            
            # Prepare output path
            png_path = f"{output_prefix}_mel_spectrogram.png"
            
            # Save visualization
            self._save_visualization(mel_spec_db, y, png_path)
            
            return True, "Mel spectrogram visualization generated successfully", png_path
            
        except Exception as e:
            error_msg = f"Unexpected error during Mel spectrogram generation: {str(e)}"
            return False, error_msg, ""
    
    def _save_visualization(self, mel_spec_db, audio_signal, output_path):
        """
        Save Mel spectrogram visualization as PNG image.
        
        Creates a publication-quality heatmap of the Mel spectrogram
        with proper axis labels and colorbar.
        
        Args:
            mel_spec_db (np.ndarray): Mel spectrogram in dB scale
            audio_signal (np.ndarray): Original audio signal (not used, kept for compatibility)
            output_path (str): Path to output PNG file
        """
        # Create figure with single subplot for Mel spectrogram only
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # Plot Mel spectrogram
        img = librosa.display.specshow(
            mel_spec_db,
            sr=self.sr,
            hop_length=self.hop_length,
            x_axis='time',
            y_axis='mel',
            fmin=self.fmin,
            fmax=self.fmax,
            ax=ax,
            cmap='viridis'
        )
        
        ax.set_title('Mel Spectrogram')
        ax.set_ylabel('Frequency (Hz)')
        ax.set_xlabel('Time (s)')
        
        # Add colorbar
        cbar = fig.colorbar(img, ax=ax, format='%+2.0f dB')
        cbar.set_label('Power (dB)')
        
        # Adjust layout and save
        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()
    
    def extract_batch(self, audio_files, output_dir):
        """
        Extract Mel spectrogram visualizations from multiple audio files.
        
        Args:
            audio_files (list): List of audio file paths
            output_dir (str): Directory to save output PNG files
            
        Returns:
            dict: Results dictionary with success/failure counts
        """
        # Create output directory if needed
        os.makedirs(output_dir, exist_ok=True)
        
        results = {
            'success': 0,
            'failed': 0,
            'details': []
        }
        
        for audio_file in audio_files:
            # Generate output prefix
            basename = os.path.splitext(os.path.basename(audio_file))[0]
            output_prefix = os.path.join(output_dir, basename)
            
            # Extract features
            success, message, output_path = self.extract_features(audio_file, output_prefix)
            
            # Update results
            if success:
                results['success'] += 1
            else:
                results['failed'] += 1
            
            results['details'].append({
                'file': audio_file,
                'success': success,
                'message': message,
                'output': output_path
            })
        
        return results


def test_extractor():
    """
    Test function to demonstrate extractor usage.
    
    This function can be used to verify that the extractor
    is working correctly with a sample audio file.
    """
    print("=" * 60)
    print("MEL SPECTROGRAM VISUALIZER - TEST MODE")
    print("=" * 60)
    
    # Initialize extractor
    extractor = MelSpectrogramExtractor()
    
    print("\n[INFO] Extractor initialized successfully")
    print("[INFO] Ready to generate visualizations from audio files")
    print("\nUsage example:")
    print("  success, msg, png_path = extractor.extract_features(")
    print("      audio_path='path/to/audio.wav',")
    print("      output_prefix='path/to/output'")
    print("  )")
    print("\nOutput: PNG file with waveform and Mel spectrogram")
    print("=" * 60)


if __name__ == "__main__":
    test_extractor()