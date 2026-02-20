"""
Module for audio and video recording functionality.

This module provides two main classes for multimedia recording:
- AudioRecorder: Records audio using PyAudio with configurable parameters
- VideoRecorder: Records video using OpenCV with configurable camera settings

Both recorders use threaded recording to prevent blocking the main application.

Additionally, this module provides two module-level utility functions for merging
recorded files, used by the short-response standardization protocol:
- merge_audio_files: Concatenates two WAV files into a single output file
- merge_video_files: Concatenates two AVI files into a single output file

Author: Jeison Jimenez
Date: October 2025
Modified: November 2025 - Added merge utilities for short-response protocol
"""
import pyaudio
import wave
import cv2
import os
import threading


class AudioRecorder:
    """
    Audio recorder class using PyAudio for high-quality audio capture.
    
    This class handles audio recording in a separate thread to prevent blocking
    the main application. It supports configurable sample rate, channels, and
    buffer size.
    
    Attributes:
        filename (str): Path where the audio file will be saved
        sample_rate (int): Sample rate in Hz (default: 44100)
        channels (int): Number of audio channels (default: 1 for mono)
        chunk (int): Buffer size for audio capture (default: 1024)
        format: Audio format (fixed to 16-bit PCM)
        is_recording (bool): Flag indicating if recording is active
        frames (list): List of captured audio frames
        audio: PyAudio instance
        stream: Active audio stream
        thread: Recording thread
    """
    def __init__(self, filename, sample_rate=44100, channels=1, chunk=1024):
        """
        Initialize the audio recorder with specified parameters.
        
        Args:
            filename (str): Path where the recorded audio will be saved
            sample_rate (int, optional): Sample rate in Hz. Defaults to 44100.
            channels (int, optional): Number of audio channels. Defaults to 1 (mono).
            chunk (int, optional): Buffer size for audio capture. Defaults to 1024.
        """
        self.filename = filename
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk = chunk
        self.format = pyaudio.paInt16
        self.is_recording = False
        self.frames = []
        self.audio = None
        self.stream = None
        self.thread = None
    
    def start_recording(self):
        """
        Start audio recording in a separate thread.
        
        Initializes the recording state and starts a new thread for
        the recording process to prevent blocking the main application.
        """
        self.is_recording = True
        self.frames = []
        self.thread = threading.Thread(target=self._record)
        self.thread.start()
    
    def _record(self):
        """
        Internal audio capture loop running in a separate thread.
        
        Opens the audio stream via PyAudio and continuously reads frames
        into the internal buffer until the is_recording flag is cleared.
        Exceptions are caught and logged without raising, to prevent the
        recording thread from crashing the main application.
        """
        try:
            self.audio = pyaudio.PyAudio()
            self.stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk
            )
            
            while self.is_recording:
                data = self.stream.read(self.chunk, exception_on_overflow=False)
                self.frames.append(data)
        
        except Exception as e:
            print(f"Error en grabacion de audio: {e}")
    
    def stop_recording(self):
        """
        Stop the audio recording and save the captured audio to a WAV file.
        
        Stops the recording thread, closes audio streams, and writes the
        accumulated frames to the file specified at initialization.
        
        Returns:
            bool: True if the file was saved successfully, False otherwise.
        """
        self.is_recording = False
        if self.thread:
            self.thread.join()
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        
        if self.audio:
            self.audio.terminate()
        
        if self.frames:
            wf = wave.open(self.filename, 'wb')
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(b''.join(self.frames))
            wf.close()
            return True
        return False


class VideoRecorder:
    """
    Video recorder class using OpenCV for webcam capture.
    
    This class handles video recording in a separate thread to prevent blocking
    the main application. It configures the camera resolution and frame rate
    for optimal video quality.
    
    Attributes:
        filename (str): Path where the video file will be saved
        fps (float): Frames per second for video capture (default: 30.0)
        camera_index (int): Index of the camera device to use (default: 0)
        is_recording (bool): Flag indicating if recording is active
        thread: Recording thread
    """
    def __init__(self, filename, fps=30.0, camera_index=0):
        """
        Initialize the video recorder with specified parameters.
        
        Args:
            filename (str): Path where the recorded video will be saved
            fps (float, optional): Frames per second for recording. Defaults to 30.0.
            camera_index (int, optional): Index of the camera to use. Defaults to 0.
        """
        self.filename = filename
        self.fps = fps
        self.camera_index = camera_index
        self.is_recording = False
        self.thread = None
    
    def start_recording(self):
        """
        Start video recording in a separate thread.
        
        Initializes the recording state and starts a new thread for
        the video capture process to prevent blocking the main application.
        """
        self.is_recording = True
        self.thread = threading.Thread(target=self._record)
        self.thread.start()
    
    def _record(self):
        """
        Internal video capture loop running in a separate thread.
        
        Initializes the camera device, configures resolution to 640x480,
        and continuously captures frames until recording is stopped.
        The video is encoded with the XVID codec for broad compatibility.
        
        Note:
            This is an internal method called by start_recording().
        """
        cap = cv2.VideoCapture(self.camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(self.filename, fourcc, self.fps, (640, 480))
        
        while self.is_recording:
            ret, frame = cap.read()
            if ret:
                out.write(frame)
            else:
                break
        
        cap.release()
        out.release()
    
    def stop_recording(self):
        """
        Stop the video recording and finalize the video file.
        
        Stops the recording thread and ensures proper closure of all video
        resources. Waits for the recording thread to complete before returning.
        """
        self.is_recording = False
        if self.thread:
            self.thread.join()


def merge_audio_files(primary_path, extension_path, output_path):
    """
    Concatenate two WAV files into a single output file.

    This function is used by the short-response standardization protocol to
    merge the participant's initial response with their extended response into
    a single continuous audio file. The resulting file preserves the audio
    parameters (channels, sample width, frame rate) of the primary file.

    Both input files must share the same number of channels, sample width,
    and frame rate. If the files have incompatible parameters, the merge is
    aborted and the primary file is left unchanged.

    Args:
        primary_path (str): Path to the first WAV file (original response).
            This file must exist and be a valid WAV file.
        extension_path (str): Path to the second WAV file (extended response).
            This file must exist and be a valid WAV file.
        output_path (str): Destination path for the merged WAV file.
            If a file already exists at this path, it will be overwritten.

    Returns:
        bool: True if the merge completed successfully, False if an error
            occurred. On failure, a descriptive message is printed to stdout.

    Notes:
        The caller is responsible for deleting the temporary extension file
        after a successful merge if cleanup is required.
    """
    try:
        with wave.open(primary_path, 'rb') as w1:
            params = w1.getparams()
            frames1 = w1.readframes(w1.getnframes())

        with wave.open(extension_path, 'rb') as w2:
            # Validate that both files share the same audio parameters
            if w2.getparams()[:3] != params[:3]:
                print(
                    f"merge_audio_files: incompatible audio parameters between "
                    f"{primary_path} and {extension_path}. Merge aborted."
                )
                return False
            frames2 = w2.readframes(w2.getnframes())

        with wave.open(output_path, 'wb') as out:
            out.setparams(params)
            out.writeframes(frames1 + frames2)

        return True

    except Exception as e:
        print(f"merge_audio_files: error during merge: {e}")
        return False


def merge_video_files(primary_path, extension_path, output_path, fps=30.0):
    """
    Concatenate two AVI video files into a single output file.

    This function is used by the short-response standardization protocol to
    merge the participant's initial response video with their extended response
    video into a single continuous file. Both input videos are decoded frame by
    frame and re-encoded into the output file using the XVID codec.

    The output resolution is derived from the primary video file. Frames from
    the extension file are resized to match if necessary, ensuring a consistent
    output regardless of minor resolution discrepancies.

    Args:
        primary_path (str): Path to the first AVI file (original response).
            This file must exist and be a valid video file readable by OpenCV.
        extension_path (str): Path to the second AVI file (extended response).
            This file must exist and be a valid video file readable by OpenCV.
        output_path (str): Destination path for the merged AVI file.
            If a file already exists at this path, it will be overwritten.
        fps (float, optional): Frame rate for the output video. Defaults to 30.0.
            Should match the frame rate used during recording.

    Returns:
        bool: True if the merge completed successfully, False if an error
            occurred. On failure, a descriptive message is printed to stdout.

    Notes:
        The caller is responsible for deleting the temporary extension file
        after a successful merge if cleanup is required.
    """
    try:
        cap1 = cv2.VideoCapture(primary_path)
        cap2 = cv2.VideoCapture(extension_path)

        if not cap1.isOpened():
            print(f"merge_video_files: cannot open primary video: {primary_path}")
            cap1.release()
            cap2.release()
            return False

        if not cap2.isOpened():
            print(f"merge_video_files: cannot open extension video: {extension_path}")
            cap1.release()
            cap2.release()
            return False

        width  = int(cap1.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap1.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fourcc = cv2.VideoWriter_fourcc(*'XVID')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        # Write all frames from the primary recording
        for cap in (cap1, cap2):
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                # Resize extension frames if they differ from the primary resolution
                if frame.shape[1] != width or frame.shape[0] != height:
                    frame = cv2.resize(frame, (width, height))
                out.write(frame)

        cap1.release()
        cap2.release()
        out.release()
        return True

    except Exception as e:
        print(f"merge_video_files: error during merge: {e}")
        return False