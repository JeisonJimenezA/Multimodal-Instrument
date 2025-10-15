# Emotional Well-Being Assessment System

A multimodal psychological assessment application built with Python and Pygame for collecting emotional well-being data through video-based interviews and standardized questionnaires (PHQ-9, GAD-7).

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Pygame](https://img.shields.io/badge/pygame-2.5+-orange.svg)](https://www.pygame.org/)

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Quick Start](#quick-start)
- [Requirements](#requirements)
- [Installation](#installation)
- [Project Structure](#project-structure)
- [System Architecture](#system-architecture)
- [Setup](#setup)
- [Usage](#usage)
- [Data Output](#data-output)
- [Configuration](#configuration)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Privacy & Ethics](#privacy--ethics)
- [Contributing](#contributing)
- [License](#license)
- [Citation](#citation)
- [Contact](#contact)

---

## Overview

This system combines qualitative and quantitative data collection methods, featuring virtual interviewers to standardize the assessment process and reduce interviewer bias in psychological research.

**Developed for:** Universidad Tecnológica de Bolívar (UTB)  
**Target Population:** University students (18-30 years)  
**Assessment Duration:** 20-30 minutes

### Key Components

- **Qualitative Data**: 4 open-ended interview questions with audio/video recording
- **Quantitative Data**: PHQ-9 (depression) and GAD-7 (anxiety) questionnaires
- **Virtual Characters**: Ana and David as standardized interviewers
- **Automated Export**: Multi-sheet Excel file with all assessment data

---

## Features

- ✅ **Demographic Collection**: Age, gender, program, semester
- ✅ **Virtual Interviewer**: Choose between two characters
- ✅ **Video-Based Interview**: 4 questions with synchronized video/audio
- ✅ **Response Recording**: Simultaneous audio and video capture
- ✅ **PHQ-9 Assessment**: 9-item depression screening (0-27 scale)
- ✅ **GAD-7 Assessment**: 7-item anxiety screening (0-21 scale)
- ✅ **Progress Tracking**: Visual indicators throughout
- ✅ **Data Export**: Automated Excel generation with 5 sheets

---

## Quick Start

```bash
# Clone repository
git clone https://github.com/your-repo/multimodal-instrument.git
cd multimodal-instrument

# Create and activate virtual environment
python -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure assets path in config.py
# BASE_DIR = r'C:\path\to\your\assets'

# Run application
python main.py
```

---

## Requirements

### System Requirements

- Python 3.8 or higher
- Webcam (for participant video recording)
- Microphone (for participant audio recording)
- Operating System: Windows, Linux, or macOS

### Python Dependencies

```txt
pygame>=2.5.0
opencv-python>=4.8.0
pyaudio>=0.2.13
pandas>=2.0.0
openpyxl>=3.1.0
numpy>=1.24.0
```

---

## Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/your-repo/multimodal-instrument.git
cd multimodal-instrument
```

### Step 2: Create Virtual Environment

```bash
# Windows
python -m venv env
env\Scripts\activate

# Linux/macOS
python3 -m venv env
source env/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### PyAudio Installation (Platform-Specific)

<details>
<summary><b>Click to expand installation instructions by platform</b></summary>

#### Windows
Download the appropriate wheel file from [here](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio), then:
```bash
pip install PyAudio-0.2.13-cp310-cp310-win_amd64.whl
```

#### Linux
```bash
sudo apt-get install portaudio19-dev python3-pyaudio
pip install pyaudio
```

#### macOS
```bash
brew install portaudio
pip install pyaudio
```

</details>

---

## Project Structure

```
multimodal_instrument/
├── main.py                 # Application entry point
├── config.py              # Configuration and constants
├── screens.py             # All screen classes (6 screens)
├── components.py          # Reusable UI widgets
├── data_manager.py        # Data handling and Excel export
├── recorders.py           # Audio/video recording with threading
├── requirements.txt       # Python dependencies
├── README.md             # This file
│
├── assets/               # Multimedia resources (user-provided)
│   ├── Ana/
│   │   ├── Ana.jpg
│   │   ├── intro.mp4
│   │   ├── intro_audio.wav
│   │   ├── q1.mp4, q2.mp4, q3.mp4, q4.mp4
│   │   └── q1_audio.wav, q2_audio.wav, q3_audio.wav, q4_audio.wav
│   └── David/
│       └── (same structure as Ana)
│
└── data/                 # Generated output (auto-created)
    └── UTB_XXX_TIMESTAMP/
        ├── audio/
        │   └── audio_Q01.wav - audio_Q04.wav
        ├── video/
        │   └── video_Q01.avi - video_Q04.avi
        └── datos_experimento_UTB_XXX_TIMESTAMP.xlsx
```

---

## System Architecture

### Architecture Overview

The system follows a **modular MVC-inspired architecture** adapted for Pygame applications:

```mermaid
graph TB
    subgraph Controller
        Main[main.py<br/>Application Controller<br/>- Orchestrates flow<br/>- Screen transitions<br/>- Data persistence]
    end
    
    subgraph Views
        Screens[screens.py<br/>View Classes<br/>- Demographic<br/>- Character<br/>- Info<br/>- Questionnaire<br/>- Interview]
    end
    
    subgraph UIComponents
        Components[components.py<br/>UI Widgets<br/>- Button<br/>- ProgressBar<br/>- VideoPlayer<br/>- Text Helpers]
    end
    
    subgraph Configuration
        Config[config.py<br/>Settings<br/>- Colors<br/>- Typography<br/>- Asset Paths<br/>- Questionnaires]
    end
    
    subgraph DataLayer
        DataManager[data_manager.py<br/>Data Model<br/>- Save responses<br/>- Export Excel<br/>- Manage files]
    end
    
    subgraph Recording
        Recorders[recorders.py<br/>Media Capture<br/>- AudioRecorder<br/>- VideoRecorder<br/>- Threading]
    end
    
    subgraph Resources
        Assets[assets/<br/>Multimedia<br/>- Videos<br/>- Audio files<br/>- Images]
    end
    
    subgraph Output
        Data[data/<br/>Generated Output<br/>- Participant folders<br/>- Audio/Video<br/>- Excel reports]
    end
    
    Main --> Screens
    Main --> DataManager
    Screens --> Components
    Screens --> Config
    Screens --> Assets
    Screens --> Recorders
    DataManager --> Data
    Recorders --> Data
    
    style Main fill:#1a73bf,stroke:#333,stroke-width:2px,color:#fff
    style Screens fill:#26a65b,stroke:#333,stroke-width:2px,color:#fff
    style Components fill:#f39c12,stroke:#333,stroke-width:2px,color:#fff
    style Config fill:#9b59b6,stroke:#333,stroke-width:2px,color:#fff
    style DataManager fill:#e74c3c,stroke:#333,stroke-width:2px,color:#fff
    style Recorders fill:#3498db,stroke:#333,stroke-width:2px,color:#fff
    style Assets fill:#95a5a6,stroke:#333,stroke-width:2px,color:#fff
    style Data fill:#34495e,stroke:#333,stroke-width:2px,color:#fff
```

### Design Principles

1. **Separation of Concerns**: Each module has a single, well-defined responsibility
2. **Screen-Based Flow**: Independent screen classes with their own lifecycle
3. **Centralized Configuration**: All settings, paths, and constants in `config.py`
4. **Reusable Components**: UI widgets shared across multiple screens
5. **Data Integrity**: Automatic participant ID generation and validation

### Module Descriptions

| Module | Responsibility | Key Classes/Functions |
|--------|---------------|----------------------|
| `main.py` | Application controller, orchestrates flow | `main()` |
| `config.py` | Configuration and constants | `Colors`, `Typography`, `Assets`, `Questionnaires` |
| `screens.py` | All UI screens | `BaseScreen`, `DemographicScreen`, `CharacterScreen`, `InfoScreen`, `QuestionnaireScreen`, `InterviewScreen` |
| `components.py` | Reusable UI widgets | `Button`, `ProgressBar`, `VideoPlayer`, `draw_text()`, `draw_card()` |
| `data_manager.py` | Data persistence and export | `DataManager`, `get_next_participant_id()` |
| `recorders.py` | Audio/video recording | `AudioRecorder`, `VideoRecorder` |

---

## Setup

### 1. Prepare Assets

Create the following folder structure with your multimedia files:

```
assets/
├── Ana/
│   ├── Ana.jpg              # Character portrait
│   ├── intro.mp4            # Introduction video
│   ├── intro_audio.wav      # Introduction audio
│   ├── q1.mp4               # Question 1 video
│   ├── q1_audio.wav         # Question 1 audio
│   ├── q2.mp4, q3.mp4, q4.mp4
│   └── q2_audio.wav, q3_audio.wav, q4_audio.wav
└── David/
    └── (same structure)
```

**Asset Requirements:**
- **Videos**: MP4 format (H.264 codec), any resolution
- **Audio**: WAV format (44.1kHz recommended)
- **Images**: JPG or PNG (9:16 aspect ratio recommended)

### 2. Configure Paths

Edit `config.py` and update the base directory:

```python
# Line ~30 in config.py
BASE_DIR = r'C:\path\to\your\assets'
```

### 3. Test Setup

Run the application to verify everything is configured:

```bash
python main.py
```

---

## Usage

### Application Workflow

1. **Demographics** → Enter age, gender, program, semester
2. **Character Selection** → Choose Ana or David
3. **Introduction** → Watch character introduction video
4. **Interview** → Answer 4 open-ended questions (recorded)
5. **PHQ-9** → Complete 9-item depression questionnaire
6. **GAD-7** → Complete 7-item anxiety questionnaire
7. **Completion** → Review summary and export data

### Running the Application

**Fullscreen Mode (Default):**
```bash
python main.py
```

**Windowed Mode (For Testing):**

Edit `config.py`:
```python
# Change this line:
SCREEN = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

# To this:
SCREEN = pygame.display.set_mode((1920, 1080))
```

---

## Data Output

### Output Structure

All participant data is saved to:

```
data/UTB_XXX_TIMESTAMP/
├── audio/
│   ├── audio_Q01.wav
│   ├── audio_Q02.wav
│   ├── audio_Q03.wav
│   └── audio_Q04.wav
├── video/
│   ├── video_Q01.avi
│   ├── video_Q02.avi
│   ├── video_Q03.avi
│   └── video_Q04.avi
└── datos_experimento_UTB_XXX_TIMESTAMP.xlsx
```

### Participant ID Format

- **Pattern**: `UTB_XXX` (e.g., UTB_001, UTB_002)
- **Auto-generated**: System finds next available number
- **Timestamp**: `YYYYMMDD_HHMMSS` (e.g., 20250110_143025)

### Excel File Structure

The Excel file contains **5 sheets**:

<details>
<summary><b>1. Datos_Demograficos</b> (Click to expand)</summary>

| Column | Description |
|--------|-------------|
| ID_Participante | Unique participant ID |
| Timestamp | Assessment timestamp |
| Edad | Age |
| Sexo | Gender |
| Programa | Academic program |
| Semestre | Semester/year |
| Fecha_Registro | Registration date |
| Personaje_Seleccionado | Selected character |

</details>

<details>
<summary><b>2. PHQ9_Respuestas</b> (Click to expand)</summary>

Item-by-item responses for PHQ-9 questionnaire.

| Column | Description |
|--------|-------------|
| Numero_Pregunta | Question number (1-9) |
| Pregunta_Texto | Question text |
| Respuesta_Cruda | Response text |
| Valor_Respuesta | Response value (0-3) |

</details>

<details>
<summary><b>3. GAD7_Respuestas</b> (Click to expand)</summary>

Item-by-item responses for GAD-7 questionnaire (same structure as PHQ-9).

</details>

<details>
<summary><b>4. Entrevista</b> (Click to expand)</summary>

Metadata for each interview question.

| Column | Description |
|--------|-------------|
| Numero_Pregunta | Question number (1-4) |
| Pregunta_Texto | Question text |
| Duracion_Respuesta_Segundos | Response duration |
| Archivo_Audio | Audio file path |
| Archivo_Video | Video file path |
| Personaje_Utilizado | Character used |

</details>

<details>
<summary><b>5. Puntajes_Totales</b> (Click to expand)</summary>

Total scores summary.

| Column | Description |
|--------|-------------|
| PHQ9_Total | Total PHQ-9 score (0-27) |
| GAD7_Total | Total GAD-7 score (0-21) |
| Personaje_Seleccionado | Selected character |

**Clinical Interpretation:**

**PHQ-9 Scores:**
- 0-4: Minimal depression
- 5-9: Mild depression
- 10-14: Moderate depression
- 15-19: Moderately severe
- 20-27: Severe depression

**GAD-7 Scores:**
- 0-4: Minimal anxiety
- 5-9: Mild anxiety
- 10-14: Moderate anxiety
- 15-21: Severe anxiety

</details>

### Recording Formats

- **Audio**: WAV, 44.1kHz, Mono, 16-bit
- **Video**: AVI, 640x480, 30fps, XVID codec

---

## Configuration

### Customizing Colors

Edit `config.py`:

```python
class Colors:
    PRIMARY = (26, 115, 191)      # Main theme color
    BACKGROUND = (242, 245, 250)  # Background color
    SUCCESS = (38, 173, 97)       # Recording indicator
    # Modify as needed
```

### Changing Questions

Edit interview questions:

```python
class Questionnaires:
    INTERVIEW_QUESTIONS = [
        "Your question 1",
        "Your question 2",
        "Your question 3",
        "Your question 4",
    ]
```

Modify questionnaire items:

```python
class Questionnaires:
    PHQ9_ITEMS = [
        "Custom item 1",
        # Add or remove items
    ]
```

### Adjusting Recording Settings

Edit `recorders.py`:

```python
# Audio settings
class AudioRecorder:
    def __init__(self, filename, sample_rate=44100):  # Modify sample rate

# Video settings
class VideoRecorder:
    def __init__(self, filename, fps=30.0):  # Modify FPS
```

---

## Development

### Adding a New Screen

1. Create a new class in `screens.py`:

```python
class NewScreen(BaseScreen):
    def __init__(self, screen, params):
        super().__init__(screen)
        # Initialize components
    
    def handle_events(self):
        # Handle user input
        pass
    
    def update(self):
        # Update logic
        pass
    
    def draw(self):
        # Render UI
        pass
```

2. Use in `main.py`:

```python
new_screen = NewScreen(SCREEN, params)
result = new_screen.run()
```

### Adding a New Character

1. Create asset folder: `assets/NewCharacter/`
2. Add required files (image, videos, audios)
3. Update `config.py`:

```python
class Assets:
    CHARACTERS = {
        'Ana': {...},
        'David': {...},
        'NewCharacter': {
            'image': os.path.join(BASE_DIR, 'NewCharacter', 'NewCharacter.jpg'),
            'intro_video': os.path.join(BASE_DIR, 'NewCharacter', 'intro.mp4'),
            # ... add all paths
        }
    }
```

### Adding a New Questionnaire

1. Add items to `config.py`:

```python
class Questionnaires:
    NEW_SCALE_ITEMS = ["Item 1", "Item 2", ...]
    NEW_SCALE_OPTIONS = ["Never", "Sometimes", "Often", "Always"]
```

2. Use in `main.py`:

```python
new_scale = QuestionnaireScreen(
    SCREEN,
    Questionnaires.NEW_SCALE_ITEMS,
    Questionnaires.NEW_SCALE_OPTIONS,
    "Scale Name",
    data_manager,
    "SCALE_PREFIX"
)
responses = new_scale.run()
```

3. Add method to `data_manager.py`:

```python
def add_new_scale_response(self, question_num, item_text, response_raw, response_value):
    self.new_scale_data.append({...})
```


---

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/YourFeature`
3. Commit changes: `git commit -m 'Add YourFeature'`
4. Push to branch: `git push origin feature/YourFeature`
5. Open a Pull Request

### Guidelines

- Follow existing code style
- Add comments for complex logic
- Test thoroughly before submitting
- Update documentation if needed

---

## License

[MIT License](LICENSE)

Copyright (c) 2025 Universidad Tecnológica de Bolívar

---

## Citation

If you use this system in your research, please cite:

```bibtex
@software{emotional_wellbeing_2025,
  author = {Universidad Tecnológica de Bolívar},
  title = {Emotional Well-Being Assessment System},
  year = {2025},
  publisher = {GitHub},
  url = {https://github.com/your-repo/multimodal-instrument}
}
```

---

## Contact

**Universidad Tecnológica de Bolívar**  
**Email**: jalvear@utb.edu.co  

---