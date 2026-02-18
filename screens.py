"""
Screen management module for the Emotional Well-being Assessment System.

This module implements the different screens used in the application, where each
screen is represented by a class that handles its own state, logic, and rendering.
The screens follow a common interface defined by the BaseScreen class.

Screens implemented:
- BaseScreen: Abstract base class for all screens
- DemographicScreen: Collects participant demographic information
- CharacterScreen: Character selection interface
- InfoScreen: Generic information display with optional video
- QuestionnaireScreen: Standardized questionnaire administration
- InterviewScreen: Video/audio recording interface for interviews

Each screen manages its own event handling, state updates, and rendering while
maintaining consistent UI patterns defined in the components module.

Author: Jeison Jimenez
Date: October 2025
"""
import pygame
import os
import sys
from datetime import datetime
from pygame.locals import *
from config import *
from components import *


class BaseScreen:
    """
    Base class for all application screens.

    This abstract class defines the interface that all screen classes must implement.
    It provides basic screen lifecycle management and common functionality.

    Attributes:
        screen (pygame.Surface): The main display surface
        clock (pygame.time.Clock): Clock for controlling frame rate
        running (bool): Flag indicating if the screen is active
        result (Any): Data returned when the screen exits

    Args:
        screen (pygame.Surface): The main display surface to render on
    """
    def __init__(self, screen):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.running = True
        self.result = None
    
    def handle_events(self):
        """Manejo de eventos - Override en subclases"""
        pass
    
    def update(self):
        """Lógica de actualización - Override en subclases"""
        pass
    
    def draw(self):
        """Renderizado - Override en subclases"""
        pass
    
    def run(self):
        """Loop principal de la pantalla"""
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)
        return self.result


class DemographicScreen(BaseScreen):
    """
    Screen for collecting participant demographic information.

    This screen provides an interface for collecting basic demographic data
    including age, gender, academic program, and semester. It uses interactive
    selectors and text input fields.

    Attributes:
        current_input (str): Current value in the age input field
        input_active (bool): Whether the age input field is selected
        selected_gender (int): Index of selected gender option
        selected_program (int): Index of selected program option
        selected_semester (int): Index of selected semester option
        gender_options (list): Available gender options
        program_options (list): Available program options
        semester_options (list): Available semester options
        input_rect (pygame.Rect): Age input field boundaries
        gender_rect (pygame.Rect): Gender selector boundaries
        program_rect (pygame.Rect): Program selector boundaries
        semester_rect (pygame.Rect): Semester selector boundaries
        continue_button (Button): Continue button instance
        cursor_visible (bool): Text cursor blink state
        cursor_timer (int): Timer for cursor blinking
    """
    def __init__(self, screen):
        super().__init__(screen)
        self.current_input = ""
        self.input_active = False
        self.selected_gender = 0
        self.selected_program = 0
        self.selected_semester = 0
        
        self.gender_options = ["Masculino", "Femenino", "No binario", "Prefiero no definirlo"]
        self.program_options = ["Ingeniería de Sistemas", "Psicología", "Otro"]
        self.semester_options = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "Egresado"]
        
        # Initialize UI components and their positions
        center_x = SCREEN_WIDTH // 2
        self.input_rect = pygame.Rect(center_x - 200, int(SCREEN_HEIGHT * 0.35), 400, 50)
        self.gender_rect = pygame.Rect(center_x - 200, int(SCREEN_HEIGHT * 0.45), 400, 50)
        self.program_rect = pygame.Rect(center_x - 200, int(SCREEN_HEIGHT * 0.55), 400, 50)
        self.semester_rect = pygame.Rect(center_x - 200, int(SCREEN_HEIGHT * 0.65), 400, 50)
        self.continue_button = Button(center_x - 100, int(SCREEN_HEIGHT * 0.8), 200, 60, 
                                     "CONTINUAR", Typography.BODY_MEDIUM)
        
        self.cursor_visible = True
        self.cursor_timer = 0
    
    def handle_events(self):
        mouse_pos = pygame.mouse.get_pos()
        current_time = pygame.time.get_ticks()
        
        # Toggle cursor visibility every 500ms
        if current_time - self.cursor_timer > 500:
            self.cursor_visible = not self.cursor_visible
            self.cursor_timer = current_time
        
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit()
                sys.exit()
            
            if event.type == MOUSEBUTTONDOWN:
                self.input_active = self.input_rect.collidepoint(event.pos)
                
                if self.continue_button.check_click(event.pos) and self.current_input.strip():
                    self.result = {
                        'Edad': self.current_input.strip(),
                        'Sexo': self.gender_options[self.selected_gender],
                        'Programa': self.program_options[self.selected_program],
                        'Semestre': self.semester_options[self.selected_semester]
                    }
                    self.running = False
                
                # Handle option selectors clicks
                center_x = SCREEN_WIDTH // 2
                if self.gender_rect.collidepoint(event.pos):
                    direction = -1 if event.pos[0] < center_x else 1
                    self.selected_gender = (self.selected_gender + direction) % len(self.gender_options)
                if self.program_rect.collidepoint(event.pos):
                    direction = -1 if event.pos[0] < center_x else 1
                    self.selected_program = (self.selected_program + direction) % len(self.program_options)
                if self.semester_rect.collidepoint(event.pos):
                    direction = -1 if event.pos[0] < center_x else 1
                    self.selected_semester = (self.selected_semester + direction) % len(self.semester_options)
            
            if event.type == KEYDOWN and self.input_active:
                if event.key == K_BACKSPACE:
                    self.current_input = self.current_input[:-1]
                elif event.key == K_RETURN:
                    self.input_active = False
                elif event.unicode.isdigit():
                    self.current_input += event.unicode
    
    def update(self):
        self.continue_button.check_hover(pygame.mouse.get_pos())
    
    def draw(self):
        self.screen.fill(Colors.BACKGROUND)
        center_x = SCREEN_WIDTH // 2
        
        # Títulos
        draw_text(self.screen, "Datos Demográficos", (center_x, int(SCREEN_HEIGHT * 0.12)), 
                 Typography.TITLE, Colors.PRIMARY, True, True)
        draw_text(self.screen, "Por favor, ingresa tus datos:", (center_x, int(SCREEN_HEIGHT * 0.2)), 
                 Typography.BODY_MEDIUM, Colors.TEXT_DARK, False, True)
        
        # Draw input fields and selectors
        self._draw_input_field(self.input_rect, "Edad:", self.current_input, self.input_active, self.cursor_visible)
        self._draw_selector(self.gender_rect, "Sexo:", self.gender_options[self.selected_gender])
        self._draw_selector(self.program_rect, "Programa:", self.program_options[self.selected_program])
        self._draw_selector(self.semester_rect, "Semestre:", self.semester_options[self.selected_semester])
        
        self.continue_button.draw(self.screen)
    
    def _draw_input_field(self, rect, label, text, active, show_cursor):
        """Helper para dibujar campo de entrada"""
        draw_text(self.screen, label, (rect.x, rect.y - 35), Typography.BODY_MEDIUM, Colors.TEXT_DARK, True)
        pygame.draw.rect(self.screen, Colors.SECONDARY, rect, border_radius=5)
        border_color = Colors.PRIMARY if active else Colors.BORDER
        pygame.draw.rect(self.screen, border_color, rect, 2, border_radius=5)
        
        font = pygame.font.SysFont('Arial', Typography.BODY_MEDIUM)
        text_surf = font.render(text, True, Colors.TEXT_DARK)
        self.screen.blit(text_surf, (rect.x + 15, rect.y + 12))
        
        if active and show_cursor:
            cursor_x = rect.x + 15 + text_surf.get_width()
            pygame.draw.line(self.screen, Colors.TEXT_DARK, 
                           (cursor_x, rect.y + 10), (cursor_x, rect.y + 40), 2)
    
    def _draw_selector(self, rect, label, value):
        """Helper method to draw a selector with arrow buttons.
        
        Args:
            rect (pygame.Rect): Rectangle defining the selector area
            label (str): Label text to display above the selector
            value (str): Current selected value to display
        """
        draw_text(self.screen, label, (rect.x, rect.y - 35), Typography.BODY_MEDIUM, Colors.TEXT_DARK, True)
        pygame.draw.rect(self.screen, Colors.SECONDARY, rect, border_radius=5)
        pygame.draw.rect(self.screen, Colors.BORDER, rect, 2, border_radius=5)
        
        draw_text(self.screen, "<", (rect.x + 30, rect.centery), Typography.BODY_LARGE, Colors.TEXT_LIGHT, True, True)
        draw_text(self.screen, ">", (rect.right - 30, rect.centery), Typography.BODY_LARGE, Colors.TEXT_LIGHT, True, True)
        draw_text(self.screen, value, rect.center, Typography.BODY_MEDIUM, Colors.TEXT_DARK, False, True)


class CharacterScreen(BaseScreen):
    """
    Screen for character selection.

    This screen displays available characters (Ana and David) and allows the user
    to select one as their virtual interviewer. It handles image loading, scaling,
    and interactive selection with hover effects.

    Attributes:
        ana_image (pygame.Surface): Scaled image of Ana
        david_image (pygame.Surface): Scaled image of David
        ana_rect (pygame.Rect): Click detection area for Ana
        david_rect (pygame.Rect): Click detection area for David
        images_loaded (bool): Whether character images loaded successfully
        separation (int): Horizontal spacing between character images

    Returns:
        str: The name of the selected character ('Ana' or 'David')
    """
    def __init__(self, screen):
        super().__init__(screen)
        self.load_character_images()
    
    def load_character_images(self):
        """Load and scale character profile images.
        
        Loads character images from assets and scales them according to screen size
        while maintaining aspect ratio. Creates click detection areas for each character.
        """
        try:
            # Calculate size based on screen resolution
            # Use smaller screen dimension to maintain proportions
            base_size = min(SCREEN_WIDTH, SCREEN_HEIGHT)
            base_width = int(base_size * 0.35)  # Scale to 35% of screen dimension
            target_height = int(base_width * 16 / 9)  # Maintain 16:9 aspect ratio
            
            # Cap maximum size on large screens
            max_width = 700  # Maximum width of 700 pixels
            if base_width > max_width:
                base_width = max_width
                target_height = int(max_width * 16 / 9)
            
            ana_img = pygame.image.load(Assets.CHARACTERS['Ana']['image'])
            david_img = pygame.image.load(Assets.CHARACTERS['David']['image'])
            
            self.ana_image = pygame.transform.scale(ana_img, (base_width, target_height))
            self.david_image = pygame.transform.scale(david_img, (base_width, target_height))
            
            center_x = SCREEN_WIDTH // 2
            center_y = SCREEN_HEIGHT // 2
            separation = base_width + 100
            
            self.ana_rect = self.ana_image.get_rect(center=(center_x - separation//2, center_y + 80))
            self.david_rect = self.david_image.get_rect(center=(center_x + separation//2, center_y + 80))
            
            self.images_loaded = True
            self.separation = separation
        except Exception as e:
            print(f"Error cargando imágenes: {e}")
            self.images_loaded = False
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit()
                sys.exit()
            
            if event.type == MOUSEBUTTONDOWN and self.images_loaded:
                if self.ana_rect.collidepoint(event.pos):
                    self.result = 'Ana'
                    self.running = False
                elif self.david_rect.collidepoint(event.pos):
                    self.result = 'David'
                    self.running = False
    
    def update(self):
        pass
    
    def draw(self):
        self.screen.fill(Colors.BACKGROUND)
        center_x = SCREEN_WIDTH // 2
        
        draw_text(self.screen, "Selecciona tu Personaje", (center_x, int(SCREEN_HEIGHT * 0.12)), 
                 Typography.TITLE, Colors.PRIMARY, True, True)
        draw_text(self.screen, "Haz clic en la imagen del personaje que te acompañará", 
                 (center_x, int(SCREEN_HEIGHT * 0.18)), Typography.BODY_MEDIUM, Colors.TEXT_DARK, False, True)
        
        if self.images_loaded:
            mouse_pos = pygame.mouse.get_pos()
            ana_hovered = self.ana_rect.collidepoint(mouse_pos)
            david_hovered = self.david_rect.collidepoint(mouse_pos)
            
            # Nombres
            draw_text(self.screen, "ANA", (center_x - self.separation//2, self.ana_rect.top - 30), 
                     Typography.HEADING, Colors.PRIMARY, True, True)
            draw_text(self.screen, "DAVID", (center_x + self.separation//2, self.david_rect.top - 30), 
                     Typography.HEADING, Colors.PRIMARY, True, True)
            
            # Bordes
            ana_color = Colors.BUTTON_ACTIVE if ana_hovered else Colors.BORDER
            david_color = Colors.BUTTON_ACTIVE if david_hovered else Colors.BORDER
            pygame.draw.rect(self.screen, ana_color, self.ana_rect.inflate(15, 15), 3, border_radius=12)
            pygame.draw.rect(self.screen, david_color, self.david_rect.inflate(15, 15), 3, border_radius=12)
            
            # Imágenes
            self.screen.blit(self.ana_image, self.ana_rect)
            self.screen.blit(self.david_image, self.david_rect)
            
            # Overlay de hover
            if ana_hovered:
                overlay = pygame.Surface((self.ana_rect.width, self.ana_rect.height), pygame.SRCALPHA)
                overlay.fill((26, 115, 191, 30))
                self.screen.blit(overlay, self.ana_rect)
            if david_hovered:
                overlay = pygame.Surface((self.david_rect.width, self.david_rect.height), pygame.SRCALPHA)
                overlay.fill((26, 115, 191, 30))
                self.screen.blit(overlay, self.david_rect)


class InfoScreen(BaseScreen):
    """
    Generic information screen with optional video playback.

    This versatile screen is used throughout the application to display information,
    instructions, and transitional content. It can optionally include a video
    player with synchronized audio.

    Args:
        screen (pygame.Surface): The main display surface
        title (str): Main title text
        subtitle (str, optional): Subtitle text
        body (str, optional): Main content text
        button_text (str, optional): Text for the continue button
        progress (float, optional): Progress value for progress bar (0.0 to 1.0)
        show_video (bool, optional): Whether to show video content
        video_type (str, optional): Type of video to show ('intro', 'formularios', or 'question')
        video_key (str, optional): Key for specific question video
        selected_character (str, optional): Selected character name for video content

    Attributes:
        title (str): Screen title
        subtitle (str): Screen subtitle
        body (str): Main content text
        button_text (str): Continue button text
        progress (float): Current progress value
        show_video (bool): Whether video is enabled
        video_player (VideoPlayer): Video player instance if enabled
        button (Button): Continue button instance
        replay_button (Button): Video replay button instance
    """
    def __init__(self, screen, title, subtitle="", body="", button_text="CONTINUAR",
                 progress=None, show_video=False, video_type=None, video_key=None,
                 selected_character=None):
        super().__init__(screen)
        self.title = title
        self.subtitle = subtitle
        self.body = body
        self.button_text = button_text
        self.progress = progress
        self.show_video = show_video
        self.selected_character = selected_character
        
        # Configurar video player si es necesario
        self.video_player = None
        if show_video and selected_character:
            video_w = int(SCREEN_WIDTH * 0.3)
            video_h = int(SCREEN_HEIGHT * 0.7)
            self.video_player = VideoPlayer(int(SCREEN_WIDTH * 0.1), int(SCREEN_HEIGHT * 0.15), video_w, video_h)
            
            video_path = None
            audio_path = None
            
            try:
                if video_type == 'intro':
                    video_path = Assets.CHARACTERS[selected_character]['intro_video']
                    audio_path = Assets.CHARACTERS[selected_character]['intro_audio']
                elif video_type == 'formularios':
                    video_path = Assets.CHARACTERS[selected_character]['formularios_video']
                    audio_path = Assets.CHARACTERS[selected_character]['formularios_audio']
                elif video_type == 'intro_cuestionarios':
                    video_path = Assets.CHARACTERS[selected_character]['intro_cuestionarios_video']
                    audio_path = Assets.CHARACTERS[selected_character]['intro_cuestionarios_audio']
                elif video_type == 'intro_entrevista':
                    video_path = Assets.CHARACTERS[selected_character]['intro_entrevista_video']
                    audio_path = Assets.CHARACTERS[selected_character]['intro_entrevista_audio']
                elif video_type == 'question' and video_key:
                    video_path = Assets.CHARACTERS[selected_character]['videos'][video_key]
                    audio_path = Assets.CHARACTERS[selected_character]['audios'][video_key]
                
                if video_path and os.path.exists(video_path):
                    self.video_player.load_video(video_path, audio_path)
                else:
                    print(f"Video no encontrado: {video_path}")
                    print(f"Continuando sin video...")
                    self.video_player = None
            except Exception as e:
                print(f"Error cargando video: {e}")
                print(f"Continuando sin video...")
                self.video_player = None
        
        # Posicionar botón principal
        center_x = SCREEN_WIDTH // 2
        if self.video_player:
            button_x = int(SCREEN_WIDTH * 0.61)
        else:
            button_x = center_x - 100
        
        self.button = Button(button_x, int(SCREEN_HEIGHT * 0.8), 200, 60, 
                           button_text, Typography.BODY_MEDIUM)
        
        self.replay_button = None
        if show_video and self.video_player:
            replay_x = int(SCREEN_WIDTH * 0.1) + int(SCREEN_WIDTH * 0.3) // 2 - 100
            replay_y = int(SCREEN_HEIGHT * 0.88)
            self.replay_button = Button(
                replay_x, replay_y, 200, 50,
                "Reproducir",
                Typography.BODY_SMALL
            )
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                if self.video_player:
                    self.video_player.stop()
                pygame.quit()
                sys.exit()
            
            if event.type == MOUSEBUTTONDOWN:
                if self.button.check_click(event.pos):
                    if self.video_player:
                        self.video_player.stop()
                    self.running = False
                
                if self.replay_button and self.replay_button.check_click(event.pos):
                    if self.video_player:
                        self.video_player.restart()
    
    def update(self):
        if self.video_player:
            self.video_player.update()
        
        self.button.check_hover(pygame.mouse.get_pos())
        
        if self.replay_button:
            self.replay_button.check_hover(pygame.mouse.get_pos())
    
    def draw(self):
        self.screen.fill(Colors.BACKGROUND)
        
        # Video si existe
        if self.video_player:
            self.video_player.draw(self.screen)
            
            if self.video_player.has_ended and self.replay_button:
                self.replay_button.draw(self.screen)
            
            content_x = int(SCREEN_WIDTH * 0.68)
            card_w = int(SCREEN_WIDTH * 0.45)
        else:
            content_x = SCREEN_WIDTH // 2
            card_w = int(SCREEN_WIDTH * 0.5)
        
        # Card de contenido
        card_h = int(SCREEN_HEIGHT * 0.6)
        card_rect = draw_card(self.screen, content_x - card_w//2, int(SCREEN_HEIGHT * 0.15), card_w, card_h)
        
        y_pos = card_rect.y + 40
        
        # Título
        draw_text(self.screen, self.title, (content_x, y_pos), 
                 Typography.TITLE, Colors.PRIMARY, True, True)
        y_pos += Typography.TITLE + 30
        
        # Subtítulo
        if self.subtitle:
            draw_text(self.screen, self.subtitle, (content_x, y_pos), 
                     Typography.HEADING, Colors.TEXT_DARK, True, True)
            y_pos += Typography.HEADING + 20
        
        # Cuerpo
        if self.body:
            draw_multiline_text(self.screen, self.body, (content_x, y_pos), 
                              Typography.BODY_MEDIUM, card_w - 60, Colors.TEXT_DARK, False, True)
        
        # Barra de progreso
        if self.progress is not None:
            progress_bar = ProgressBar(SCREEN_WIDTH // 2 - 200, int(SCREEN_HEIGHT * 0.77), 400, 25)
            progress_bar.update(self.progress)
            progress_bar.draw(self.screen)
        
        # Botón
        self.button.draw(self.screen)


class QuestionnaireScreen(BaseScreen):
    """
    Screen for administering PHQ-9 and GAD-7 questionnaires.

    This screen implements the interface for standardized psychological assessment
    questionnaires. It displays questions one at a time and collects responses
    using a Likert scale.

    Args:
        screen (pygame.Surface): The main display surface
        items (list): List of questionnaire items
        options (list): Available response options (Likert scale)
        title (str): Questionnaire title
        data_manager (DataManager): Instance for data persistence
        measure_type (str): Type of questionnaire ('PHQ9' or 'GAD7')

    Attributes:
        items (list): Questionnaire items
        options (list): Response options
        title (str): Screen title
        data_manager (DataManager): Data manager instance
        measure_type (str): Questionnaire type
        responses (list): Collected responses
        current_item (int): Current question index
        selected_option (int): Currently selected response
        option_selected_time (int): Timestamp of last selection
        option_buttons (list): List of response option buttons

    Returns:
        list: List of numeric responses (0-3) for each item
    """
    def __init__(self, screen, items, options, title, data_manager, measure_type):
        super().__init__(screen)
        self.items = items
        self.options = options
        self.title = title
        self.data_manager = data_manager
        self.measure_type = measure_type  # 'PHQ9' o 'GAD7'
        self.responses = []
        self.current_item = 0
        self.selected_option = None
        self.option_selected_time = 0
        
        # Crear botones de opciones
        self.create_option_buttons()
    
    def create_option_buttons(self):
        """Crea los botones para las opciones de respuesta"""
        button_width = int(SCREEN_WIDTH * 0.18)
        button_height = 80
        spacing = 20
        total_width = len(self.options) * button_width + (len(self.options) - 1) * spacing
        start_x = (SCREEN_WIDTH - total_width) // 2
        
        self.option_buttons = []
        for i, option in enumerate(self.options):
            x_pos = start_x + i * (button_width + spacing)
            btn = Button(x_pos, int(SCREEN_HEIGHT * 0.68), button_width, button_height, 
                        option, Typography.BODY_SMALL, is_option=True)
            self.option_buttons.append(btn)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit()
                sys.exit()
            
            if event.type == MOUSEBUTTONDOWN:
                for i, button in enumerate(self.option_buttons):
                    if button.check_click(event.pos):
                        self.selected_option = i
                        self.option_selected_time = pygame.time.get_ticks()
                        # Actualizar estados de botones
                        for j, btn in enumerate(self.option_buttons):
                            btn.is_active = (j == i)
    
    def update(self):
        # Actualizar hover
        mouse_pos = pygame.mouse.get_pos()
        for button in self.option_buttons:
            button.check_hover(mouse_pos)
        
        # Si se seleccionó una opción, esperar delay antes de avanzar
        if self.selected_option is not None:
            if pygame.time.get_ticks() - self.option_selected_time >= 300:
                self.save_response()
                
                # Verificar si hay más preguntas ANTES de avanzar
                if self.current_item + 1 < len(self.items):
                    self.next_item()
                else:
                    # Ya completamos todas las preguntas
                    self.result = self.responses
                    self.running = False
    
    def save_response(self):
        """Guarda la respuesta actual"""
        item_text = self.items[self.current_item]
        response_text = self.options[self.selected_option]
        
        if self.measure_type == 'PHQ9':
            self.data_manager.add_phq9_response(
                self.current_item + 1, item_text, response_text, self.selected_option
            )
        elif self.measure_type == 'GAD7':
            self.data_manager.add_gad7_response(
                self.current_item + 1, item_text, response_text, self.selected_option
            )
        
        self.responses.append(self.selected_option)
    
    def next_item(self):
        """Avanza al siguiente ítem"""
        self.current_item += 1
        self.selected_option = None
        self.option_selected_time = 0
        # Resetear botones
        for btn in self.option_buttons:
            btn.is_active = False
    
    def draw(self):
        self.screen.fill(Colors.BACKGROUND)
        
        # Card de pregunta (más alto para incluir la leyenda)
        card_w = int(SCREEN_WIDTH * 0.7)
        card_h = int(SCREEN_HEIGHT * 0.5)
        card_rect = draw_card(self.screen, (SCREEN_WIDTH - card_w)//2, int(SCREEN_HEIGHT * 0.1), card_w, card_h)
        
        # Número de pregunta
        draw_text(self.screen, f"Pregunta {self.current_item + 1} de {len(self.items)}", 
                 (SCREEN_WIDTH//2, card_rect.y + 30), 
                 Typography.BODY_MEDIUM, Colors.PRIMARY, True, True)
        
        # Leyenda contextual
        context_text = "\n Durante las últimas 2 semanas, qué tan seguido ha tenido molestias debido a:"
        draw_multiline_text(self.screen, context_text, 
                          (SCREEN_WIDTH//2, card_rect.y + 70), 
                          Typography.BODY_SMALL, card_w - 100, Colors.TEXT_LIGHT, True, True)
        
        # Texto de la pregunta
        draw_multiline_text(self.screen, self.items[self.current_item], 
                          (SCREEN_WIDTH//2, card_rect.y + 130), 
                          Typography.BODY_MEDIUM, card_w - 100, Colors.TEXT_DARK, True, True)
        
        # Instrucción
        draw_text(self.screen, "Selecciona una opción:", 
                 (SCREEN_WIDTH//2, int(SCREEN_HEIGHT * 0.53)), 
                 Typography.BODY_MEDIUM, Colors.TEXT_DARK, True, True)
        
        # Botones de opciones
        for button in self.option_buttons:
            button.draw(self.screen)


class InterviewScreen(BaseScreen):
    """
    Screen for recording interview responses.

    This screen manages the video interview process, including video playback
    of questions and recording of participant responses. It handles both audio
    and video recording synchronization and provides visual feedback.

    Args:
        screen (pygame.Surface): The main display surface
        question_num (int): Current question number
        question_text (str): Text of the current question
        data_manager (DataManager): Instance for data persistence
        selected_character (str): Name of the selected interviewer character

    Attributes:
        question_num (int): Question number
        question_text (str): Question content
        data_manager (DataManager): Data manager instance
        selected_character (str): Character name
        state (str): Current screen state ('countdown', 'preparation', 'recording')
        audio_file (str): Path for saving audio recording
        video_file (str): Path for saving video recording
        countdown (int): Countdown timer value
        countdown_timer (int): Countdown timestamp
        recording (bool): Whether currently recording
        start_time (int): Recording start timestamp
        duration (float): Current recording duration
        audio_recorder (AudioRecorder): Audio recording handler
        video_recorder (VideoRecorder): Video recording handler
        video_player (VideoPlayer): Video playback handler
        record_button (Button): Start recording button
        stop_button (Button): Stop recording button
        replay_button (Button): Replay question video button
    """
    def __init__(self, screen, question_num, question_text, data_manager, selected_character):
        super().__init__(screen)
        self.question_num = question_num
        self.question_text = question_text
        self.data_manager = data_manager
        self.selected_character = selected_character
        self.state = 'countdown' if question_num > 1 else 'preparation'
        
        # Archivos de salida
        self.audio_file = f"data/{data_manager.participant_id}_{data_manager.timestamp}/audio/audio_Q{question_num:02d}.wav"
        self.video_file = f"data/{data_manager.participant_id}_{data_manager.timestamp}/video/video_Q{question_num:02d}.avi"
        
        self.countdown = 3
        self.countdown_timer = pygame.time.get_ticks()
        self.recording = False
        self.start_time = 0
        self.duration = 0
        
        # Recorders
        from recorders import AudioRecorder, VideoRecorder
        self.audio_recorder = AudioRecorder(self.audio_file)
        self.video_recorder = VideoRecorder(self.video_file)
        
        # Video player para mostrar pregunta
        self.video_player = None
        if self.state == 'preparation':
            self.setup_video_player()
        
        # Botones
        # El botón de grabación se centra con respecto a la tarjeta de la pregunta
        button_y = int(SCREEN_HEIGHT * 0.75)
        
        # Para pregunta 4: dos botones lado a lado centrados
        if self.question_num == 4:
            button_width = 250
            button_height = 70
            spacing = 30
            center_x = int(SCREEN_WIDTH * 0.725)
            
            # Calcular posición para centrar ambos botones
            total_width = (button_width * 2) + spacing
            start_x = center_x - (total_width // 2)
            
            # Botón INICIAR GRABACIÓN a la izquierda
            self.record_button = Button(
                start_x,
                button_y,
                button_width, button_height,
                "INICIAR GRABACIÓN",
                Typography.BODY_MEDIUM
            )
            
            # Botón OMITIR a la derecha
            self.skip_button = Button(
                start_x + button_width + spacing,
                button_y,
                button_width, button_height,
                "OMITIR",
                Typography.BODY_MEDIUM
            )
        else:
            # Para otras preguntas: solo botón de grabación
            self.record_button = Button(
                int(SCREEN_WIDTH * 0.725) - 125,
                button_y,
                250, 70,
                "INICIAR GRABACIÓN",
                Typography.BODY_MEDIUM
            )
            self.skip_button = None
        
        self.stop_button = Button(SCREEN_WIDTH//2 - 100, int(SCREEN_HEIGHT * 0.75), 
                                  200, 70, "TERMINAR", Typography.BODY_MEDIUM)
        
        self.replay_button = Button(
            int(SCREEN_WIDTH * 0.1) + int(SCREEN_WIDTH * 0.3) // 2 - 100,
            int(SCREEN_HEIGHT * 0.88),
            200, 50,
            "Reproducir",
            Typography.BODY_SMALL
        )
    
    def setup_video_player(self):
        """Configura el reproductor de video de la pregunta"""
        video_w = int(SCREEN_WIDTH * 0.3)
        video_h = int(SCREEN_HEIGHT * 0.7)
        self.video_player = VideoPlayer(int(SCREEN_WIDTH * 0.1), int(SCREEN_HEIGHT * 0.15), video_w, video_h)
        
        video_key = f'q{self.question_num}'
        video_path = Assets.CHARACTERS[self.selected_character]['videos'][video_key]
        audio_path = Assets.CHARACTERS[self.selected_character]['audios'][video_key]
        
        if os.path.exists(video_path):
            self.video_player.load_video(video_path, audio_path)
        else:
            print(f"Advertencia: Video no encontrado: {video_path}")
            self.video_player = None
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                if self.video_player:
                    self.video_player.stop()
                if self.recording:
                    self.audio_recorder.stop_recording()
                    self.video_recorder.stop_recording()
                pygame.quit()
                sys.exit()
            
            if event.type == MOUSEBUTTONDOWN:
                if self.state == 'preparation':
                    if self.replay_button.check_click(event.pos):
                        if self.video_player:
                            self.video_player.restart()
                    
                    elif self.record_button.check_click(event.pos):
                        self.start_recording()
                    
                    # Manejo del botón Omitir (solo pregunta 4)
                    elif self.skip_button and self.skip_button.check_click(event.pos):
                        self.skip_question()
                
                elif self.state == 'recording':
                    if self.stop_button.check_click(event.pos):
                        self.stop_recording()
    
    def start_recording(self):
        """Inicia la grabación"""
        self.state = 'recording'
        self.recording = True
        self.start_time = pygame.time.get_ticks()
        if self.video_player:
            self.video_player.stop()
        self.audio_recorder.start_recording()
        self.video_recorder.start_recording()
    
    def stop_recording(self):
        """Detiene la grabación y guarda"""
        self.recording = False
        self.audio_recorder.stop_recording()
        self.video_recorder.stop_recording()
        
        # Guardar información en data manager
        self.data_manager.add_interview_response(
            self.question_num, self.question_text, self.duration,
            f"audio/audio_Q{self.question_num:02d}.wav",
            f"video/video_Q{self.question_num:02d}.avi"
        )
        
        self.state = 'completed'
        self.show_completion_message()
    
    def skip_question(self):
        """Omite la pregunta 4 (opcional)"""
        if self.video_player:
            self.video_player.stop()
        
        # Guardar información indicando que fue omitida
        self.data_manager.add_interview_response(
            self.question_num, self.question_text, 0,
            "OMITIDA",
            "OMITIDA"
        )
        
        self.state = 'completed'
        # Finalizar sin mostrar mensaje de confirmación
        self.running = False
    
    def show_completion_message(self):
        """Muestra mensaje de confirmación"""
        progress = self.question_num / len(Questionnaires.INTERVIEW_QUESTIONS)
        confirmation = InfoScreen(
            self.screen, "Grabación completada", "Respuesta guardada con éxito",
            "Tu respuesta ha sido registrada correctamente.", "CONTINUAR", progress=progress
        )
        confirmation.run()
        self.running = False
    
    def update(self):
        current_time = pygame.time.get_ticks()
        
        # Estado de countdown
        if self.state == 'countdown':
            if current_time - self.countdown_timer >= 1000:
                self.countdown -= 1
                self.countdown_timer = current_time
                if self.countdown <= 0:
                    self.state = 'preparation'
                    self.setup_video_player()
        
        # Estado de preparación
        elif self.state == 'preparation':
            if self.video_player:
                self.video_player.update()
            self.record_button.check_hover(pygame.mouse.get_pos())
            self.replay_button.check_hover(pygame.mouse.get_pos())
            if self.skip_button:
                self.skip_button.check_hover(pygame.mouse.get_pos())  
        
        # Estado de grabación
        elif self.state == 'recording':
            self.duration = (current_time - self.start_time) / 1000.0
            self.stop_button.check_hover(pygame.mouse.get_pos())
            
            # Auto-stop después de 1 hora
            if self.duration >= 3600:
                self.stop_recording()
    
    def draw(self):
        self.screen.fill(Colors.BACKGROUND)
        
        if self.state == 'countdown':
            self.draw_countdown()
        elif self.state == 'preparation':
            self.draw_preparation()
        elif self.state == 'recording':
            self.draw_recording()
    
    def draw_countdown(self):
        """Dibuja pantalla de cuenta regresiva"""
        draw_text(self.screen, f"Preparando pregunta {self.question_num}...", 
                 (SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 30), 
                 Typography.HEADING, Colors.TEXT_DARK, True, True)
        draw_text(self.screen, f"{self.countdown}", 
                 (SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 30), 
                 Typography.TITLE, Colors.PRIMARY, True, True)
    
    def draw_preparation(self):
        """Dibuja pantalla de preparación con video"""
        if self.video_player:
            self.video_player.draw(self.screen)
            
            if self.video_player.has_ended or not self.video_player.playing:
                self.replay_button.draw(self.screen)
        
        # Card con la pregunta
        card_w = int(SCREEN_WIDTH * 0.45)
        card_h = int(SCREEN_HEIGHT * 0.5)
        card_rect = draw_card(self.screen, int(SCREEN_WIDTH * 0.5), int(SCREEN_HEIGHT * 0.2), card_w, card_h)
        
        content_x = int(SCREEN_WIDTH * 0.725)
        y_pos = card_rect.y + 40
        
        draw_text(self.screen, f"Pregunta {self.question_num}", (content_x, y_pos), 
                 Typography.TITLE, Colors.PRIMARY, True, True)
        y_pos += Typography.TITLE + 30
        
        draw_multiline_text(self.screen, self.question_text, (content_x, y_pos), 
                          Typography.BODY_MEDIUM, card_w - 60, Colors.TEXT_DARK, False, True)
        
        self.record_button.draw(self.screen)
        
        # Dibujar botón Omitir solo para la pregunta 4
        if self.skip_button:
            self.skip_button.draw(self.screen)
    
    def draw_recording(self):
        """Dibuja pantalla durante grabación"""
        card_w = int(SCREEN_WIDTH * 0.6)
        card_h = int(SCREEN_HEIGHT * 0.5)
        card_rect = draw_card(self.screen, (SCREEN_WIDTH - card_w)//2, int(SCREEN_HEIGHT * 0.15), card_w, card_h)
        
        # Título
        draw_text(self.screen, f"Pregunta {self.question_num}", (SCREEN_WIDTH//2, card_rect.y + 40), 
                 Typography.TITLE, Colors.PRIMARY, True, True)
        
        # Pregunta
        draw_multiline_text(self.screen, self.question_text, (SCREEN_WIDTH//2, card_rect.y + 100), 
                          Typography.BODY_MEDIUM, card_w - 80, Colors.TEXT_DARK, False, True)
        
        # Indicador de grabación (parpadeante)
        blink = int(pygame.time.get_ticks() / 500) % 2 == 0
        record_color = Colors.SUCCESS if blink else (128, 204, 153)
        draw_text(self.screen, "● GRABANDO", (SCREEN_WIDTH//2, card_rect.bottom - 120), 
                 Typography.BODY_LARGE, record_color, True, True)
        
        # Timer
        minutes = int(self.duration) // 60
        seconds = int(self.duration) % 60
        draw_text(self.screen, f"{minutes:02d}:{seconds:02d}", (SCREEN_WIDTH//2, card_rect.bottom - 70), 
                 Typography.HEADING, Colors.TEXT_DARK, True, True)
        
        # Botón terminar
        self.stop_button.draw(self.screen)