"""
Reusable UI components for the Emotional Well-being Assessment System.

This module provides a collection of custom UI components built with Pygame.
These components are used across different screens of the application to maintain
consistency and reduce code duplication.

Components included:
- Button: Interactive button with hover and active states
- ProgressBar: Animated progress indicator
- VideoPlayer: Custom video player with synchronized audio
- Text rendering utilities for single and multiline text
- Card drawing utilities with shadows and borders

The components are designed to be resolution-independent and follow the application's
design system defined in the config module.

Author: Jeison Jimenez
Date: October 2025
"""
import pygame
import cv2
import os
from config import Colors, Typography

class Button:
    """
    Interactive button with hover and active states.

    This class implements a customizable button that responds to mouse interactions
    and supports different visual states (idle, hover, active). It can display
    multiline text and supports both regular and option-style buttons.

    Attributes:
        rect (pygame.Rect): The button's position and size
        text (str): The text displayed on the button
        font_size (int): Size of the button's text
        is_option (bool): Whether this is an option-style button
        corner_radius (int): Radius for rounded corners
        is_hovered (bool): Current hover state
        is_active (bool): Current active state
        font (pygame.font.Font): Font object for text rendering

    Args:
        x (int): X-coordinate of the button's top-left corner
        y (int): Y-coordinate of the button's top-left corner
        width (int): Button width in pixels
        height (int): Button height in pixels
        text (str): Text to display on the button
        font_size (int, optional): Text size. Defaults to Typography.BODY_MEDIUM
        is_option (bool, optional): Whether this is an option button. Defaults to False
        corner_radius (int, optional): Corner rounding radius. Defaults to 10
    """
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
        """Draws the button in its current state.
        
        Args:
            screen (pygame.Surface): The surface to draw the button on
        """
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
        """Updates the button's hover state based on mouse position.
        
        Args:
            pos (tuple): Current mouse position as (x, y) coordinates
        """
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered
        
    def check_click(self, pos):
        """Checks if the button was clicked.
        
        Args:
            pos (tuple): Click position as (x, y) coordinates
            
        Returns:
            bool: True if the button was clicked, False otherwise
        """
        return self.rect.collidepoint(pos)


class ProgressBar:
    """
    Animated progress bar with percentage indicator.

    This class implements a visual progress indicator that can be updated
    dynamically. It includes a background track, a fill bar, and a percentage
    text display.

    Attributes:
        rect (pygame.Rect): The progress bar's position and size
        progress (float): Current progress value (0.0 to 1.0)
        font (pygame.font.Font): Font object for percentage text

    Args:
        x (int): X-coordinate of the progress bar's top-left corner
        y (int): Y-coordinate of the progress bar's top-left corner
        width (int): Progress bar width in pixels
        height (int): Progress bar height in pixels
    """
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.progress = 0
        self.font = pygame.font.SysFont('Arial', Typography.BODY_MEDIUM, bold=True)
        
    def update(self, progress):
        """Updates the progress bar value.
        
        Args:
            progress (float): Progress value between 0.0 and 1.0
        """
        self.progress = max(0, min(1, progress))
        
    def draw(self, screen):
        """Draws the progress bar on the screen.
        
        Args:
            screen (pygame.Surface): The surface to draw the progress bar on
        """
        # Draw background with border
        pygame.draw.rect(screen, (217, 217, 217), self.rect, border_radius=5)
        pygame.draw.rect(screen, Colors.BORDER, self.rect, 2, border_radius=5)
        
        # Draw progress bar fill
        if self.progress > 0:
            progress_rect = pygame.Rect(
                self.rect.x, 
                self.rect.y, 
                int(self.rect.width * self.progress), 
                self.rect.height
            )
            pygame.draw.rect(screen, Colors.PRIMARY, progress_rect, border_radius=5)
        percent_text = f"{int(self.progress * 100)}% completado"
        text_surf = self.font.render(percent_text, True, Colors.TEXT_DARK)
        text_rect = text_surf.get_rect(midtop=(self.rect.centerx, self.rect.bottom + 10))
        screen.blit(text_surf, text_rect)


def _parse_srt(srt_path):
    """
    Parse a .srt subtitle file into a list of timed subtitle entries.

    Each entry is a dict with keys:
        - 'start' (float): subtitle start time in seconds
        - 'end'   (float): subtitle end time in seconds
        - 'text'  (str):   subtitle text

    Args:
        srt_path (str): Path to the .srt file.

    Returns:
        list: List of subtitle entry dicts ordered by start time.
              Returns an empty list if the file does not exist or cannot be parsed.
    """
    if not srt_path or not os.path.exists(srt_path):
        return []

    def _ts_to_seconds(ts):
        ts = ts.replace(',', '.')
        parts = ts.split(':')
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])

    subtitles = []
    try:
        with open(srt_path, 'r', encoding='utf-8') as f:
            content = f.read()

        blocks = [b.strip() for b in content.strip().split('\n\n') if b.strip()]
        for block in blocks:
            lines = block.split('\n')
            if len(lines) < 3:
                continue
            try:
                start_str, end_str = lines[1].split(' --> ')
                subtitles.append({
                    'start': _ts_to_seconds(start_str.strip()),
                    'end':   _ts_to_seconds(end_str.strip()),
                    'text':  ' '.join(lines[2:]).strip(),
                })
            except Exception:
                continue
    except Exception as e:
        print(f"_parse_srt: could not read {srt_path}: {e}")

    return subtitles


class VideoPlayer:
    """
    Video player with synchronized audio playback and optional subtitle display.

    Handles video and audio synchronization using OpenCV for video and Pygame's
    mixer for audio. When a .srt path is provided via load_video(), subtitles are
    rendered below the video rect while the video is playing. Subtitles are hidden
    once playback ends.

    Attributes:
        rect (pygame.Rect): The video player's position and size
        cap (cv2.VideoCapture): OpenCV video capture object
        current_frame (pygame.Surface): Currently displayed frame
        playing (bool): Current playback state
        video_path (str): Path to the video file
        audio_path (str): Path to the audio file
        audio_playing (bool): Current audio playback state
        fps (float): Video frames per second
        start_time (int): Playback start timestamp
        frame_count (int): Current frame number
        frame_delay (float): Time between frames
        has_ended (bool): Whether playback has finished
        total_frames (int): Total number of frames in video
        subtitles (list): Parsed subtitle entries from the .srt file
        current_subtitle (str): Subtitle text currently on screen

    Args:
        x (int): X-coordinate of the player's top-left corner
        y (int): Y-coordinate of the player's top-left corner
        width (int): Player width in pixels
        height (int): Player height in pixels
    """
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
        self.subtitles = []
        self.current_subtitle = ""
        
    def load_video(self, video_path, audio_path=None, srt_path=None):
        """
        Load and prepare video, audio, and optional subtitles for playback.

        Args:
            video_path (str): Path to the video file.
            audio_path (str, optional): Path to a separate audio file.
                If None, audio from the video file is used. Defaults to None.
            srt_path (str, optional): Path to a .srt subtitle file.
                If None or the file does not exist, no subtitles are shown.
                Defaults to None.

        Returns:
            bool: True if loading was successful, False otherwise.
        """
        if not os.path.exists(video_path):
            return False
            
        # Release previous video and audio resources
        if self.cap:
            self.cap.release()
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        
        # Initialize video capture and properties
        self.cap = cv2.VideoCapture(video_path)
        self.video_path = video_path
        self.audio_path = audio_path
        self.frame_count = 0
        self.has_ended = False
        self.subtitles = _parse_srt(srt_path)
        self.current_subtitle = ""
        
        # Set video framerate
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        if self.fps <= 0:
            self.fps = 30.0
        self.frame_delay = 1000.0 / self.fps
        
        # Get video duration in frames
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Load and prepare first frame
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame = cv2.resize(frame, (self.rect.width, self.rect.height))
            self.current_frame = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
        
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        
        # Initialize audio system if needed
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
        
        # Load audio file if available
        if audio_path and os.path.exists(audio_path):
            try:
                pygame.mixer.music.load(audio_path)
            except Exception as e:
                print(f"Error loading audio: {e}")
                return False
        
        # Start playback
        pygame.time.wait(50)
        self.playing = True
        self.start_time = pygame.time.get_ticks()
        
        if audio_path and os.path.exists(audio_path):
            pygame.mixer.music.play()
            self.audio_playing = True
        
        return True
    
    def update(self):
        """
        Update the current frame and active subtitle based on elapsed time.

        Advances the video frame to maintain synchronization with the audio,
        and sets current_subtitle to the subtitle entry whose time range
        contains the current playback position. If no entry matches,
        current_subtitle is set to an empty string. Should be called every frame.

        Returns:
            bool: True if video is still playing, False if ended.
        """
        if not self.playing or not self.cap or not self.cap.isOpened():
            return self.playing
            
        current_time = pygame.time.get_ticks()
        elapsed = current_time - self.start_time
        expected_frame = int(elapsed * self.fps / 1000.0)

        # Update active subtitle based on elapsed time in seconds
        elapsed_seconds = elapsed / 1000.0
        self.current_subtitle = ""
        for entry in self.subtitles:
            if entry['start'] <= elapsed_seconds <= entry['end']:
                self.current_subtitle = entry['text']
                break
        
        # Skip frames to maintain synchronization if needed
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
        """
        Restart the video from the beginning.

        Resets video and audio playback position to the start and clears
        current_subtitle so no subtitle is shown until the first matching
        entry is reached in the next update() call.
        """
        if not self.video_path or not os.path.exists(self.video_path):
            return False
        
        # Stop current audio playback
        if self.audio_playing and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            self.audio_playing = False
        
        # Reset video state and position
        if self.cap and self.cap.isOpened():
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.frame_count = 0
            self.playing = True
            self.has_ended = False
            self.start_time = pygame.time.get_ticks()
            self.current_subtitle = ""
            
            # Load and prepare first frame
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
        """
        Draw the current video frame, playback indicators, progress bar,
        and active subtitle.

        The subtitle text stored in current_subtitle is rendered below the
        progress bar using word-wrap constrained to the video rect width.
        Subtitles are only shown while the video is playing; once playback
        ends, current_subtitle is empty and nothing is rendered in that area.

        Args:
            screen (pygame.Surface): The surface to draw on.
        """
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

        # Render active subtitle below the progress bar while video is playing
        if self.playing and self.current_subtitle:
            font_size  = Typography.BODY_MEDIUM
            font       = pygame.font.SysFont('Arial', font_size)
            max_width  = self.rect.width
            sub_x      = self.rect.centerx
            sub_y      = self.rect.bottom + 38

            # Word-wrap the subtitle text to stay within the video width
            words = self.current_subtitle.split(' ')
            lines = []
            current_line = []
            for word in words:
                test = ' '.join(current_line + [word])
                if font.size(test)[0] <= max_width:
                    current_line.append(word)
                else:
                    if current_line:
                        lines.append(' '.join(current_line))
                    current_line = [word]
            if current_line:
                lines.append(' '.join(current_line))

            for line in lines:
                surf = font.render(line, True, Colors.TEXT_DARK)
                rect = surf.get_rect(center=(sub_x, sub_y))
                screen.blit(surf, rect)
                sub_y += font_size + 4
    
    def stop(self):
        """Stops video and audio playback.
        
        Releases all resources and stops playback immediately.
        """
        if self.cap:
            self.cap.release()
        if self.audio_playing and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            self.audio_playing = False
        self.playing = False


def draw_text(screen, text, pos, font_size, color=Colors.TEXT_DARK, bold=False, center=False):
    """
    Renders single-line text on the screen.

    Args:
        screen (pygame.Surface): Surface to draw on
        text (str): Text to render
        pos (tuple): (x, y) coordinates for text position
        font_size (int): Size of the text in pixels
        color (tuple, optional): RGB color tuple. Defaults to Colors.TEXT_DARK
        bold (bool, optional): Whether to use bold font. Defaults to False
        center (bool, optional): Whether to center-align text. Defaults to False

    Returns:
        pygame.Rect: Rectangle containing the rendered text

    Note:
        If center is True, pos represents the center point of the text.
        If center is False, pos represents the top-left point.
    """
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
    
    """Draw multiline text with automatic word-wrap and explicit newline support.

    Splits text on newline characters first, then wraps each paragraph to fit
    within max_width. Blank lines are inserted between paragraphs.

    Args:
        screen (pygame.Surface): Surface to draw on.
        text (str): Text to render. Use '\\n' for explicit line breaks.
        start_pos (tuple): (x, y) coordinates for the top of the text block.
            If center_x is True, x is treated as the horizontal center.
        font_size (int): Font size in pixels.
        max_width (int): Maximum line width in pixels before wrapping.
        color (tuple, optional): RGB color tuple. Defaults to Colors.TEXT_DARK.
        bold (bool, optional): Whether to render in bold. Defaults to False.
        center_x (bool, optional): Whether to center each line horizontally.
            Defaults to False.

    Returns:
        int: The y-coordinate immediately below the last rendered line,
            useful for positioning elements after the text block.
    """
    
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
    """
    Draws a card with a shadow effect.

    Creates a visual card element with a drop shadow effect and rounded corners.
    Used for content containers throughout the application.

    Args:
        screen (pygame.Surface): Surface to draw on
        x (int): X-coordinate of the card's top-left corner
        y (int): Y-coordinate of the card's top-left corner
        width (int): Card width in pixels
        height (int): Card height in pixels

    Returns:
        pygame.Rect: Rectangle representing the card's boundaries

    Note:
        The shadow is drawn offset by 5 pixels down and right from the card's position.
    """
    # Sombra
    shadow_rect = pygame.Rect(x + 5, y + 5, width, height)
    pygame.draw.rect(screen, Colors.CARD_SHADOW, shadow_rect, border_radius=15)
    
    # Tarjeta
    card_rect = pygame.Rect(x, y, width, height)
    pygame.draw.rect(screen, Colors.SECONDARY, card_rect, border_radius=15)
    pygame.draw.rect(screen, Colors.BORDER, card_rect, 3, border_radius=15)
    
    return card_rect