"""
Whisper Transcription Extractor for Audio Analysis Pipeline.

This module provides a wrapper for faster-whisper to transcribe audio recordings
to text. It's optimized for Spanish language transcription and integrates seamlessly
with the existing feature extraction pipeline.

Key Features:
    - Uses faster-whisper for efficient transcription
    - Automatic GPU/CPU detection
    - Multiple model sizes support (tiny to large)
    - Optional timestamp generation
    - Spanish language optimization
    - Robust error handling
    - Multiple download strategies for Hugging Face models

Author: Jeison Jimenez
Date: October 2025
Updated: October 2025 - Added authentication handling for HF models
"""

import os
import json
from pathlib import Path
from datetime import datetime
import warnings

# Suppress FP16 warnings if running on CPU
warnings.filterwarnings('ignore', message='FP16 is not supported on CPU')


class WhisperExtractor:
    """
    Audio transcription extractor using faster-whisper.
    
    This class provides an interface for transcribing audio files to text using
    OpenAI's Whisper model via the faster-whisper implementation. It's optimized
    for Spanish language and provides options for timestamps and metadata.
    
    Attributes:
        model_size (str): Size of the Whisper model (tiny, base, small, medium, large)
        device (str): Computing device ('cuda' or 'cpu')
        compute_type (str): Computation precision ('float16' for GPU, 'int8' for CPU)
        model: Loaded Whisper model instance
        with_timestamps (bool): Whether to include timestamps in output
    """
    
    # Available model sizes with their characteristics
    MODEL_SIZES = {
        'tiny': {'params': '39M', 'vram': '~1GB', 'speed': 'fastest'},
        'base': {'params': '74M', 'vram': '~1GB', 'speed': 'very fast'},
        'small': {'params': '244M', 'vram': '~2GB', 'speed': 'fast'},
        'medium': {'params': '769M', 'vram': '~5GB', 'speed': 'moderate'},
        'large-v3': {'params': '1550M', 'vram': '~10GB', 'speed': 'slow'}
    }
    
    def __init__(self, 
                 model_size='small',
                 device='auto',
                 with_timestamps=False,
                 language='es',
                 hf_token=None):
        """
        Initialize the Whisper transcription extractor.
        
        Args:
            model_size (str): Whisper model size ('tiny', 'base', 'small', 'medium', 'large-v3')
            device (str): Computing device ('auto', 'cuda', or 'cpu')
            with_timestamps (bool): Whether to generate timestamps for segments
            language (str): Language code for transcription (default: 'es' for Spanish)
            hf_token (str): Hugging Face token for authentication (optional)
        """
        self.model_size = model_size
        self.with_timestamps = with_timestamps
        self.language = language
        self.hf_token = hf_token or os.getenv('HF_TOKEN')
        
        # Validate model size
        if model_size not in self.MODEL_SIZES:
            print(f"[WARNING] Invalid model size '{model_size}'. Using 'small' instead.")
            self.model_size = 'small'
        
        # Determine device and compute type
        self.device, self.compute_type = self._setup_device(device)
        
        # Load model
        self.model = self._load_model()
        
        # Load BETO for text embeddings
        self.beto_tokenizer = None
        self.beto_model = None
        self._load_beto()
        
        print(f"[INFO] WhisperExtractor initialized:")
        print(f"       Model: {self.model_size}")
        print(f"       Device: {self.device}")
        print(f"       Compute type: {self.compute_type}")
        print(f"       Language: {self.language}")
        print(f"       Timestamps: {'Enabled' if self.with_timestamps else 'Disabled'}")
    
    def _setup_device(self, device):
        """
        Determine the computing device and precision type.
        
        Args:
            device (str): Requested device ('auto', 'cuda', or 'cpu')
            
        Returns:
            tuple: (device_name, compute_type)
        """
        if device == 'auto':
            try:
                import torch
                if torch.cuda.is_available():
                    return 'cuda', 'float16'
                else:
                    return 'cpu', 'int8'
            except ImportError:
                print("[INFO] PyTorch not found, using CPU")
                return 'cpu', 'int8'
        elif device == 'cuda':
            try:
                import torch
                if torch.cuda.is_available():
                    return 'cuda', 'float16'
                else:
                    print("[WARNING] CUDA requested but not available, falling back to CPU")
                    return 'cpu', 'int8'
            except ImportError:
                print("[WARNING] PyTorch not found, falling back to CPU")
                return 'cpu', 'int8'
        else:
            return 'cpu', 'int8'
    
    def _load_model(self):
        """
        Load the faster-whisper model with multiple fallback strategies.
        
        Returns:
            WhisperModel: Loaded model instance
            
        Raises:
            ImportError: If faster-whisper is not installed
            Exception: If model loading fails
        """
        try:
            from faster_whisper import WhisperModel
            
            print(f"[INFO] Loading Whisper model '{self.model_size}'...")
            print(f"[INFO] First time may take a few minutes to download model...")
            
            last_error = None
            
            # Strategy 1: Try with explicit cache directory and token if available
            try:
                print(f"[INFO] Attempting to load model (strategy 1: with cache dir)...")
                cache_dir = os.path.expanduser('~/.cache/huggingface/hub')
                os.makedirs(cache_dir, exist_ok=True)
                
                kwargs = {
                    'device': self.device,
                    'compute_type': self.compute_type,
                    'download_root': cache_dir,
                    'local_files_only': False
                }
                
                model = WhisperModel(self.model_size, **kwargs)
                print(f"[INFO] Model loaded successfully!")
                return model
            except Exception as e:
                last_error = e
                error_str = str(e)
                if '401' in error_str or 'Unauthorized' in error_str:
                    print(f"[WARNING] Authentication required for model download")
                else:
                    print(f"[WARNING] Strategy 1 failed: {error_str[:150]}...")
            
            # Strategy 2: Try loading from cache only
            try:
                print(f"[INFO] Attempting to load from cache (strategy 2)...")
                model = WhisperModel(
                    self.model_size,
                    device=self.device,
                    compute_type=self.compute_type,
                    local_files_only=True
                )
                print(f"[INFO] Model loaded from cache!")
                return model
            except Exception as e:
                last_error = e
                print(f"[WARNING] Strategy 2 failed: Model not in cache")
            
            # Strategy 3: Try manual download with huggingface_hub
            try:
                print(f"[INFO] Attempting manual download (strategy 3: using huggingface_hub)...")
                from huggingface_hub import snapshot_download
                
                repo_id = f"Systran/faster-whisper-{self.model_size}"
                cache_dir = os.path.expanduser('~/.cache/huggingface/hub')
                
                download_kwargs = {
                    'repo_id': repo_id,
                    'cache_dir': cache_dir,
                    'local_files_only': False
                }
                
                # Add token if available
                if self.hf_token:
                    download_kwargs['token'] = self.hf_token
                    print(f"[INFO] Using provided HF token for authentication")
                else:
                    download_kwargs['token'] = False
                
                print(f"[INFO] Downloading {repo_id}...")
                model_path = snapshot_download(**download_kwargs)
                
                model = WhisperModel(
                    model_path,
                    device=self.device,
                    compute_type=self.compute_type
                )
                print(f"[INFO] Model loaded successfully after manual download!")
                return model
            except Exception as e:
                last_error = e
                error_str = str(e)
                if '401' in error_str or 'Unauthorized' in error_str:
                    print(f"[WARNING] Authentication required: {error_str[:100]}...")
                else:
                    print(f"[WARNING] Strategy 3 failed: {error_str[:150]}...")
            
            # If all strategies failed, raise detailed error
            raise Exception(f"All loading strategies failed. Last error: {last_error}")
            
        except ImportError as e:
            error_str = str(e)
            if 'faster_whisper' in error_str:
                raise ImportError(
                    "faster-whisper not installed. Install with:\n"
                    "  pip install faster-whisper\n"
                )
            elif 'huggingface_hub' in error_str:
                raise ImportError(
                    "huggingface_hub not installed. Install with:\n"
                    "  pip install huggingface_hub\n"
                )
            else:
                raise
        except Exception as e:
            # Provide helpful error message with solutions
            error_msg = f"\n{'='*70}\n"
            error_msg += f"Failed to load Whisper model '{self.model_size}'\n"
            error_msg += f"{'='*70}\n\n"
            error_msg += f"Error: {str(e)}\n\n"
            error_msg += "POSSIBLE SOLUTIONS:\n"
            error_msg += "─" * 70 + "\n\n"
            error_msg += "1. Login to Hugging Face CLI (RECOMMENDED):\n"
            error_msg += "   pip install -U huggingface_hub\n"
            error_msg += "   huggingface-cli login\n"
            error_msg += "   # Get your token from: https://huggingface.co/settings/tokens\n"
            error_msg += "   # Create a token with 'read' permissions\n\n"
            error_msg += "2. Use HF token as environment variable:\n"
            error_msg += "   export HF_TOKEN=your_token_here\n"
            error_msg += "   # Then run your script again\n\n"
            error_msg += "3. Or pass token directly:\n"
            error_msg += "   extractor = WhisperExtractor(hf_token='your_token_here')\n\n"
            error_msg += "4. Try a smaller model (may have less restrictions):\n"
            error_msg += "   model_size='tiny' or 'base'\n\n"
            error_msg += "5. Alternative: Use OpenAI's whisper (no HF auth needed):\n"
            error_msg += "   pip uninstall faster-whisper\n"
            error_msg += "   pip install openai-whisper\n"
            error_msg += "   # Note: slower but simpler to use\n\n"
            error_msg += "─" * 70 + "\n"
            raise Exception(error_msg)
    
    def transcribe(self, audio_path, output_dir=None):
        """
        Transcribe an audio file to text.
        
        Args:
            audio_path (str): Path to the audio file
            output_dir (str): Directory to save transcription files (optional)
            
        Returns:
            dict: Results dictionary containing:
                - 'success' (bool): Whether transcription succeeded
                - 'text' (str): Full transcription text
                - 'segments' (list): Segment details if with_timestamps=True
                - 'language' (str): Detected/forced language
                - 'duration' (float): Audio duration in seconds
                - 'processing_time' (float): Time taken to transcribe
                - 'txt_path' (str): Path to saved TXT file
                - 'json_path' (str): Path to saved JSON file (if with_timestamps)
                - 'error' (str): Error message if failed
        """
        if not os.path.exists(audio_path):
            return {
                'success': False,
                'error': f"Audio file not found: {audio_path}"
            }
        
        try:
            start_time = datetime.now()
            
            print(f"[INFO] Transcribing: {Path(audio_path).name}")
            
            # Transcribe with faster-whisper
            segments, info = self.model.transcribe(
                audio_path,
                language=self.language,
                beam_size=5,
                vad_filter=True,  # Voice Activity Detection for better accuracy
                vad_parameters=dict(min_silence_duration_ms=500)
            )
            
            # Collect segments
            full_text = []
            segment_list = []
            
            for segment in segments:
                full_text.append(segment.text.strip())
                
                if self.with_timestamps:
                    segment_list.append({
                        'start': round(segment.start, 2),
                        'end': round(segment.end, 2),
                        'text': segment.text.strip()
                    })
            
            # Join all text
            transcription = ' '.join(full_text)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Prepare result
            result = {
                'success': True,
                'text': transcription,
                'language': info.language,
                'duration': round(info.duration, 2),
                'processing_time': round(processing_time, 2)
            }
            
            if self.with_timestamps:
                result['segments'] = segment_list
            
            # Save to files if output directory provided
            if output_dir:
                audio_name = Path(audio_path).stem
                
                # Save TXT file
                txt_path = os.path.join(output_dir, f'{audio_name}_transcription.txt')
                with open(txt_path, 'w', encoding='utf-8') as f:
                    f.write(transcription)
                result['txt_path'] = txt_path
                
                # Save JSON file if timestamps enabled
                if self.with_timestamps:
                    json_path = os.path.join(output_dir, f'{audio_name}_transcription.json')
                    json_data = {
                        'audio_file': Path(audio_path).name,
                        'transcription': transcription,
                        'segments': segment_list,
                        'metadata': {
                            'language': info.language,
                            'duration': round(info.duration, 2),
                            'model': self.model_size,
                            'device': self.device,
                            'processing_time': round(processing_time, 2),
                            'timestamp': datetime.now().isoformat()
                        }
                    }
                    
                    with open(json_path, 'w', encoding='utf-8') as f:
                        json.dump(json_data, f, ensure_ascii=False, indent=2)
                    result['json_path'] = json_path
            
            print(f"[INFO] Transcription complete: {len(transcription)} characters")
            print(f"[INFO] Processing time: {processing_time:.2f}s")
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def extract_features(self, audio_path, output_prefix):
        """
        Extract transcription features (compatibility method for pipeline integration).
        
        This method provides a consistent interface with other extractors in the pipeline.
        
        Args:
            audio_path (str): Path to the audio file
            output_prefix (str): Prefix for output files (e.g., 'path/to/audio_Q01')
            
        Returns:
            tuple: (success, message, txt_path)
                - success (bool): Whether transcription succeeded
                - message (str): Status message
                - txt_path (str): Path to transcription TXT file
        """
        output_dir = os.path.dirname(output_prefix)
        
        result = self.transcribe(audio_path, output_dir)
        
        if result['success']:
            txt_path = result.get('txt_path', '')
            message = f"Transcribed: {len(result['text'])} chars in {result['processing_time']}s"
            return True, message, txt_path
        else:
            return False, result.get('error', 'Unknown error'), None
    
    @staticmethod
    def get_model_info():
        """
        Get information about available Whisper models.
        
        Returns:
            dict: Model sizes and their characteristics
        """
        return WhisperExtractor.MODEL_SIZES

    def _load_beto(self):
        """Load BETO model for Spanish text embeddings."""
        try:
            from transformers import AutoTokenizer, AutoModel
            import torch
            
            print("[INFO] Loading BETO model for text embeddings...")
            self.beto_tokenizer = AutoTokenizer.from_pretrained("dccuchile/bert-base-spanish-wwm-cased")
            self.beto_model = AutoModel.from_pretrained("dccuchile/bert-base-spanish-wwm-cased")
            
            # Set to evaluation mode
            self.beto_model.eval()
            
            # Move to GPU if available
            if torch.cuda.is_available():
                self.beto_model = self.beto_model.cuda()
                print("[INFO] BETO model loaded on GPU")
            else:
                print("[INFO] BETO model loaded on CPU")
                
        except Exception as e:
            print(f"[WARNING] Failed to load BETO model: {e}")
            print("[INFO] Text embeddings will not be available")
            self.beto_tokenizer = None
            self.beto_model = None
    
    def get_text_embeddings(self, text: str):
        """
        Get BETO embeddings for text.
        
        Args:
            text (str): Input text
            
        Returns:
            numpy.ndarray: 768-dimensional embedding vector, or None if BETO not available
        """
        if self.beto_tokenizer is None or self.beto_model is None:
            return None
        
        if not text or text.strip() == "" or text == "[no speech detected]":
            return None
        
        try:
            import torch
            import numpy as np
            
            # Tokenize
            inputs = self.beto_tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=512,
                padding=True
            )
            
            # Move to GPU if model is on GPU
            if next(self.beto_model.parameters()).is_cuda:
                inputs = {k: v.cuda() for k, v in inputs.items()}
            
            # Get embeddings
            with torch.no_grad():
                outputs = self.beto_model(**inputs)
            
            # Use [CLS] token embedding (first token)
            embeddings = outputs.last_hidden_state[:, 0, :].cpu().numpy()[0]
            
            return embeddings
            
        except Exception as e:
            print(f"[WARNING] Failed to get BETO embeddings: {e}")
            return None



def main():
    """
    Test the WhisperExtractor with a sample audio file.
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Test Whisper transcription extractor'
    )
    parser.add_argument('audio_file', help='Path to audio file')
    parser.add_argument('--model', default='small', 
                       choices=['tiny', 'base', 'small', 'medium', 'large-v3'],
                       help='Whisper model size')
    parser.add_argument('--timestamps', action='store_true',
                       help='Include timestamps in output')
    parser.add_argument('--output-dir', default='.',
                       help='Output directory for transcription files')
    parser.add_argument('--hf-token', default=None,
                       help='Hugging Face token for authentication')
    
    args = parser.parse_args()
    
    # Initialize extractor
    extractor = WhisperExtractor(
        model_size=args.model,
        with_timestamps=args.timestamps,
        hf_token=args.hf_token
    )
    
    # Transcribe
    result = extractor.transcribe(args.audio_file, args.output_dir)
    
    if result['success']:
        print("\n" + "="*60)
        print("TRANSCRIPTION RESULT")
        print("="*60)
        print(f"\nText: {result['text']}")
        print(f"\nLanguage: {result['language']}")
        print(f"Duration: {result['duration']}s")
        print(f"Processing time: {result['processing_time']}s")
        
        if 'txt_path' in result:
            print(f"\nSaved to: {result['txt_path']}")
        if 'json_path' in result:
            print(f"JSON with timestamps: {result['json_path']}")
    else:
        print(f"\n[ERROR] Transcription failed: {result['error']}")


if __name__ == "__main__":
    main()