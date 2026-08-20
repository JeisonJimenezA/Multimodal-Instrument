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

Recording strategy for InterviewScreen:
    All recordings are written to discrete part files (_part1, _part2) and merged
    into the final output file only after all parts are fully closed. This eliminates
    frame corruption that can occur when a file is read immediately after being written
    by the same process. When no followup is triggered, the single part file is renamed
    directly to the final path without invoking the merge pipeline.

Author: Jeison Jimenez
Date: October 2025
Modified: November 2025 - Added short-response standardization protocol
Modified: February 2026 - Replaced in-place merge with part-based recording strategy
Modified: March 2026 - Added clinical antecedents field to DemographicScreen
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
        """Handle mouse click events for character selection."""
        pass

    def update(self):
        """No state update required for this screen."""
        pass

    def draw(self):
        """Render character images with hover effects and selection prompt."""
        pass

    def run(self):
        """Main screen loop."""
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)
        return self.result

class DeviceErrorScreen(BaseScreen):
    """
    Screen displayed when a required hardware device is not detected.

    Informs the encuestador which device failed detection, instructs them
    to verify connections, and closes the application on confirmation.

    Args:
        screen (pygame.Surface): The main display surface.
        missing_devices (list): Names of undetected devices, e.g.
            ['Cámara', 'Micrófono'].
    """
    def __init__(self, screen, missing_devices):
        super().__init__(screen)
        self.missing_devices = missing_devices
        center_x = SCREEN_WIDTH // 2
        self.accept_button = Button(
            center_x - 100, int(SCREEN_HEIGHT * 0.72),
            200, 60, "ACEPTAR", Typography.BODY_MEDIUM
        )

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                pygame.quit()
                sys.exit()
            if event.type == MOUSEBUTTONDOWN:
                if self.accept_button.check_click(event.pos):
                    pygame.quit()
                    sys.exit()

    def update(self):
        self.accept_button.check_hover(pygame.mouse.get_pos())

    def draw(self):
        self.screen.fill(Colors.BACKGROUND)
        center_x = SCREEN_WIDTH // 2

        card_w = int(SCREEN_WIDTH * 0.5)
        card_h = int(SCREEN_HEIGHT * 0.55)
        card_rect = draw_card(
            self.screen,
            center_x - card_w // 2,
            int(SCREEN_HEIGHT * 0.15),
            card_w, card_h
        )

        y_pos = card_rect.y + 45

        draw_text(
            self.screen, "Error de Dispositivo",
            (center_x, y_pos),
            Typography.TITLE, Colors.PRIMARY, True, True
        )
        y_pos += Typography.TITLE + 30

        device_text = "No se detectó: " + ", ".join(self.missing_devices)
        draw_multiline_text(
            self.screen, device_text,
            (center_x, y_pos),
            Typography.BODY_LARGE, card_w - 80,
            (191, 43, 43), True, True
        )
        y_pos += Typography.BODY_LARGE * 3

        instruction = (
            "Por favor verifica que los dispositivos estén correctamente\n"
            "conectados y vuelve a iniciar el programa."
        )
        draw_multiline_text(
            self.screen, instruction,
            (center_x, y_pos),
            Typography.BODY_MEDIUM, card_w - 80,
            Colors.TEXT_DARK, False, True
        )

        self.accept_button.draw(self.screen)

class DemographicScreen(BaseScreen):
    """
    Screen for collecting participant demographic information.

    This screen provides an interface for collecting basic demographic data
    including age, gender, academic program, semester, and self-reported clinical
    history of depression and/or anxiety. It uses interactive selectors and text
    input fields.

    Attributes:
        current_input (str): Current value in the age input field
        input_active (bool): Whether the age input field is selected
        selected_gender (int): Index of selected gender option
        selected_program (int): Index of selected program option
        selected_semester (int): Index of selected semester option
        selected_antecedent (int): Index of selected clinical antecedent option
        gender_options (list): Available gender options
        program_options (list): Available program options
        semester_options (list): Available semester options
        antecedent_options (list): Available options for self-reported clinical history
        input_rect (pygame.Rect): Age input field boundaries
        gender_rect (pygame.Rect): Gender selector boundaries
        program_rect (pygame.Rect): Program selector boundaries
        semester_rect (pygame.Rect): Semester selector boundaries
        antecedent_rect (pygame.Rect): Clinical antecedent selector boundaries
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
        self.selected_antecedent = 0

        self.gender_options = ["Masculino", "Femenino", "No binario", "Prefiero no definirlo"]
        self.program_options = ["Ingenieria de Sistemas", "Psicologia", "Otro"]
        self.semester_options = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "Egresado"]
        self.antecedent_options = [
            "Ninguno",
            "Depresión",
            "Ansiedad",
            "Depresión y ansiedad",
            "Prefiero no responder"
        ]

        center_x = SCREEN_WIDTH // 2

        # Espaciado proporcional a la resolución:
        # label_offset: distancia entre el label y su rect, basada en el tamaño de fuente
        # pair_gap: espacio visible entre el borde inferior de un rect y el label del siguiente
        # pair_height: altura total de cada par (label_offset + rect height)
        label_offset = int(Typography.BODY_MEDIUM * 1.5)
        pair_gap = int(SCREEN_HEIGHT * 0.018)
        pair_height = label_offset + 50
        start_y = int(SCREEN_HEIGHT * 0.30)

        self.input_rect = pygame.Rect(
            center_x - 200,
            start_y + label_offset,
            400, 50)
        self.gender_rect = pygame.Rect(
            center_x - 200,
            start_y + (pair_height + pair_gap) * 1 + label_offset,
            400, 50)
        self.program_rect = pygame.Rect(
            center_x - 200,
            start_y + (pair_height + pair_gap) * 2 + label_offset,
            400, 50)
        self.semester_rect = pygame.Rect(
            center_x - 200,
            start_y + (pair_height + pair_gap) * 3 + label_offset,
            400, 50)
        self.antecedent_rect = pygame.Rect(
            center_x - 200,
            start_y + (pair_height + pair_gap) * 4 + label_offset,
            400, 50)
        self.continue_button = Button(
            center_x - 100,
            start_y + (pair_height + pair_gap) * 4 + label_offset + 50 + pair_gap * 3,
            200, 60, "CONTINUAR", Typography.BODY_MEDIUM)

        self.cursor_visible = True
        self.cursor_timer = 0
        self.age_error = ""

    def handle_events(self):
        current_time = pygame.time.get_ticks()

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
                    age = int(self.current_input.strip())
                    if 15 <= age <= 99:
                        self.result = {
                            'Edad': self.current_input.strip(),
                            'Sexo': self.gender_options[self.selected_gender],
                            'Programa': self.program_options[self.selected_program],
                            'Semestre': self.semester_options[self.selected_semester],
                            'Antecedentes': self.antecedent_options[self.selected_antecedent]
                        }
                        self.running = False
                    else:
                        self.age_error = "Por favor ingresa una edad entre 15 y 99 años"
                        self.current_input = ""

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
                if self.antecedent_rect.collidepoint(event.pos):
                    direction = -1 if event.pos[0] < center_x else 1
                    self.selected_antecedent = (self.selected_antecedent + direction) % len(self.antecedent_options)

            if event.type == KEYDOWN and self.input_active:
                if event.key == K_BACKSPACE:
                    self.current_input = self.current_input[:-1]
                    self.age_error = ""
                elif event.key == K_RETURN:
                    self.input_active = False
                elif event.unicode.isdigit():
                    self.current_input += event.unicode
                    self.age_error = ""

    def update(self):
        self.continue_button.check_hover(pygame.mouse.get_pos())

    def draw(self):
        self.screen.fill(Colors.BACKGROUND)
        center_x = SCREEN_WIDTH // 2

        draw_text(self.screen, "Datos Demográficos", (center_x, int(SCREEN_HEIGHT * 0.12)),
                  Typography.TITLE, Colors.PRIMARY, True, True)
        draw_text(self.screen, "Por favor, ingresa tus datos:", (center_x, int(SCREEN_HEIGHT * 0.2)),
                  Typography.BODY_MEDIUM, Colors.TEXT_DARK, False, True)

        self._draw_input_field(self.input_rect, "Edad:", self.current_input,
                               self.input_active, self.cursor_visible)

        if self.age_error:
            draw_text(self.screen, self.age_error,
                      (self.input_rect.centerx, self.input_rect.bottom + 8),
                      Typography.BODY_SMALL, (191, 43, 43), False, True)

        self._draw_selector(self.gender_rect, "Sexo:", self.gender_options[self.selected_gender])
        self._draw_selector(self.program_rect, "Programa:", self.program_options[self.selected_program])
        self._draw_selector(self.semester_rect, "Semestre:", self.semester_options[self.selected_semester])

        self._draw_selector(self.antecedent_rect, "Antecedentes Diagnosticados:",
                            self.antecedent_options[self.selected_antecedent])

        self.continue_button.draw(self.screen)

    def _draw_input_field(self, rect, label, text, active, show_cursor):
        """
        Draw a labeled text input field with optional blinking cursor.

        Args:
            rect (pygame.Rect): Rectangle defining the input field area
            label (str): Label text displayed above the field
            text (str): Current content of the input field
            active (bool): Whether the field currently has focus
            show_cursor (bool): Whether the blinking cursor is in its visible phase
        """
        label_offset = int(Typography.BODY_MEDIUM * 1.5)
        draw_text(self.screen, label, (rect.x, rect.y - label_offset),
                  Typography.BODY_MEDIUM, Colors.TEXT_DARK, True)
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
        """
        Draw a labeled selector with left and right arrow indicators.

        Args:
            rect (pygame.Rect): Rectangle defining the selector area
            label (str): Label text displayed above the selector
            value (str): Currently selected value to display
        """
        label_offset = int(Typography.BODY_MEDIUM * 1.5)
        draw_text(self.screen, label, (rect.x, rect.y - label_offset),
                  Typography.BODY_MEDIUM, Colors.TEXT_DARK, True)
        pygame.draw.rect(self.screen, Colors.SECONDARY, rect, border_radius=5)
        pygame.draw.rect(self.screen, Colors.BORDER, rect, 2, border_radius=5)

        draw_text(self.screen, "<", (rect.x + 30, rect.centery),
                  Typography.BODY_LARGE, Colors.TEXT_LIGHT, True, True)
        draw_text(self.screen, ">", (rect.right - 30, rect.centery),
                  Typography.BODY_LARGE, Colors.TEXT_LIGHT, True, True)
        draw_text(self.screen, value, rect.center,
                  Typography.BODY_MEDIUM, Colors.TEXT_DARK, False, True)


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
        """
        Load and scale character profile images.

        Loads character images from assets and scales them according to screen size
        while maintaining aspect ratio. Creates click detection areas for each character.
        """
        try:
            base_size = min(SCREEN_WIDTH, SCREEN_HEIGHT)
            base_width = int(base_size * 0.35)
            target_height = int(base_width * 16 / 9)

            max_width = 700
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

            self.ana_rect = self.ana_image.get_rect(
                center=(center_x - separation // 2, center_y + 80))
            self.david_rect = self.david_image.get_rect(
                center=(center_x + separation // 2, center_y + 80))

            self.images_loaded = True
            self.separation = separation
        except Exception as e:
            print(f"Error cargando imagenes de personajes: {e}")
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
                  (center_x, int(SCREEN_HEIGHT * 0.18)),
                  Typography.BODY_MEDIUM, Colors.TEXT_DARK, False, True)

        if self.images_loaded:
            mouse_pos = pygame.mouse.get_pos()
            ana_hovered = self.ana_rect.collidepoint(mouse_pos)
            david_hovered = self.david_rect.collidepoint(mouse_pos)

            draw_text(self.screen, "ANA",
                      (center_x - self.separation // 2, self.ana_rect.top - 30),
                      Typography.HEADING, Colors.PRIMARY, True, True)
            draw_text(self.screen, "DAVID",
                      (center_x + self.separation // 2, self.david_rect.top - 30),
                      Typography.HEADING, Colors.PRIMARY, True, True)

            ana_color = Colors.BUTTON_ACTIVE if ana_hovered else Colors.BORDER
            david_color = Colors.BUTTON_ACTIVE if david_hovered else Colors.BORDER
            pygame.draw.rect(self.screen, ana_color,
                             self.ana_rect.inflate(15, 15), 3, border_radius=12)
            pygame.draw.rect(self.screen, david_color,
                             self.david_rect.inflate(15, 15), 3, border_radius=12)

            self.screen.blit(self.ana_image, self.ana_rect)
            self.screen.blit(self.david_image, self.david_rect)

            if ana_hovered:
                overlay = pygame.Surface(
                    (self.ana_rect.width, self.ana_rect.height), pygame.SRCALPHA)
                overlay.fill((26, 115, 191, 30))
                self.screen.blit(overlay, self.ana_rect)
            if david_hovered:
                overlay = pygame.Surface(
                    (self.david_rect.width, self.david_rect.height), pygame.SRCALPHA)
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
        video_type (str, optional): Type of video to show ('intro', 'formularios',
            'intro_cuestionarios', 'intro_entrevista', or 'question')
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

        self.video_player = None
        if show_video and selected_character:
            video_w = int(SCREEN_WIDTH * 0.3)
            video_h = int(SCREEN_HEIGHT * 0.7)
            self.video_player = VideoPlayer(
                int(SCREEN_WIDTH * 0.1), int(SCREEN_HEIGHT * 0.15), video_w, video_h)

            video_path = None
            audio_path = None

            try:
                if video_type == 'intro':
                    video_path = Assets.CHARACTERS[selected_character]['intro_video']
                    audio_path = Assets.CHARACTERS[selected_character]['intro_audio']
                    srt_path   = Assets.CHARACTERS[selected_character]['intro_srt']
                elif video_type == 'formularios':
                    video_path = Assets.CHARACTERS[selected_character]['formularios_video']
                    audio_path = Assets.CHARACTERS[selected_character]['formularios_audio']
                    srt_path   = Assets.CHARACTERS[selected_character]['formularios_srt']
                elif video_type == 'intro_cuestionarios':
                    video_path = Assets.CHARACTERS[selected_character]['intro_cuestionarios_video']
                    audio_path = Assets.CHARACTERS[selected_character]['intro_cuestionarios_audio']
                    srt_path   = Assets.CHARACTERS[selected_character]['intro_cuestionarios_srt']
                elif video_type == 'intro_entrevista':
                    video_path = Assets.CHARACTERS[selected_character]['intro_entrevista_video']
                    audio_path = Assets.CHARACTERS[selected_character]['intro_entrevista_audio']
                    srt_path   = Assets.CHARACTERS[selected_character]['intro_entrevista_srt']
                elif video_type == 'question' and video_key:
                    video_path = Assets.CHARACTERS[selected_character]['videos'][video_key]
                    audio_path = Assets.CHARACTERS[selected_character]['audios'][video_key]
                    srt_path   = Assets.CHARACTERS[selected_character]['srts'][video_key]

                if video_path and os.path.exists(video_path):
                    self.video_player.load_video(video_path, audio_path, srt_path)
                else:
                    print(f"InfoScreen: video not found at {video_path}. Continuing without video.")
                    self.video_player = None
            except Exception as e:
                print(f"InfoScreen: error loading video: {e}. Continuing without video.")
                self.video_player = None

        center_x = SCREEN_WIDTH // 2
        button_x = int(SCREEN_WIDTH * 0.61) if self.video_player else center_x - 100
        self.button = Button(button_x, int(SCREEN_HEIGHT * 0.8), 200, 60,
                             button_text, Typography.BODY_MEDIUM)

        self.replay_button = None
        if show_video and self.video_player:
            replay_x = int(SCREEN_WIDTH * 0.1) + int(SCREEN_WIDTH * 0.3) // 2 - 100
            replay_y = int(SCREEN_HEIGHT * 0.88)
            self.replay_button = Button(replay_x, replay_y, 200, 50,
                                        "Reproducir", Typography.BODY_SMALL)

        # Buttons are locked until the avatar video finishes for the first time.
        # If there is no video, unlock immediately.
        self.buttons_unlocked = self.video_player is None

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                if self.video_player:
                    self.video_player.stop()
                pygame.quit()
                sys.exit()

            if event.type == MOUSEBUTTONDOWN:
                if self.buttons_unlocked and self.button.check_click(event.pos):
                    if self.video_player:
                        self.video_player.stop()
                    self.running = False

                if self.replay_button and self.replay_button.check_click(event.pos):
                    if self.video_player:
                        self.video_player.restart()

    def update(self):
        if self.video_player:
            self.video_player.update()
            if self.video_player.has_ended and not self.buttons_unlocked:
                self.buttons_unlocked = True

        if self.buttons_unlocked:
            self.button.check_hover(pygame.mouse.get_pos())

        if self.replay_button:
            self.replay_button.check_hover(pygame.mouse.get_pos())

    def draw(self):
        self.screen.fill(Colors.BACKGROUND)

        if self.video_player:
            self.video_player.draw(self.screen)

            if self.video_player.has_ended and self.replay_button:
                self.replay_button.draw(self.screen)

            content_x = int(SCREEN_WIDTH * 0.68)
            card_w = int(SCREEN_WIDTH * 0.45)
        else:
            content_x = SCREEN_WIDTH // 2
            card_w = int(SCREEN_WIDTH * 0.5)

        card_h = int(SCREEN_HEIGHT * 0.6)
        card_rect = draw_card(self.screen, content_x - card_w // 2,
                              int(SCREEN_HEIGHT * 0.15), card_w, card_h)

        y_pos = card_rect.y + 40

        draw_text(self.screen, self.title, (content_x, y_pos),
                  Typography.TITLE, Colors.PRIMARY, True, True)
        y_pos += Typography.TITLE + 30

        if self.subtitle:
            draw_text(self.screen, self.subtitle, (content_x, y_pos),
                      Typography.HEADING, Colors.TEXT_DARK, True, True)
            y_pos += Typography.HEADING + 20

        if self.body:
            draw_multiline_text(self.screen, self.body, (content_x, y_pos),
                                Typography.BODY_MEDIUM, card_w - 60,
                                Colors.TEXT_DARK, False, True)

        if self.progress is not None:
            progress_bar = ProgressBar(SCREEN_WIDTH // 2 - 200,
                                       int(SCREEN_HEIGHT * 0.77), 400, 25)
            progress_bar.update(self.progress)
            progress_bar.draw(self.screen)

        if self.buttons_unlocked:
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
        self.measure_type = measure_type
        self.responses = []
        self.current_item = 0
        self.selected_option = None
        self.option_selected_time = 0

        self.create_option_buttons()

    def create_option_buttons(self):
        """Create the response option buttons for the Likert scale."""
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
                        for j, btn in enumerate(self.option_buttons):
                            btn.is_active = (j == i)

    def update(self):
        mouse_pos = pygame.mouse.get_pos()
        for button in self.option_buttons:
            button.check_hover(mouse_pos)

        if self.selected_option is not None:
            if pygame.time.get_ticks() - self.option_selected_time >= 300:
                self.save_response()

                if self.current_item + 1 < len(self.items):
                    self.next_item()
                else:
                    self.result = self.responses
                    self.running = False

    def save_response(self):
        """Save the current item response to the data manager."""
        item_text = self.items[self.current_item]
        response_text = self.options[self.selected_option]

        if self.measure_type == 'PHQ9':
            self.data_manager.add_phq9_response(
                self.current_item + 1, item_text, response_text, self.selected_option)
        elif self.measure_type == 'GAD7':
            self.data_manager.add_gad7_response(
                self.current_item + 1, item_text, response_text, self.selected_option)

        self.responses.append(self.selected_option)

    def next_item(self):
        """Advance to the next questionnaire item and reset selection state."""
        self.current_item += 1
        self.selected_option = None
        self.option_selected_time = 0
        for btn in self.option_buttons:
            btn.is_active = False

    def draw(self):
        self.screen.fill(Colors.BACKGROUND)

        card_w = int(SCREEN_WIDTH * 0.7)
        card_h = int(SCREEN_HEIGHT * 0.5)
        card_rect = draw_card(self.screen, (SCREEN_WIDTH - card_w) // 2,
                              int(SCREEN_HEIGHT * 0.1), card_w, card_h)

        draw_text(self.screen, f"Pregunta {self.current_item + 1} de {len(self.items)}",
                  (SCREEN_WIDTH // 2, card_rect.y + 30),
                  Typography.BODY_MEDIUM, Colors.PRIMARY, True, True)

        context_text = (
            "\n Durante las ultimas 2 semanas, "
            "que tan seguido ha tenido molestias debido a:"
        )
        draw_multiline_text(self.screen, context_text,
                            (SCREEN_WIDTH // 2, card_rect.y + 70),
                            Typography.BODY_SMALL, card_w - 100,
                            Colors.TEXT_LIGHT, True, True)

        draw_multiline_text(self.screen, self.items[self.current_item],
                            (SCREEN_WIDTH // 2, card_rect.y + 130),
                            Typography.BODY_MEDIUM, card_w - 100,
                            Colors.TEXT_DARK, True, True)

        draw_text(self.screen, "Selecciona una opción:",
                  (SCREEN_WIDTH // 2, int(SCREEN_HEIGHT * 0.53)),
                  Typography.BODY_MEDIUM, Colors.TEXT_DARK, True, True)

        for button in self.option_buttons:
            button.draw(self.screen)


class InterviewScreen(BaseScreen):
    """
    Screen for recording interview responses with short-response standardization.

    This screen manages the video interview process, including video playback of
    questions and recording of participant responses. It coordinates audio and video
    recording and provides visual feedback throughout the session.

    Recording strategy (part-based):
        All recordings are written to discrete numbered part files rather than
        directly to the final output paths. This ensures that every source file
        consumed by the merge functions is fully closed before the merge begins,
        eliminating the frame-corruption artifacts that occur when reading a file
        immediately after writing it.

        - Without followup: one part (_part1) is written, then renamed to the
          final path. No merge is performed.
        - With followup: two parts (_part1, _part2) are written sequentially,
          then merged into the final path. Both part files are deleted afterward
          only if both merges succeeded.

        In both cases, extract_features.py sees only the final files
        audio_Q{NN}.wav and video_Q{NN}.avi.

    Followup protocol:
        If the initial response duration is below Protocol.MIN_RESPONSE_DURATION,
        the avatar delivers a standardized neutral prompt (followup video/audio)
        inviting the participant to elaborate. A second recording is then captured.
        The prompt is triggered at most once per question.

    Args:
        screen (pygame.Surface): The main display surface
        question_num (int): Current question number (1 to 4)
        question_text (str): Text of the current question
        data_manager (DataManager): Instance for data persistence
        selected_character (str): Name of the selected interviewer character

    Attributes:
        question_num (int): Question number
        question_text (str): Question content
        data_manager (DataManager): Data manager instance
        selected_character (str): Character name
        state (str): Current screen state:
            'countdown'          - Pre-question countdown timer
            'preparation'        - Question video playback and record button
            'recording'          - Initial recording in progress
            'followup'           - Followup prompt video and record button
            'followup_recording' - Extended recording in progress
        audio_file (str): Final output path for the audio file
        video_file (str): Final output path for the video file
        part1_audio (str): Path for the initial recording audio part
        part1_video (str): Path for the initial recording video part
        part2_audio (str): Path for the followup recording audio part
        part2_video (str): Path for the followup recording video part
        countdown (int): Countdown timer value
        countdown_timer (int): Countdown timestamp
        recording (bool): Whether a recording is currently in progress
        start_time (int): Current recording phase start timestamp
        duration (float): Accumulated response duration across all parts in seconds
        followup_applied (bool): Whether the followup protocol was triggered
        audio_recorder (AudioRecorder): Audio recording handler (set before each phase)
        video_recorder (VideoRecorder): Video recording handler (set before each phase)
        video_player (VideoPlayer): Video playback handler
        record_button (Button): Start recording button
        stop_button (Button): Stop recording button
        replay_button (Button): Replay video button
        skip_button (Button or None): Skip button, present only for question 4
    """
    def __init__(self, screen, question_num, question_text, data_manager, selected_character):
        super().__init__(screen)
        self.question_num = question_num
        self.question_text = question_text
        self.data_manager = data_manager
        self.selected_character = selected_character
        self.state = 'countdown' if question_num > 1 else 'preparation'

        base_folder = f"data/{data_manager.participant_id}_{data_manager.timestamp}"

        # Final output paths consumed by extract_features.py
        self.audio_file = f"{base_folder}/audio/audio_Q{question_num:02d}.wav"
        self.video_file = f"{base_folder}/video/video_Q{question_num:02d}.avi"

        # Part files written during each recording phase.
        # These are the only files written by the recorders; the final output
        # paths are populated only by rename (no followup) or merge (followup).
        self.part1_audio = f"{base_folder}/audio/audio_Q{question_num:02d}_part1.wav"
        self.part1_video = f"{base_folder}/video/video_Q{question_num:02d}_part1.avi"
        self.part2_audio = f"{base_folder}/audio/audio_Q{question_num:02d}_part2.wav"
        self.part2_video = f"{base_folder}/video/video_Q{question_num:02d}_part2.avi"

        self.countdown = 3
        self.countdown_timer = pygame.time.get_ticks()
        self.recording = False
        self.start_time = 0
        self.duration = 0
        self.followup_applied = False

        # Recorder instances are created fresh at the start of each recording
        # phase to point at the correct part file path.
        self.audio_recorder = None
        self.video_recorder = None

        self.video_player = None
        if self.state == 'preparation':
            self.setup_video_player('question')

        # Button layout
        button_y = int(SCREEN_HEIGHT * 0.75)

        # Question 4 includes an OMITIR button alongside the record button
        if self.question_num == 4:
            button_width = 250
            button_height = 70
            spacing = 30
            center_x = int(SCREEN_WIDTH * 0.725)
            total_width = (button_width * 2) + spacing
            start_x = center_x - (total_width // 2)

            self.record_button = Button(
                start_x, button_y, button_width, button_height,
                "INICIAR GRABACIÓN", Typography.BODY_MEDIUM)
            self.skip_button = Button(
                start_x + button_width + spacing, button_y, button_width, button_height,
                "OMITIR", Typography.BODY_MEDIUM)
        else:
            self.record_button = Button(
                int(SCREEN_WIDTH * 0.725) - 125, button_y, 250, 70,
                "INICIAR GRABACIÓN", Typography.BODY_MEDIUM)
            self.skip_button = None

        self.stop_button = Button(
            SCREEN_WIDTH // 2 - 100, int(SCREEN_HEIGHT * 0.75), 200, 70,
            "TERMINAR", Typography.BODY_MEDIUM)
        self.replay_button = Button(
            int(SCREEN_WIDTH * 0.1) + int(SCREEN_WIDTH * 0.3) // 2 - 100,
            int(SCREEN_HEIGHT * 0.88),
            200, 50,
            "Reproducir", Typography.BODY_SMALL)

        # Buttons are locked until the question video finishes for the first time.
        self.buttons_unlocked = False

    # ------------------------------------------------------------------
    # Video player management
    # ------------------------------------------------------------------

    def setup_video_player(self, mode):
        """
        Configure the video player for the specified playback mode.

        Stops and releases any existing player before creating a new instance
        with the appropriate asset. Called at the start of the preparation
        phase and at the start of the followup phase.

        Args:
            mode (str): Playback mode. Accepted values:
                'question' - Load the question video for the current question number.
                'followup' - Load the standardized followup prompt video.
        """
        if self.video_player:
            self.video_player.stop()
            self.video_player = None

        video_w = int(SCREEN_WIDTH * 0.3)
        video_h = int(SCREEN_HEIGHT * 0.7)
        player = VideoPlayer(
            int(SCREEN_WIDTH * 0.1), int(SCREEN_HEIGHT * 0.15), video_w, video_h)

        if mode == 'question':
            video_key  = f'q{self.question_num}'
            video_path = Assets.CHARACTERS[self.selected_character]['videos'][video_key]
            audio_path = Assets.CHARACTERS[self.selected_character]['audios'][video_key]
            srt_path   = Assets.CHARACTERS[self.selected_character]['srts'][video_key]
        elif mode == 'followup':
            video_path = Assets.CHARACTERS[self.selected_character]['followup_video']
            audio_path = Assets.CHARACTERS[self.selected_character]['followup_audio']
            srt_path   = Assets.CHARACTERS[self.selected_character]['followup_srt']
        else:
            print(f"setup_video_player: unknown mode '{mode}'.")
            return

        if os.path.exists(video_path):
            player.load_video(video_path, audio_path, srt_path)
            self.video_player = player
        else:
            print(f"setup_video_player: asset not found: {video_path}. Continuing without video.")
            self.video_player = None

    # ------------------------------------------------------------------
    # Recording phase: initial response
    # ------------------------------------------------------------------

    def start_recording(self):
        """
        Begin the initial participant response recording.

        Creates fresh recorder instances targeting the part1 file paths,
        transitions to the 'recording' state, and stops the question video.
        """
        from recorders import AudioRecorder, VideoRecorder

        self.state = 'recording'
        self.recording = True
        self.start_time = pygame.time.get_ticks()

        if self.video_player:
            self.video_player.stop()

        self.audio_recorder = AudioRecorder(self.part1_audio)
        self.video_recorder = VideoRecorder(self.part1_video)
        self.audio_recorder.start_recording()
        self.video_recorder.start_recording()

    def stop_initial_recording(self):
        """
        Stop the initial recording and evaluate response duration.

        Stops both recorders and measures the duration. If the duration is
        below Protocol.MIN_RESPONSE_DURATION, the followup protocol is
        triggered and part1 files remain on disk pending a future merge.
        Otherwise, part1 files are renamed to the final output paths and
        the question is finalized.
        """
        self.recording = False
        self.audio_recorder.stop_recording()
        self.video_recorder.stop_recording()
        self.duration = (pygame.time.get_ticks() - self.start_time) / 1000.0

        if self.duration < Protocol.MIN_RESPONSE_DURATION:
            print(
                f"InterviewScreen Q{self.question_num}: initial duration {self.duration:.1f}s "
                f"is below threshold ({Protocol.MIN_RESPONSE_DURATION}s). "
                f"Triggering followup protocol."
            )
            self._enter_followup_state()
        else:
            self._promote_part1_to_final()
            self._finalize_response(followup_applied=False)

    def _promote_part1_to_final(self):
        """
        Rename part1 files to the final output paths.

        Used when no followup was triggered. A rename avoids an unnecessary
        read-write cycle and eliminates any risk of corruption from reading
        a freshly written file.
        """
        for src, dst in (
            (self.part1_audio, self.audio_file),
            (self.part1_video, self.video_file),
        ):
            if os.path.exists(src):
                try:
                    if os.path.exists(dst):
                        os.remove(dst)
                    os.rename(src, dst)
                except Exception as e:
                    print(f"_promote_part1_to_final: could not rename {src} to {dst}: {e}")

    # ------------------------------------------------------------------
    # Recording phase: followup response
    # ------------------------------------------------------------------

    def _enter_followup_state(self):
        """
        Transition to the followup prompt state.

        Loads the followup avatar video and sets the state to 'followup'.
        Part1 files remain on disk until the merge phase completes.
        """
        self.followup_applied = True
        self.buttons_unlocked = False  # Lock again until followup video finishes
        self.setup_video_player('followup')
        self.state = 'followup'

    def start_followup_recording(self):
        """
        Begin the extended response recording after the followup prompt.

        Creates fresh recorder instances targeting the part2 file paths
        and transitions to the 'followup_recording' state.
        """
        from recorders import AudioRecorder, VideoRecorder

        self.state = 'followup_recording'
        self.recording = True
        self.start_time = pygame.time.get_ticks()

        if self.video_player:
            self.video_player.stop()

        self.audio_recorder = AudioRecorder(self.part2_audio)
        self.video_recorder = VideoRecorder(self.part2_video)
        self.audio_recorder.start_recording()
        self.video_recorder.start_recording()

    def stop_followup_recording(self):
        """
        Stop the followup recording, launch the merge in a background thread,
        and finalize the response immediately without waiting for the merge.

        Both recorders are fully stopped before the merge thread is started,
        ensuring all part files are closed and flushed to disk. The merge runs
        concurrently while the session advances to the next screen. Part files
        are removed by the background thread only if both merges succeed.
        """
        import threading
        from recorders import merge_audio_files, merge_video_files

        self.recording = False
        self.audio_recorder.stop_recording()
        self.video_recorder.stop_recording()

        extension_duration = (pygame.time.get_ticks() - self.start_time) / 1000.0
        self.duration += extension_duration

        # Capture all paths in local variables so the thread does not depend
        # on the InterviewScreen instance remaining alive.
        q_num        = self.question_num
        part1_audio  = self.part1_audio
        part2_audio  = self.part2_audio
        audio_file   = self.audio_file
        part1_video  = self.part1_video
        part2_video  = self.part2_video
        video_file   = self.video_file

        def _merge_in_background():
            audio_ok = merge_audio_files(part1_audio, part2_audio, audio_file)
            if audio_ok:
                print(f"InterviewScreen Q{q_num}: audio merged successfully.")
            else:
                print(
                    f"InterviewScreen Q{q_num}: audio merge failed. "
                    f"Part files preserved for recovery."
                )

            video_ok = merge_video_files(part1_video, part2_video, video_file)
            if video_ok:
                print(f"InterviewScreen Q{q_num}: video merged successfully.")
            else:
                print(
                    f"InterviewScreen Q{q_num}: video merge failed. "
                    f"Part files preserved for recovery."
                )

            if audio_ok and video_ok:
                for path in (part1_audio, part1_video, part2_audio, part2_video):
                    if os.path.exists(path):
                        try:
                            os.remove(path)
                        except Exception as e:
                            print(f"_merge_in_background: could not remove {path}: {e}")
            else:
                print(
                    f"InterviewScreen Q{q_num}: one or more merges failed. "
                    f"Skipping cleanup to preserve recovery data."
                )

        merge_thread = threading.Thread(target=_merge_in_background, daemon=True)
        merge_thread.start()

        self._finalize_response(followup_applied=True)

    def _cleanup_part_files(self):
        """
        Delete all part files for the current question.

        Called only after both audio and video merges have succeeded.
        Missing files are silently ignored; other removal errors are logged
        without raising so the session can continue normally.
        """
        for path in (self.part1_audio, self.part1_video,
                     self.part2_audio, self.part2_video):
            if os.path.exists(path):
                try:
                    os.remove(path)
                except Exception as e:
                    print(f"_cleanup_part_files: could not remove {path}: {e}")

    # ------------------------------------------------------------------
    # Common finalization
    # ------------------------------------------------------------------

    def _finalize_response(self, followup_applied):
        """
        Register the completed response with the data manager and show confirmation.

        Common exit path for both the normal and followup recording flows.

        Args:
            followup_applied (bool): Whether the followup protocol was applied
                for this question.
        """
        self.data_manager.add_interview_response(
            self.question_num,
            self.question_text,
            self.duration,
            f"audio/audio_Q{self.question_num:02d}.wav",
            f"video/video_Q{self.question_num:02d}.avi",
            followup_applied=followup_applied
        )
        self.state = 'completed'
        self.show_completion_message()

    def skip_question(self):
        """
        Skip question 4, which is designated as optional in the protocol.

        Registers the question as omitted without triggering the followup
        protocol. Only reachable when self.skip_button is not None, which
        occurs exclusively for question 4.
        """
        if self.video_player:
            self.video_player.stop()

        self.data_manager.add_interview_response(
            self.question_num,
            self.question_text,
            0,
            "OMITIDA",
            "OMITIDA",
            followup_applied=False
        )
        self.state = 'completed'
        self.running = False

    def show_completion_message(self):
        """Display the recording confirmation screen and exit the interview screen."""
        progress = self.question_num / len(Questionnaires.INTERVIEW_QUESTIONS)
        confirmation = InfoScreen(
            self.screen,
            "Grabación completada",
            "Respuesta guardada con éxito",
            "Tu respuesta ha sido registrada correctamente.",
            "CONTINUAR",
            progress=progress
        )
        confirmation.run()
        self.running = False

    # ------------------------------------------------------------------
    # Event handling, update, and draw
    # ------------------------------------------------------------------

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                if self.video_player:
                    self.video_player.stop()
                if self.recording and self.audio_recorder:
                    self.audio_recorder.stop_recording()
                    self.video_recorder.stop_recording()
                pygame.quit()
                sys.exit()

            if event.type == MOUSEBUTTONDOWN:
                if self.state == 'preparation':
                    if self.replay_button.check_click(event.pos):
                        if self.video_player:
                            self.video_player.restart()
                    elif self.buttons_unlocked and self.record_button.check_click(event.pos):
                        self.start_recording()
                    elif self.buttons_unlocked and self.skip_button and self.skip_button.check_click(event.pos):
                        self.skip_question()

                elif self.state == 'recording':
                    if self.stop_button.check_click(event.pos):
                        self.stop_initial_recording()

                elif self.state == 'followup':
                    if self.replay_button.check_click(event.pos):
                        if self.video_player:
                            self.video_player.restart()
                    elif self.buttons_unlocked and self.record_button.check_click(event.pos):
                        self.start_followup_recording()

                elif self.state == 'followup_recording':
                    if self.stop_button.check_click(event.pos):
                        self.stop_followup_recording()

    def update(self):
        current_time = pygame.time.get_ticks()

        if self.state == 'countdown':
            if current_time - self.countdown_timer >= 1000:
                self.countdown -= 1
                self.countdown_timer = current_time
                if self.countdown <= 0:
                    self.state = 'preparation'
                    self.setup_video_player('question')

        elif self.state == 'preparation':
            if self.video_player:
                self.video_player.update()
                if self.video_player.has_ended and not self.buttons_unlocked:
                    self.buttons_unlocked = True
            elif not self.buttons_unlocked:
                self.buttons_unlocked = True

            if self.buttons_unlocked:
                self.record_button.check_hover(pygame.mouse.get_pos())
                self.replay_button.check_hover(pygame.mouse.get_pos())
                if self.skip_button:
                    self.skip_button.check_hover(pygame.mouse.get_pos())

        elif self.state == 'recording':
            self.duration = (current_time - self.start_time) / 1000.0
            self.stop_button.check_hover(pygame.mouse.get_pos())
            if self.duration >= 3600:
                self.stop_initial_recording()

        elif self.state == 'followup':
            if self.video_player:
                self.video_player.update()
                if self.video_player.has_ended and not self.buttons_unlocked:
                    self.buttons_unlocked = True
            elif not self.buttons_unlocked:
                self.buttons_unlocked = True

            if self.buttons_unlocked:
                self.record_button.check_hover(pygame.mouse.get_pos())
                self.replay_button.check_hover(pygame.mouse.get_pos())

        elif self.state == 'followup_recording':
            current_extension = (current_time - self.start_time) / 1000.0
            self.stop_button.check_hover(pygame.mouse.get_pos())
            if current_extension >= 3600:
                self.stop_followup_recording()

    def draw(self):
        self.screen.fill(Colors.BACKGROUND)

        if self.state == 'countdown':
            self.draw_countdown()
        elif self.state == 'preparation':
            self.draw_preparation()
        elif self.state == 'recording':
            self.draw_recording()
        elif self.state == 'followup':
            self.draw_followup()
        elif self.state == 'followup_recording':
            self.draw_followup_recording()

    def draw_countdown(self):
        """Render the pre-question countdown screen."""
        draw_text(self.screen, f"Preparando pregunta {self.question_num}...",
                  (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30),
                  Typography.HEADING, Colors.TEXT_DARK, True, True)
        draw_text(self.screen, f"{self.countdown}",
                  (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30),
                  Typography.TITLE, Colors.PRIMARY, True, True)

    def draw_preparation(self):
        """
        Render the question preparation screen.

        Displays the question video on the left panel and the question text
        in a card on the right panel, with the record button and, for
        question 4, the skip button.
        """
        if self.video_player:
            self.video_player.draw(self.screen)
            if self.video_player.has_ended or not self.video_player.playing:
                self.replay_button.draw(self.screen)

        card_w = int(SCREEN_WIDTH * 0.45)
        card_h = int(SCREEN_HEIGHT * 0.5)
        card_rect = draw_card(self.screen, int(SCREEN_WIDTH * 0.5),
                              int(SCREEN_HEIGHT * 0.2), card_w, card_h)

        content_x = int(SCREEN_WIDTH * 0.725)
        y_pos = card_rect.y + 40

        draw_text(self.screen, f"Pregunta {self.question_num}", (content_x, y_pos),
                  Typography.TITLE, Colors.PRIMARY, True, True)
        y_pos += Typography.TITLE + 30

        y_after_question = draw_multiline_text(self.screen, self.question_text, (content_x, y_pos),
                            Typography.BODY_MEDIUM, card_w - 60,
                            Colors.TEXT_DARK, False, True)

        # For Q4 only: show the OMITIR hint in the preparation state
        if self.question_num == 4:
            hint = "Si no deseas agregar nada más, puedes presionar el botón 'OMITIR'"
            draw_multiline_text(self.screen, hint,
                                (content_x, y_after_question + 15),
                                Typography.BODY_SMALL, card_w - 60,
                                Colors.TEXT_LIGHT, False, True)

        if self.buttons_unlocked:
            self.record_button.draw(self.screen)

        if self.buttons_unlocked and self.skip_button:
            self.skip_button.draw(self.screen)

    def draw_recording(self):
        """Render the active initial recording screen with blinking indicator and timer."""
        card_w = int(SCREEN_WIDTH * 0.6)
        card_h = int(SCREEN_HEIGHT * 0.5)
        card_rect = draw_card(self.screen, (SCREEN_WIDTH - card_w) // 2,
                              int(SCREEN_HEIGHT * 0.15), card_w, card_h)

        draw_text(self.screen, f"Pregunta {self.question_num}",
                  (SCREEN_WIDTH // 2, card_rect.y + 40),
                  Typography.TITLE, Colors.PRIMARY, True, True)

        draw_multiline_text(self.screen, self.question_text,
                            (SCREEN_WIDTH // 2, card_rect.y + 100),
                            Typography.BODY_MEDIUM, card_w - 80,
                            Colors.TEXT_DARK, False, True)

        blink = int(pygame.time.get_ticks() / 500) % 2 == 0
        record_color = Colors.SUCCESS if blink else (128, 204, 153)
        draw_text(self.screen, "GRABANDO",
                  (SCREEN_WIDTH // 2, card_rect.bottom - 120),
                  Typography.BODY_LARGE, record_color, True, True)

        minutes = int(self.duration) // 60
        seconds = int(self.duration) % 60
        draw_text(self.screen, f"{minutes:02d}:{seconds:02d}",
                  (SCREEN_WIDTH // 2, card_rect.bottom - 70),
                  Typography.HEADING, Colors.TEXT_DARK, True, True)

        self.stop_button.draw(self.screen)

    def draw_followup(self):
        """
        Render the followup prompt screen.

        Mirrors the layout of draw_preparation(): avatar video on the left,
        question card on the right. The card is taller than the preparation
        card to accommodate both the original question text and the followup
        prompt, which are separated by a thin divider line inside the card.
        """
        if self.video_player:
            self.video_player.draw(self.screen)
            if self.video_player.has_ended or not self.video_player.playing:
                self.replay_button.draw(self.screen)

        card_w = int(SCREEN_WIDTH * 0.45)
        card_h = int(SCREEN_HEIGHT * 0.5)
        card_rect = draw_card(self.screen, int(SCREEN_WIDTH * 0.5),
                              int(SCREEN_HEIGHT * 0.2), card_w, card_h)

        content_x = int(SCREEN_WIDTH * 0.725)
        y_pos = card_rect.y + 40

        draw_text(self.screen, f"Pregunta {self.question_num}", (content_x, y_pos),
                  Typography.TITLE, Colors.PRIMARY, True, True)
        y_pos += Typography.TITLE + 40

        draw_multiline_text(self.screen, Protocol.FOLLOWUP_PROMPT_TEXT,
                            (content_x, y_pos),
                            Typography.BODY_MEDIUM, card_w - 60,
                            Colors.PRIMARY, False, True)

        # In followup state the skip button is never shown, so center the
        # record button regardless of question number.
        if self.buttons_unlocked:
            btn = self.record_button
            centered_x = int(SCREEN_WIDTH * 0.725) - btn.rect.width // 2
            original_x = btn.rect.x
            btn.rect.x = centered_x
            btn.draw(self.screen)
            btn.rect.x = original_x

    def draw_followup_recording(self):
        """
        Render the active followup recording screen.

        Identical layout to draw_recording() but the title indicates this is
        the continuation phase so researchers can distinguish it in observations.
        The timer displays the total accumulated duration including the initial
        response.
        """
        card_w = int(SCREEN_WIDTH * 0.6)
        card_h = int(SCREEN_HEIGHT * 0.5)
        card_rect = draw_card(self.screen, (SCREEN_WIDTH - card_w) // 2,
                              int(SCREEN_HEIGHT * 0.15), card_w, card_h)

        draw_text(self.screen, f"Pregunta {self.question_num} - Continuación",
                  (SCREEN_WIDTH // 2, card_rect.y + 40),
                  Typography.TITLE, Colors.PRIMARY, True, True)

        draw_multiline_text(self.screen, self.question_text,
                            (SCREEN_WIDTH // 2, card_rect.y + 100),
                            Typography.BODY_MEDIUM, card_w - 80,
                            Colors.TEXT_DARK, False, True)

        blink = int(pygame.time.get_ticks() / 500) % 2 == 0
        record_color = Colors.SUCCESS if blink else (128, 204, 153)
        draw_text(self.screen, "GRABANDO",
                  (SCREEN_WIDTH // 2, card_rect.bottom - 120),
                  Typography.BODY_LARGE, record_color, True, True)

        # Total duration: initial part already stored in self.duration plus the
        # current extension measured from start_time of this recording phase.
        current_extension = (pygame.time.get_ticks() - self.start_time) / 1000.0
        total_duration = self.duration + current_extension
        minutes = int(total_duration) // 60
        seconds = int(total_duration) % 60
        draw_text(self.screen, f"{minutes:02d}:{seconds:02d}",
                  (SCREEN_WIDTH // 2, card_rect.bottom - 70),
                  Typography.HEADING, Colors.TEXT_DARK, True, True)

        self.stop_button.draw(self.screen)