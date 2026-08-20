"""
OpenFace Wrapper for Facial Feature Extraction - PARALLEL VERSION (FIXED v3).

This module provides parallelized processing for OpenFace FeatureExtraction,
enabling batch processing of multiple videos using multiprocessing.

FIXES APPLIED (v3):
- Uses ProcessPoolExecutor for real parallelism (not threading)
- No Manager/Lock needed - ProcessPoolExecutor handles process isolation naturally
- Consistent max_workers default (cpu_count - 1)
- Removed timeout limitation (no artificial limits)
- Fixed CSV naming to match video names exactly
- CRITICAL FIX: Results are now returned in the SAME ORDER as input videos
  (Previously, as_completed() returned results in completion order, causing
  CSV files to be associated with wrong videos)

IMPORTANT: This version avoids pickle issues by not using Manager().Lock().
With ProcessPoolExecutor, each process has its own stdout, so thread-safe
printing is not needed.

Author: Modified for parallel processing
Date: October 2025
Version: 3.0 (Fixed - Correct result ordering)
"""

import subprocess
import os
import time
import pandas as pd
from pathlib import Path
from multiprocessing import cpu_count
from concurrent.futures import ProcessPoolExecutor, as_completed


class OpenFaceWrapperParallel:
    """
    Parallelized Python wrapper for OpenFace FeatureExtraction executable.
    
    Uses ProcessPoolExecutor for true CPU parallelism, bypassing Python's GIL.
    Optimized for batch video processing with automatic load balancing.
    """
    
    # Class constants
    MIN_FILE_SIZE = 100
    MIN_CONFIDENCE = 0.5
    MIN_VALID_RATIO = 0.3
    
    def __init__(self,
                 openface_exe_path=None,
                 use_subsampling=True,
                 target_fps=10,
                 max_workers=None):
        """
        Initialize the parallel OpenFace wrapper.

        Args:
            openface_exe_path (str): Path to OpenFace FeatureExtraction.exe.
                If None, reads OPENFACE_EXE environment variable, falling back
                to the default installation path on this machine.
            use_subsampling (bool): Enable video subsampling before processing
            target_fps (int): Target FPS when subsampling is enabled
            max_workers (int): Maximum number of parallel workers.
                              If None, uses cpu_count() - 1
        """
        if openface_exe_path is None:
            openface_exe_path = os.environ.get(
                "OPENFACE_EXE",
                r"C:\IA\OpenFace\FeatureExtraction.exe"
            )
        self.openface_exe = openface_exe_path
        self.use_subsampling = use_subsampling
        self.target_fps = target_fps
        
        # FIXED: Consistent max_workers default (cpu_count - 1)
        if max_workers is None:
            self.max_workers = max(1, cpu_count() - 1)
        else:
            self.max_workers = max(1, min(max_workers, cpu_count()))
        
        # NOTE: No Lock needed - ProcessPoolExecutor handles process isolation
        # Each process has its own stdout, so prints don't interfere
        
        # Verify OpenFace installation
        if not os.path.exists(self.openface_exe):
            raise FileNotFoundError(
                f"OpenFace executable not found: {self.openface_exe}\n"
                f"Download from: https://github.com/TadasBaltrusaitis/OpenFace/releases"
            )
        
        print(f"[INFO] OpenFace found: {self.openface_exe}")
        print(f"[INFO] Max parallel workers: {self.max_workers}")
        print(f"[INFO] Subsampling: {'ENABLED' if self.use_subsampling else 'DISABLED'}")
        if self.use_subsampling:
            print(f"[INFO] Target FPS: {self.target_fps}")
            self._check_ffmpeg()
    
    def _check_ffmpeg(self):
        """Check if FFmpeg is available in system PATH."""
        try:
            result = subprocess.run(
                ['ffmpeg', '-version'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print(f"[INFO] FFmpeg found: Ready for video subsampling")
            else:
                raise RuntimeError("FFmpeg not working properly")
        except FileNotFoundError:
            raise RuntimeError(
                "FFmpeg not found. Subsampling requires FFmpeg.\n"
                "Download from: https://ffmpeg.org/download.html\n"
                "Or set use_subsampling=False to disable subsampling"
            )
    
    def _subsample_video(self, input_path, output_path):
        """Subsample video to target FPS using FFmpeg."""
        print(f"  [FFmpeg] Subsampling {Path(input_path).name} to {self.target_fps} FPS...")
        
        command = [
            'ffmpeg',
            '-i', input_path,
            '-filter:v', f'fps={self.target_fps}',
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-y',
            output_path
        ]
        
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                print(f"  [FFmpeg] [ERROR] Subsampling failed: {result.stderr}")
                return False
            
            if not os.path.exists(output_path):
                print(f"  [FFmpeg] [ERROR] Output file not created")
                return False
            
            original_size = os.path.getsize(input_path) / (1024 * 1024)
            subsampled_size = os.path.getsize(output_path) / (1024 * 1024)
            
            print(f"  [FFmpeg] [SUCCESS] Subsampled video created")
            print(f"  [FFmpeg] Size: {original_size:.2f} MB -> {subsampled_size:.2f} MB")
            
            return True
            
        except Exception as e:
            print(f"  [FFmpeg] [ERROR] Unexpected error: {str(e)}")
            return False
    
    def extract_features(self, video_path, output_dir):
        """
        Extract facial features from a single video file.
        
        FIXED: CSV naming now matches video name exactly (e.g., video_Q01.csv)
        FIXED: No timeout limit - processes until completion
        
        Args:
            video_path (str): Path to input video file
            output_dir (str): Directory to save output files
            
        Returns:
            dict: Results dictionary with keys:
                - success (bool): Whether extraction succeeded
                - csv_path (str): Path to generated CSV
                - video_path (str): Path to processed video
                - error (str): Error message if failed
                - subsampled (bool): Whether video was subsampled
                - video_name (str): Original video filename
        """
        # Validate input video exists
        if not os.path.exists(video_path):
            return {
                'success': False,
                'csv_path': None,
                'video_path': None,
                'error': f"Video file not found: {video_path}",
                'subsampled': False,
                'video_name': Path(video_path).name
            }
        
        os.makedirs(output_dir, exist_ok=True)
        
        # FIXED: Use the exact video name (including extension stem) for CSV
        # Example: video_Q01.avi -> video_Q01.csv (not just video_Q01)
        video_file = Path(video_path)
        video_name = video_file.stem  # e.g., "video_Q01" from "video_Q01.avi"
        
        print(f"\n[OpenFace] Processing: {video_file.name}")
        
        # Subsampling logic
        subsampled = False
        temp_video_path = None
        processing_video = video_path
        
        if self.use_subsampling:
            temp_video_path = os.path.join(output_dir, f"{video_name}_subsampled.mp4")
            if self._subsample_video(video_path, temp_video_path):
                processing_video = temp_video_path
                subsampled = True
            else:
                print(f"  [OpenFace] [WARNING] Subsampling failed, using original video")
        
        # FIXED: CSV output will match the video name exactly
        csv_path = os.path.join(output_dir, f"{video_name}.csv")
        video_output = os.path.join(output_dir, f"{video_name}_processed")
        
        # Build OpenFace command
        command = self._build_command(processing_video, output_dir, video_name, video_output)
        
        # Execute OpenFace
        print(f"  [OpenFace] Running feature extraction...")
        start_time = time.time()
        
        try:
            # FIXED: No timeout - let it run until completion
            result = subprocess.run(
                command,
                capture_output=True,
                text=True
                # NO timeout parameter
            )
            
            elapsed_time = time.time() - start_time
            print(f"  [OpenFace] Completed in {elapsed_time:.1f} seconds")
            
            if result.returncode != 0:
                error_msg = f"OpenFace failed with code {result.returncode}"
                print(f"  [OpenFace] [ERROR] {error_msg}")
                if result.stderr:
                    print(f"  [OpenFace] [ERROR] {result.stderr[:200]}")
                
                return {
                    'success': False,
                    'csv_path': None,
                    'video_path': None,
                    'error': error_msg,
                    'subsampled': subsampled,
                    'video_name': video_file.name
                }
            
            # FIXED: Better CSV detection and naming
            if not os.path.exists(csv_path):
                # OpenFace may generate CSV with different name, search for it
                print(f"  [OpenFace] Expected CSV not found: {video_name}.csv")
                print(f"  [OpenFace] Searching for generated CSV...")
                
                generated_csv = None
                # Look for CSV files that match the video name
                for file in os.listdir(output_dir):
                    if file.endswith('.csv') and not file.endswith('_subsampled.csv'):
                        # Check if this CSV is related to our video
                        file_stem = Path(file).stem
                        if video_name in file_stem or file_stem in video_name:
                            generated_csv = os.path.join(output_dir, file)
                            print(f"  [OpenFace] Found matching CSV: {file}")
                            break
                
                if generated_csv:
                    # Rename CSV to match video name exactly
                    try:
                        import shutil
                        shutil.move(generated_csv, csv_path)
                        print(f"  [OpenFace] Renamed to: {video_name}.csv")
                    except Exception as e:
                        print(f"  [OpenFace] [WARNING] Could not rename CSV: {e}")
                        csv_path = generated_csv  # Use the generated name instead
                else:
                    return {
                        'success': False,
                        'csv_path': None,
                        'video_path': None,
                        'error': "CSV file not generated",
                        'subsampled': subsampled,
                        'video_name': video_file.name
                    }
            
            # Validate and return results
            validation_result = self._validate_output(csv_path, video_output + ".avi")
            validation_result['subsampled'] = subsampled
            validation_result['video_name'] = video_file.name
            
            return validation_result
        
        except Exception as e:
            return {
                'success': False,
                'csv_path': None,
                'video_path': None,
                'error': f"Unexpected error: {str(e)}",
                'subsampled': subsampled,
                'video_name': video_file.name
            }
        
        finally:
            # Cleanup temporary subsampled video
            if temp_video_path and os.path.exists(temp_video_path):
                try:
                    os.remove(temp_video_path)
                    print(f"  [OpenFace] Cleaned up temporary file")
                except Exception as e:
                    print(f"  [OpenFace] [WARNING] Could not delete temp file: {e}")
    
    def _build_command(self, video_path, output_dir, video_name, video_output):
        """Build OpenFace command-line arguments."""
        return [
            self.openface_exe,
            "-f", video_path,
            "-out_dir", output_dir,
            "-of", video_name,
            "-ov", video_output,
            "-aus",
            "-gaze",
            "-pose",
            "-2Dfp",
            "-tracked",
            "-wild",
            "-q"
        ]
    
    def _validate_output(self, csv_path, video_path):
        """Validate and analyze OpenFace output files."""
        file_size = os.path.getsize(csv_path)
        if file_size < self.MIN_FILE_SIZE:
            return {
                'success': False,
                'csv_path': None,
                'video_path': None,
                'error': f"CSV too small ({file_size} bytes), possible corruption"
            }
        
        try:
            df = pd.read_csv(csv_path, encoding='utf-8', low_memory=False)
            df.columns = df.columns.str.strip()
            
            print(f"  [OpenFace] CSV loaded: {len(df)} rows x {len(df.columns)} columns")
            
            if 'confidence' not in df.columns:
                print(f"  [OpenFace] [WARNING] Column 'confidence' not found")
                return {
                    'success': True,
                    'csv_path': csv_path,
                    'video_path': video_path if os.path.exists(video_path) else None,
                    'error': None
                }
            
            confidence_stats = self._analyze_confidence(df)
            
            print(f"  [OpenFace] [SUCCESS] Extraction complete "
                  f"({confidence_stats['total_frames']} frames, "
                  f"{confidence_stats['valid_frames']} valid, "
                  f"avg: {confidence_stats['avg_confidence']:.2f})")
            
            valid_ratio = confidence_stats['valid_frames'] / confidence_stats['total_frames']
            if valid_ratio < self.MIN_VALID_RATIO:
                print(f"  [OpenFace] [WARNING] Only "
                      f"{confidence_stats['valid_frames']}/{confidence_stats['total_frames']} "
                      f"frames with face detected")
            
            return {
                'success': True,
                'csv_path': csv_path,
                'video_path': video_path if os.path.exists(video_path) else None,
                'error': None
            }
        
        except Exception as e:
            print(f"  [OpenFace] [WARNING] Error reading CSV: {e}")
            return {
                'success': True,
                'csv_path': csv_path,
                'video_path': video_path if os.path.exists(video_path) else None,
                'error': None
            }
    
    def _analyze_confidence(self, df):
        """Analyze face detection confidence scores."""
        confidence_values = pd.to_numeric(df['confidence'], errors='coerce')
        valid_frames = (confidence_values > self.MIN_CONFIDENCE).sum()
        total_frames = len(df)
        
        if valid_frames > 0:
            valid_confidences = confidence_values[confidence_values > self.MIN_CONFIDENCE]
            avg_confidence = valid_confidences.mean()
        else:
            avg_confidence = 0.0
        
        return {
            'total_frames': total_frames,
            'valid_frames': valid_frames,
            'avg_confidence': avg_confidence
        }
    
    # ========================================================================
    # PARALLEL PROCESSING METHODS
    # ========================================================================
    
    def batch_extract_features_concurrent(self, video_paths, output_base_dir):
        """
        Process multiple videos in parallel using ProcessPoolExecutor.

        FIXED: Now uses ProcessPoolExecutor (not ThreadPoolExecutor) for real parallelism.
        FIXED: CSV naming matches video names exactly.
        FIXED v3: Results are returned in the SAME ORDER as input video_paths.

        Args:
            video_paths (list): List of video file paths
            output_base_dir (str): Base output directory

        Returns:
            list: Results for each video IN THE SAME ORDER as video_paths
        """
        print(f"\n{'='*60}")
        print(f"BATCH PROCESSING - CONCURRENT PROCESSES (FIXED v3)")
        print(f"{'='*60}")
        print(f"Videos to process: {len(video_paths)}")
        print(f"Parallel workers: {self.max_workers}")
        print(f"{'='*60}\n")

        start_time = time.time()

        # FIXED v3: Use dictionary to maintain order mapping
        # Key: video_path, Value: result
        results_dict = {}

        # FIXED: Always use ProcessPoolExecutor for CPU-bound tasks
        with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_video = {}
            for video_path in video_paths:
                video_name = Path(video_path).stem
                output_dir = os.path.join(output_base_dir, video_name)
                future = executor.submit(self.extract_features, video_path, output_dir)
                future_to_video[future] = video_path

            # Collect results as they complete (order doesn't matter here)
            for future in as_completed(future_to_video):
                video_path = future_to_video[future]
                try:
                    result = future.result()
                    # FIXED v3: Store result with its original video_path as key
                    results_dict[video_path] = result
                except Exception as e:
                    print(f"[ERROR] Exception processing {video_path}: {e}")
                    results_dict[video_path] = {
                        'success': False,
                        'csv_path': None,
                        'video_path': None,
                        'error': str(e),
                        'subsampled': False,
                        'video_name': Path(video_path).name
                    }

        # FIXED v3: Reconstruct results list in ORIGINAL ORDER of video_paths
        results = [results_dict[video_path] for video_path in video_paths]

        elapsed_time = time.time() - start_time

        # Summary
        self._print_batch_summary(results, elapsed_time)

        return results
    
    def batch_extract_features_sequential(self, video_paths, output_base_dir):
        """
        Process videos sequentially (no parallelization).
        
        Useful for debugging or comparison with parallel methods.
        
        Args:
            video_paths (list): List of video file paths
            output_base_dir (str): Base output directory
            
        Returns:
            list: Results for each video
        """
        print(f"\n{'='*60}")
        print(f"SEQUENTIAL PROCESSING (NO PARALLELIZATION)")
        print(f"{'='*60}")
        print(f"Videos to process: {len(video_paths)}")
        print(f"{'='*60}\n")
        
        start_time = time.time()
        
        results = []
        for video_path in video_paths:
            video_name = Path(video_path).stem
            output_dir = os.path.join(output_base_dir, video_name)
            result = self.extract_features(video_path, output_dir)
            results.append(result)
        
        elapsed_time = time.time() - start_time
        
        # Summary
        self._print_batch_summary(results, elapsed_time)
        
        return results
    
    def _print_batch_summary(self, results, elapsed_time):
        """Print summary of batch processing results."""
        total = len(results)
        successful = sum(1 for r in results if r['success'])
        failed = total - successful
        
        print(f"\n{'='*60}")
        print(f"BATCH PROCESSING SUMMARY")
        print(f"{'='*60}")
        print(f"Total videos:      {total}")
        print(f"Successful:        {successful}")
        print(f"Failed:            {failed}")
        print(f"Total time:        {elapsed_time:.2f} seconds")
        print(f"Average per video: {elapsed_time/total:.2f} seconds")
        print(f"{'='*60}\n")
        
        if failed > 0:
            print("Failed videos:")
            for r in results:
                if not r['success']:
                    print(f"  - {r.get('video_name', 'Unknown')}: {r['error']}")
            print()


def main():
    """
    Demo of parallel processing capabilities.
    """
    print("=" * 60)
    print("OPENFACE PARALLEL WRAPPER - DEMO (FIXED VERSION)")
    print("=" * 60)
    
    # Initialize wrapper
    try:
        wrapper = OpenFaceWrapperParallel(
            use_subsampling=True,
            target_fps=10,
            max_workers=None  # FIXED: None = auto (cpu_count - 1)
        )
    except (FileNotFoundError, RuntimeError) as e:
        print(f"[ERROR] {e}")
        return
    
    # Example video paths (modify for your system)
    video_paths = [
        r"C:\videos\video1.avi",
        r"C:\videos\video2.avi",
        r"C:\videos\video3.avi",
        r"C:\videos\video4.avi"
    ]
    
    output_dir = r"C:\temp\openface_parallel_output"
    
    # Check if videos exist
    existing_videos = [v for v in video_paths if os.path.exists(v)]
    
    if not existing_videos:
        print("\n[INFO] No test videos found. Example usage:")
        print("\n# Process videos in parallel (RECOMMENDED - FIXED)")
        print("results = wrapper.batch_extract_features_concurrent(")
        print("    video_paths=['video1.avi', 'video2.avi'],")
        print("    output_base_dir='output/'")
        print(")")
        print("\n# This now uses ProcessPoolExecutor for TRUE parallelism!")
        print("# CSV files will be named to match video files exactly")
        
        print("\n# Sequential processing (for comparison)")
        print("results = wrapper.batch_extract_features_sequential(")
        print("    video_paths=['video1.avi', 'video2.avi'],")
        print("    output_base_dir='output/'")
        print(")")
        return
    
    print(f"\n[INFO] Found {len(existing_videos)} videos to process")
    
    # Process with concurrent.futures (ProcessPoolExecutor)
    print("\n[INFO] Testing ProcessPoolExecutor method (FIXED)...")
    results_concurrent = wrapper.batch_extract_features_concurrent(
        existing_videos,
        output_dir
    )


if __name__ == "__main__":
    main()