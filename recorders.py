"""
Clases para grabación de audio y video
"""
import pyaudio
import wave
import cv2
import threading

class AudioRecorder:
    """Grabador de audio usando PyAudio"""
    def __init__(self, filename, sample_rate=44100, channels=1, chunk=1024):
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
        """Inicia grabación en thread separado"""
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
        """Detiene grabación y guarda archivo"""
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
    """Grabador de video usando OpenCV"""
    def __init__(self, filename, fps=30.0, camera_index=0):
        self.filename = filename
        self.fps = fps
        self.camera_index = camera_index
        self.is_recording = False
        self.thread = None
    
    def start_recording(self):
        """Inicia grabación en thread separado"""
        self.is_recording = True
        self.thread = threading.Thread(target=self._record)
        self.thread.start()
    
    def _record(self):
        """Loop de grabación (thread interno)"""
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
        """Detiene grabación"""
        self.is_recording = False
        if self.thread:
            self.thread.join()