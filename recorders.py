"""
Module for audio and video recording functionality.

This module provides two main classes for multimedia recording:
- AudioRecorder: Records audio using PyAudio with configurable parameters
- VideoRecorder: Records video using OpenCV with configurable camera settings

Both recorders use threaded recording to prevent blocking the main application.
"""
import pyaudio
import wave
import cv2
import threading

class AudioRecorder:
    """Audio recorder class using PyAudio for high-quality audio capture.
    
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
        """Initialize the audio recorder with specified parameters.
        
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
        """Starts audio recording in a separate thread.
        
        Initializes the recording state and starts a new thread for
        the recording process to prevent blocking the main application.
        """
        self.is_recording = True
        self.frames = []
        self.thread = threading.Thread(target=self._record)
        self.thread.start()
    
    def _record(self):
        """Loop de grabación (thread interno)"""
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
            print(f"Error en grabación de audio: {e}")
    
    def stop_recording(self):
        """Stops the audio recording and saves the captured audio to a file.
        
        Stops the recording thread, closes audio streams, and saves the
        recorded audio data to a WAV file using the specified filename.
        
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
    """Video recorder class using OpenCV for webcam capture.
    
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
        """Initialize the video recorder with specified parameters.
        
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
        """Starts video recording in a separate thread.
        
        Initializes the recording state and starts a new thread for
        the video capture process to prevent blocking the main application.
        The video is recorded at the configured frame rate.
        """
        self.is_recording = True
        self.thread = threading.Thread(target=self._record)
        self.thread.start()
    
    def _record(self):
        """Internal video recording loop running in a separate thread.
        
        Initializes the camera device, configures resolution (640x480),
        and continuously captures frames until recording is stopped.
        The video is saved using XVID codec for compatibility.
        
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
        """Stops the video recording and finalizes the video file.
        
        Stops the recording thread and ensures proper closure of video
        resources. Waits for the recording thread to complete before
        returning.
        """
        self.is_recording = False
        if self.thread:
            self.thread.join()