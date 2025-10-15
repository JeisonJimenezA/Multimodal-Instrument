"""
Componentes de interfaz de usuario reutilizables
"""
import pygame
import cv2
import os
from config import Colors, Typography

class Button:
    """Botón interactivo con estados hover/active"""
    def __init__(self, x, y, width, height, text, font_size=None, 
                 is_option=False, corner_radius=10):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font_size = font_size or Typography.BODY_MEDIUM
        self.is_option = is_option
        self.corner_radius = corner_radius
        self.is_hovered = False
        self.is_active = False
        self.font = pygame.font.SysFont('Arial', self.font_size, bold=not is_option)
        
    def draw(self, screen):
        """Dibuja el botón con el estado actual"""
        if self.is_active:
            color = Colors.BUTTON_ACTIVE
            text_color = (255, 255, 255)
        elif self.is_hovered:
            color = Colors.BUTTON_HOVER
            text_color = Colors.TEXT_DARK
        else:
            color = Colors.BUTTON_IDLE
            text_color = Colors.TEXT_DARK
        
        pygame.draw.rect(screen, color, self.rect, border_radius=self.corner_radius)
        pygame.draw.rect(screen, Colors.BORDER, self.rect, 2, border_radius=self.corner_radius)
        
        # Renderizar texto multilínea
        lines = self.text.split('\n')
        total_height = len(lines) * self.font_size
        y_offset = self.rect.centery - total_height // 2
        
        for line in lines:
            text_surf = self.font.render(line, True, text_color)
            text_rect = text_surf.get_rect(center=(self.rect.centerx, y_offset + self.font_size // 2))
            screen.blit(text_surf, text_rect)
            y_offset += self.font_size
        
    def check_hover(self, pos):
        """Actualiza estado hover"""
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered
        
    def check_click(self, pos):
        """Verifica si se hizo clic"""
        return self.rect.collidepoint(pos)


class ProgressBar:
    """Barra de progreso animada"""
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.progress = 0
        self.font = pygame.font.SysFont('Arial', Typography.BODY_MEDIUM, bold=True)
        
    def update(self, progress):
        """Actualiza el progreso (0.0 a 1.0)"""
        self.progress = max(0, min(1, progress))
        
    def draw(self, screen):
        """Dibuja la barra de progreso"""
        # Fondo
        pygame.draw.rect(screen, (217, 217, 217), self.rect, border_radius=5)
        pygame.draw.rect(screen, Colors.BORDER, self.rect, 2, border_radius=5)
        
        # Progreso
        if self.progress > 0:
            progress_rect = pygame.Rect(
                self.rect.x, 
                self.rect.y, 
                int(self.rect.width * self.progress), 
                self.rect.height
            )
            pygame.draw.rect(screen, Colors.PRIMARY, progress_rect, border_radius=5)
        
        # Texto
        percent_text = f"{int(self.progress * 100)}% completado"
        text_surf = self.font.render(percent_text, True, Colors.TEXT_DARK)
        text_rect = text_surf.get_rect(midtop=(self.rect.centerx, self.rect.bottom + 10))
        screen.blit(text_surf, text_rect)


class VideoPlayer:
    """Reproductor de video con audio sincronizado"""
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.cap = None
        self.current_frame = None
        self.playing = False
        self.video_path = None
        self.audio_path = None
        self.audio_playing = False
        self.fps = 30.0
        self.start_time = 0
        self.frame_count = 0
        self.frame_delay = 0
        self.has_ended = False
        self.total_frames = 0
        
    def load_video(self, video_path, audio_path=None):
        """Carga y prepara video/audio para reproducción sincronizada"""
        if not os.path.exists(video_path):
            return False
            
        # Limpiar recursos previos
        if self.cap:
            self.cap.release()
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        
        # Cargar video
        self.cap = cv2.VideoCapture(video_path)
        self.video_path = video_path
        self.audio_path = audio_path
        self.frame_count = 0
        self.has_ended = False
        
        # Configurar FPS
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        if self.fps <= 0:
            self.fps = 30.0
        self.frame_delay = 1000.0 / self.fps
        
        # Obtener total de frames
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Pre-cargar primer frame
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame = cv2.resize(frame, (self.rect.width, self.rect.height))
            self.current_frame = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
        
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        
        # Inicializar mixer si es necesario
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
        
        # Cargar audio
        if audio_path and os.path.exists(audio_path):
            try:
                pygame.mixer.music.load(audio_path)
            except Exception as e:
                print(f"Error cargando audio: {e}")
                return False
        
        # Iniciar reproducción
        pygame.time.wait(50)
        self.playing = True
        self.start_time = pygame.time.get_ticks()
        
        if audio_path and os.path.exists(audio_path):
            pygame.mixer.music.play()
            self.audio_playing = True
        
        return True
    
    def update(self):
        """Actualiza frame según tiempo transcurrido"""
        if not self.playing or not self.cap or not self.cap.isOpened():
            return self.playing
            
        current_time = pygame.time.get_ticks()
        elapsed = current_time - self.start_time
        expected_frame = int(elapsed * self.fps / 1000.0)
        
        # Sincronización: saltar frames si es necesario
        frames_behind = expected_frame - self.frame_count
        if frames_behind > 0:
            for _ in range(min(frames_behind, 5)):
                ret, frame = self.cap.read()
                if ret:
                    self.frame_count += 1
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    frame = cv2.resize(frame, (self.rect.width, self.rect.height))
                    self.current_frame = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
                else:
                    self.playing = False
                    self.has_ended = True
                    if self.audio_playing:
                        pygame.mixer.music.stop()
                        self.audio_playing = False
                    return False
        
        return self.playing
    
    def restart(self):
        """Reinicia el video desde el inicio"""
        if not self.video_path or not os.path.exists(self.video_path):
            return False
        
        # Detener reproducción actual
        if self.audio_playing and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            self.audio_playing = False
        
        # Reiniciar video
        if self.cap and self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.frame_count = 0
            self.playing = True
            self.has_ended = False
            self.start_time = pygame.time.get_ticks()
            
            # Leer primer frame
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frame = cv2.resize(frame, (self.rect.width, self.rect.height))
                self.current_frame = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
            
            # Reiniciar desde frame 0
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            
            # Reiniciar audio si existe
            if self.audio_path and os.path.exists(self.audio_path):
                try:
                    pygame.mixer.music.play()
                    self.audio_playing = True
                except Exception as e:
                    print(f"Error reiniciando audio: {e}")
            
            return True
        return False
        
    def draw(self, screen):
        """Dibuja el frame actual"""
        # Dibujar frame del video
        if self.current_frame:
            screen.blit(self.current_frame, self.rect)
        pygame.draw.rect(screen, Colors.BORDER, self.rect, 2)
        
        if self.playing:
            # Indicador de reproducción en esquina superior derecha
            alpha = int(128 + 127 * abs(pygame.time.get_ticks() % 1000 - 500) / 500)
            play_surface = pygame.Surface((30, 30), pygame.SRCALPHA)
            pygame.draw.circle(play_surface, (0, 150, 0, alpha), (15, 15), 13)
            screen.blit(play_surface, (self.rect.right - 40, self.rect.top + 10))
        
        elif self.has_ended:
            play_surface = pygame.Surface((30, 30), pygame.SRCALPHA)
            pygame.draw.circle(play_surface, (220, 50, 50, 255), (15, 15), 13)
            screen.blit(play_surface, (self.rect.right - 40, self.rect.top + 10))
        
        if self.playing and self.total_frames > 0:
            progress = self.frame_count / self.total_frames
            bar_width = self.rect.width - 20
            bar_height = 6
            bar_x = self.rect.x + 10
            bar_y = self.rect.bottom + 8 
            
            # Fondo de la barra
            bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
            pygame.draw.rect(screen, (200, 200, 200), bg_rect, border_radius=3)
            
            # Progreso
            if progress > 0:
                progress_rect = pygame.Rect(bar_x, bar_y, int(bar_width * progress), bar_height)
                pygame.draw.rect(screen, Colors.PRIMARY, progress_rect, border_radius=3)
    
    def stop(self):
        """Detiene video y audio"""
        if self.cap:
            self.cap.release()
        if self.audio_playing and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            self.audio_playing = False
        self.playing = False


# ============================================
# FUNCIONES HELPER PARA RENDERIZADO
# ============================================

def draw_text(screen, text, pos, font_size, color=Colors.TEXT_DARK, bold=False, center=False):
    """Dibuja texto simple"""
    font = pygame.font.SysFont('Arial', font_size, bold=bold)
    text_surface = font.render(text, True, color)
    if center:
        text_rect = text_surface.get_rect(center=pos)
    else:
        text_rect = text_surface.get_rect(topleft=pos)
    screen.blit(text_surface, text_rect)
    return text_rect


def draw_multiline_text(screen, text, start_pos, font_size, max_width, 
                       color=Colors.TEXT_DARK, bold=False, center_x=False):
    """Dibuja texto con saltos de línea automáticos y respeta \n"""
    font = pygame.font.SysFont('Arial', font_size, bold=bold)
    # Primero dividimos por saltos de línea explícitos
    paragraphs = text.split('\n')
    lines = []
    
    for paragraph in paragraphs:
        words = paragraph.split(' ')
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            if font.size(test_line)[0] < max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        # Agregar línea en blanco entre párrafos si no es el último
        if paragraph != paragraphs[-1]:
            lines.append('')
    
    y_pos = start_pos[1]
    for line in lines:
        text_surf = font.render(line, True, color)
        if center_x:
            text_rect = text_surf.get_rect(center=(start_pos[0], y_pos))
        else:
            text_rect = text_surf.get_rect(topleft=(start_pos[0], y_pos))
        screen.blit(text_surf, text_rect)
        y_pos += font_size + 5
    
    return y_pos


def draw_card(screen, x, y, width, height):
    """Dibuja una tarjeta con sombra"""
    # Sombra
    shadow_rect = pygame.Rect(x + 5, y + 5, width, height)
    pygame.draw.rect(screen, Colors.CARD_SHADOW, shadow_rect, border_radius=15)
    
    # Tarjeta
    card_rect = pygame.Rect(x, y, width, height)
    pygame.draw.rect(screen, Colors.SECONDARY, card_rect, border_radius=15)
    pygame.draw.rect(screen, Colors.BORDER, card_rect, 3, border_radius=15)
    
    return card_rect