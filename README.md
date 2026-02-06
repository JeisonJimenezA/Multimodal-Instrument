# Emotional Well-Being Assessment System

A multimodal psychological assessment tool combining video-based interviews with standardized questionnaires (PHQ-9, GAD-7) and automated feature extraction for machine learning analysis.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## Overview

System for collecting and analyzing emotional well-being data through virtual interviews, validated questionnaires, and multimodal feature extraction.

**Key Components:**
- Virtual interviewers (Ana & David) for standardized assessment
- PHQ-9 (depression) and GAD-7 (anxiety) questionnaires
- Audio/video recording of interview responses
- Automated feature extraction (facial, acoustic, text)
- Excel export with organized data

**Target:** University students (18-30 years) | **Duration:** 20-30 minutes

---

## System Pipeline

### High-Level Overview

```mermaid
flowchart LR
    A([Start]) --> B[Phase 1:<br/>Data Collection]
    B --> C[(Raw Data:<br/>Audio + Video + Excel)]
    C --> D[Phase 2:<br/>Feature Extraction]
    D --> E[(Processed Features:<br/>CSV + NPY + TXT/PNG)]
    E --> F([Analysis & Results])
    
    style A fill:#2ecc71,stroke:#27ae60,stroke-width:2px,color:#fff
    style B fill:#3498db,stroke:#2980b9,stroke-width:2px,color:#fff
    style C fill:#34495e,stroke:#2c3e50,stroke-width:2px,color:#fff
    style D fill:#e74c3c,stroke:#c0392b,stroke-width:2px,color:#fff
    style E fill:#34495e,stroke:#2c3e50,stroke-width:2px,color:#fff
    style F fill:#2ecc71,stroke:#27ae60,stroke-width:2px,color:#fff
```

---

### Phase 1: Data Collection Pipeline

```mermaid
flowchart TB
    Start([Application Start]) --> Demo[1. Demographic Form<br/>Age, Gender, Program]
    Demo --> Char[2. Character Selection<br/>Ana or David]
    Char --> Intro[3. Introduction Video<br/>Character presentation]
    Intro --> Interview[4. Video Interview<br/>4 open-ended questions]
    Interview --> PHQ9[5. PHQ-9 Questionnaire<br/>Depression screening]
    PHQ9 --> GAD7[6. GAD-7 Questionnaire<br/>Anxiety screening]
    GAD7 --> Save[7. Data Export<br/>Generate Excel report]
    Save --> Output[(Output Folder<br/>UTB_XXX_TIMESTAMP)]
    
    Output --> Audio[audio/<br/>4 WAV files]
    Output --> Video[video/<br/>4 AVI files]
    Output --> Excel[Excel file<br/>5 sheets]
    
    style Start fill:#2ecc71,stroke:#27ae60,stroke-width:2px,color:#fff
    style Demo fill:#3498db,stroke:#2980b9,stroke-width:2px,color:#fff
    style Char fill:#3498db,stroke:#2980b9,stroke-width:2px,color:#fff
    style Intro fill:#3498db,stroke:#2980b9,stroke-width:2px,color:#fff
    style Interview fill:#3498db,stroke:#2980b9,stroke-width:2px,color:#fff
    style PHQ9 fill:#3498db,stroke:#2980b9,stroke-width:2px,color:#fff
    style GAD7 fill:#3498db,stroke:#2980b9,stroke-width:2px,color:#fff
    style Save fill:#9b59b6,stroke:#8e44ad,stroke-width:2px,color:#fff
    style Output fill:#34495e,stroke:#2c3e50,stroke-width:2px,color:#fff
    style Audio fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style Video fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style Excel fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
```

**Duration:** 20-30 minutes per participant

---

### Phase 2: Feature Extraction Pipeline

#### 2.1 Required Extractors

```mermaid
flowchart TB
    Input[(Raw Data<br/>UTB_XXX_TIMESTAMP)] --> Video[video/<br/>4 AVI files]
    Input --> Audio[audio/<br/>4 WAV files]
    
    Video --> OpenFace[OpenFace Extractor<br/>Parallel Processing]
    OpenFace --> Subsample[Subsample to 10 FPS]
    Subsample --> FaceOut[video/<br/>4 CSV files<br/>~700 features/frame]

    Audio --> OpenSmile[OpenSmile Extractor<br/>eGeMAPSv02]
    OpenSmile --> AcousticOut[audio/<br/>CSV files<br/>eGeMAPS + MFCC]

    FaceOut --> Features[(features/ folder)]
    AcousticOut --> Features
    
    style Input fill:#34495e,stroke:#2c3e50,stroke-width:2px,color:#fff
    style Video fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style Audio fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style OpenFace fill:#27ae60,stroke:#229954,stroke-width:2px,color:#fff
    style OpenSmile fill:#27ae60,stroke:#229954,stroke-width:2px,color:#fff
    style Subsample fill:#f39c12,stroke:#d68910,stroke-width:1px
    style FaceOut fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style AcousticOut fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style Features fill:#34495e,stroke:#2c3e50,stroke-width:2px,color:#fff
```

**Features Extracted:**
- **OpenFace**: 35 Facial Action Units + Head Pose + Gaze Direction
- **OpenSmile**: Pitch, Energy, MFCCs, Voice Quality, Prosody

---

#### 2.2 Optional Extractors

```mermaid
flowchart TB
    Input[(features/ folder)] --> Audio[audio/<br/>4 WAV files]
    
    Audio --> W2V[Wav2Vec2<br/>Deep Learning]
    W2V --> W2VFrames[audio/<br/>*_wav2vec_frames.npy<br/>T × 1024]
    W2V --> W2VAgg[audio/<br/>*_wav2vec_aggregated.npy<br/>6144 dimensions]

    Audio --> Whisper[Whisper<br/>Transcription]
    Whisper --> WhisperTXT[transcription/<br/>*_transcription.txt]
    Whisper --> WhisperJSON[transcription/<br/>*_transcription.json<br/>with timestamps]

    Audio --> MelSpec[Mel Spectrogram<br/>Visualization]
    MelSpec --> MelPNG[audio/<br/>*_mel_spectrogram.png<br/>128 mel bands]

    W2VFrames --> Output[(features/ folder)]
    W2VAgg --> Output
    WhisperTXT --> Output
    WhisperJSON --> Output
    MelPNG --> Output
    
    style Input fill:#34495e,stroke:#2c3e50,stroke-width:2px,color:#fff
    style Audio fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style W2V fill:#8e44ad,stroke:#7d3c98,stroke-width:2px,color:#fff
    style Whisper fill:#8e44ad,stroke:#7d3c98,stroke-width:2px,color:#fff
    style MelSpec fill:#8e44ad,stroke:#7d3c98,stroke-width:2px,color:#fff
    style W2VFrames fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style W2VAgg fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style WhisperTXT fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style WhisperJSON fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style MelPNG fill:#95a5a6,stroke:#7f8c8d,stroke-width:1px
    style Output fill:#34495e,stroke:#2c3e50,stroke-width:2px,color:#fff
```

**Optional/Default Features:**
- **Wav2Vec2**: Deep learning embeddings for transfer learning (optional)
- **Whisper**: Spanish text transcription with timestamps (enabled by default)
- **Mel Spectrogram**: Visual audio representation (optional)
- **Feature Synchronizer**: Multimodal alignment with VAD (enabled by default)

**Enable with:** `--use-wav2vec --use-mel-spectrogram` (Whisper enabled by default)

---

### Module Architecture

```mermaid
graph TB
    subgraph Phase1[PHASE 1: Data Collection]
        Main[main.py<br/>Application Controller<br/>Orchestrates workflow]
        Screens[screens.py<br/>6 Screen Classes<br/>UI Management]
        Components[components.py<br/>UI Components<br/>Buttons, Progress, Video]
        Config[config.py<br/>Configuration<br/>Colors, Paths, Questions]
        DataMgr[data_manager.py<br/>Data Management<br/>Storage & Export]
        Recorders[recorders.py<br/>A/V Recording<br/>Threaded Capture]
    end
    
    subgraph Phase2[PHASE 2: Feature Extraction]
        Extract[extract_features.py<br/>Pipeline Coordinator<br/>Batch Processing]
        OF[extractors/openface_parallel.py<br/>Video Features<br/>ProcessPoolExecutor]
        OS[extractors/opensmile_extractor.py<br/>Audio Features<br/>eGeMAPSv02]
        W2V[extractors/wav2vec_extractor.py<br/>Deep Learning<br/>Optional]
        WSP[extractors/whisper_extractor.py<br/>Transcription<br/>Default]
        MEL[extractors/mel_spectrogram.py<br/>Visualization<br/>Optional]
        SYNC[extractors/feature_synchronizer.py<br/>Multimodal Sync<br/>Default]
    end
    
    subgraph Storage[Data Storage Layer]
        Raw[Raw Recordings<br/>audio/ + video/<br/>WAV + AVI]
        Feat[Extracted Features<br/>features/<br/>CSV + NPY + PNG]
        Excel[Excel Reports<br/>5 Sheets<br/>Demographics + Responses]
    end
    
    Main --> Screens
    Screens --> Components
    Screens --> Config
    Screens --> Recorders
    Main --> DataMgr
    DataMgr --> Excel
    DataMgr --> Raw
    Recorders --> Raw
    
    Raw --> Extract
    Extract --> OF
    Extract --> OS
    Extract --> W2V
    Extract --> WSP
    Extract --> MEL
    Extract --> SYNC

    OF --> Feat
    OS --> Feat
    W2V --> Feat
    WSP --> Feat
    MEL --> Feat
    SYNC --> Feat
    
    style Phase1 fill:#e8f4f8,stroke:#3498db,stroke-width:2px
    style Phase2 fill:#fef5e7,stroke:#f39c12,stroke-width:2px
    style Storage fill:#f4ecf7,stroke:#8e44ad,stroke-width:2px
    style Main fill:#3498db,stroke:#2980b9,stroke-width:2px,color:#fff
    style Extract fill:#e74c3c,stroke:#c0392b,stroke-width:2px,color:#fff
    style OF fill:#27ae60,stroke:#229954,stroke-width:2px,color:#fff
    style OS fill:#27ae60,stroke:#229954,stroke-width:2px,color:#fff
    style SYNC fill:#9b59b6,stroke:#8e44ad,stroke-width:2px,color:#fff
```

### Design Principles

1. **Separation of Concerns**: Data collection and feature extraction are independent
2. **Parallel Processing**: Multi-core video processing for efficiency
3. **Modular Extractors**: Each feature type has its own extractor in `extractors/`
4. **Optional Components**: Enable/disable extractors based on needs
5. **Flexible Configuration**: Command-line arguments and config files
6. **Resumable Processing**: Automatically detects and skips completed participants
7. **Feature Synchronization**: VAD-based utterance detection for multimodal alignment

---

## Features

**Data Collection:**
- Virtual interviewer-guided assessment
- 4 open-ended interview questions (recorded)
- PHQ-9 (9 items, 0-27 scale) and GAD-7 (7 items, 0-21 scale)
- Automated participant ID generation (UTB_XXX format)
- Multi-sheet Excel export with all data

**Feature Extraction:**
- **Facial**: 35 Action Units, head pose, gaze direction (OpenFace)
- **Acoustic**: 88 low-level descriptors + functionals (OpenSmile eGeMAPSv02 + MFCC)
- **Deep Learning**: Wav2Vec2 embeddings (6,144 dimensions) - Optional
- **Transcription**: Whisper-based Spanish transcription - Enabled by default
- **Visualization**: Mel spectrogram generation - Optional
- **Synchronization**: VAD-based multimodal feature alignment - Enabled by default
- **Processing**: Parallel video processing with ProcessPoolExecutor
- **Batch Support**: Process multiple participants automatically (3+ recordings = complete)

---

## Quick Start

```bash
# Clone and setup
git clone https://github.com/your-repo/multimodal-instrument.git
cd multimodal-instrument
python -m venv env
source env/bin/activate  # Windows: env\Scripts\activate
pip install -r requirements.txt

# Configure assets path in config.py
# BASE_DIR = r'C:\path\to\your\assets'

# Run data collection
python main.py

# Extract features (after data collection)
python extract_features.py --openface "path/to/OpenFace/FeatureExtraction.exe"
```

---

## Requirements

**Core System:**
- Python 3.8+
- Webcam and microphone
- [OpenFace 2.2.0](https://github.com/TadasBaltrusaitis/OpenFace/releases) (for feature extraction)
- Operating System: Windows, Linux, or macOS

**Python Packages:**
```bash
# Core dependencies (requirements.txt)
pygame>=2.5.0
opencv-python>=4.8.0
pyaudio>=0.2.13
pandas>=2.0.0
numpy>=1.24.0
openpyxl>=3.1.0

# Feature extraction (install separately)
opensmile>=2.5.0
librosa>=0.10.0
matplotlib>=3.7.0
torch>=2.0.0
transformers>=4.30.0
openai-whisper>=20231117  # for transcription
```

**Optional:**
- GPU for Wav2Vec2 embeddings
- Multi-core CPU for parallel processing

See `requirements.txt` for core dependencies. Feature extraction packages must be installed separately.

---

## Installation

### Basic Setup

```bash
# 1. Clone repository
git clone https://github.com/your-repo/multimodal-instrument.git
cd multimodal-instrument

# 2. Create virtual environment
python -m venv env
source env/bin/activate  # Windows: env\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

### Platform-Specific: PyAudio

**Windows:**
```bash
# Download wheel from: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
pip install PyAudio-0.2.13-cp310-cp310-win_amd64.whl
```

**Linux:**
```bash
sudo apt-get install portaudio19-dev python3-pyaudio
pip install pyaudio
```

**macOS:**
```bash
brew install portaudio
pip install pyaudio
```

### OpenFace Installation

**Windows:**
1. Download [OpenFace 2.2.0](https://github.com/TadasBaltrusaitis/OpenFace/releases)
2. Extract to directory (e.g., `C:\IA\OpenFace\`)
3. Note path to `FeatureExtraction.exe`

**Linux:**
```bash
# Install dependencies
sudo apt-get install build-essential cmake libopenblas-dev libboost-all-dev

# Clone and build
git clone https://github.com/TadasBaltrusaitis/OpenFace.git
cd OpenFace
./download_models.sh
mkdir build && cd build
cmake -D CMAKE_BUILD_TYPE=RELEASE ..
make
```

---

## Project Structure

```
multimodal_instrument/
├── main.py                       # Data collection entry point
├── config.py                     # Configuration and constants
├── screens.py                    # All screen classes (6 screens)
├── components.py                 # Reusable UI widgets
├── data_manager.py               # Data handling and Excel export
├── recorders.py                  # Audio/video recording with threading
├── requirements.txt              # Python dependencies
│
├── extract_features.py           # Feature extraction pipeline (PARALLEL)
├── extractors/                   # Feature extraction modules
│   ├── __init__.py
│   ├── openface_parallel.py      # OpenFace parallel wrapper
│   ├── opensmile_extractor.py    # OpenSmile feature extractor
│   ├── wav2vec_extractor.py      # Wav2Vec2 embeddings extractor
│   ├── whisper_extractor.py      # Whisper transcription extractor
│   ├── mel_spectrogram.py        # Mel spectrogram visualizer
│   └── feature_synchronizer.py   # Feature synchronization with VAD
│
├── assets/                       # Multimedia resources (user-provided)
│   ├── Ana/
│   │   ├── Ana.jpg
│   │   ├── intro.mp4
│   │   ├── intro_audio.wav
│   │   ├── q1.mp4, q2.mp4, q3.mp4, q4.mp4
│   │   └── q1_audio.wav, q2_audio.wav, q3_audio.wav, q4_audio.wav
│   └── David/
│       └── (same structure as Ana)
│
└── data/                         # Generated output (auto-created)
    └── UTB_XXX_TIMESTAMP/
        ├── audio/
        │   └── audio_Q01.wav - audio_Q04.wav
        ├── video/
        │   └── video_Q01.avi - video_Q04.avi
        ├── features/             # Created by extract_features.py
        │   ├── video/            # OpenFace: Facial AUs, pose, gaze
        │   ├── audio/            # OpenSmile: eGeMAPS + MFCC + Mel spectrograms
        │   ├── transcription/    # Whisper: Transcriptions (enabled by default)
        │   ├── synchronized/     # Feature Synchronizer: Aligned multimodal data
        │   └── extraction_log.txt
        └── datos_experimento_*.xlsx
```

---

## Usage

### 1. Data Collection

Run the main application to collect participant data:

```bash
python main.py
```

**Workflow:**
1. Enter demographics (age, gender, program, semester)
2. Select virtual character (Ana or David)
3. Watch introduction video
4. Answer 4 interview questions (audio/video recorded)
5. Complete PHQ-9 questionnaire (9 items)
6. Complete GAD-7 questionnaire (7 items)
7. Review and export data

**Output:** `data/UTB_XXX_TIMESTAMP/` with audio, video, and Excel report

### 2. Feature Extraction

```bash
# Basic - process all pending participants
python extract_features.py

# Specify OpenFace path
python extract_features.py --openface "C:\path\to\FeatureExtraction.exe"

# Single participant
python extract_features.py --participant UTB_001_20250101_120000

# With optional extractors (Whisper enabled by default)
python extract_features.py --use-wav2vec --use-mel-spectrogram

# Disable Whisper transcription
python extract_features.py --no-whisper

# Parallel processing (4 workers)
python extract_features.py --max-workers 4
```

**Common Options:**

| Option | Description | Default |
|--------|-------------|---------|
| `--openface` | Path to OpenFace executable | See script |
| `--participant` | Process single participant | All pending |
| `--max-workers` | Parallel workers | Auto (CPU-1) |
| `--use-wav2vec` | Enable deep learning embeddings | False |
| `--no-whisper` | Disable transcription | Enabled |
| `--whisper-model` | Model size (tiny/base/small/medium/large-v3) | small |
| `--no-whisper-timestamps` | Disable timestamps in transcriptions | Enabled |
| `--use-mel-spectrogram` | Enable visualizations | False |
| `--no-subsampling` | Disable video subsampling | Enabled |
| `--target-fps` | Target FPS for subsampling | 10 |
| `--no-sync` | Disable feature synchronization | Enabled |
| `--vad-threshold` | VAD energy threshold | 0.02 |
| `--vad-min-duration` | Min utterance duration (seconds) | 0.5 |
| `--vad-min-silence` | Min silence between utterances (seconds) | 0.3 |

---

## Data Output

### Folder Structure

```
data/UTB_001_20250101_120000/
├── audio/                     # Raw recordings
│   └── audio_Q01-Q04.wav
├── video/
│   └── video_Q01-Q04.avi
├── features/                  # Extracted features
│   ├── video/                 # Facial features from OpenFace (35 AUs, pose, gaze)
│   ├── audio/                 # Acoustic features from OpenSmile + Mel spectrograms
│   ├── transcription/         # Whisper transcriptions (enabled by default)
│   ├── synchronized/          # Synchronized features with utterance boundaries
│   └── extraction_log.txt     # Processing log
└── datos_experimento_*.xlsx   # 5-sheet Excel report
```

### Excel File (5 Sheets)

1. **Datos_Demograficos** - Participant info (ID, age, gender, program, etc.)
2. **PHQ9_Respuestas** - Depression items (9 questions, 0-3 scale each)
3. **GAD7_Respuestas** - Anxiety items (7 questions, 0-3 scale each)
4. **Entrevista** - Interview metadata (duration, file paths)
5. **Puntajes_Totales** - Total scores:
   - PHQ-9: 0-27 (0-4 minimal, 5-9 mild, 10-14 moderate, 15-19 moderately severe, 20-27 severe)
   - GAD-7: 0-21 (0-4 minimal, 5-9 mild, 10-14 moderate, 15-21 severe)

### Feature Files

| Extractor | Output Location | Files | Description |
|-----------|-----------------|-------|-------------|
| **OpenFace** | `features/video/` | `video_Q0X.csv` | 35 facial AUs, head pose, gaze (~700 features/frame) |
| **OpenSmile** | `features/audio/` | `audio_Q0X_egemaps.csv`, `audio_Q0X_mfcc_*.csv` | eGeMAPS + MFCC features |
| **Wav2Vec2** | `features/audio/` | `audio_Q0X_wav2vec_*.npy` | Frame-level + aggregated embeddings (optional) |
| **Whisper** | `features/transcription/` | `audio_Q0X_transcription.txt/.json` | Spanish transcription with timestamps |
| **Mel Spectrogram** | `features/audio/` | `audio_Q0X_mel_spectrogram.png` | Audio visualization (optional) |
| **Synchronizer** | `features/synchronized/` | Excel files | Aligned features with VAD-based utterance detection |

---

## Feature Extractors

### Overview

Feature extraction is the process of transforming raw audio and video data into numerical representations that can be used for statistical analysis and machine learning. This automated pipeline processes each participant's recordings and generates multiple types of features:

**Why extract features?**
- Raw audio/video files cannot be directly used in ML models
- Features capture relevant information (facial expressions, acoustic patterns, verbal content)
- They enable quantitative analysis of verbal and nonverbal behavior
- They facilitate comparison between participants and pattern identification

**Extraction process:**
1. **Video** → OpenFace extracts facial AUs, head pose, and gaze direction (frame by frame)
2. **Audio** → OpenSmile extracts acoustic features such as pitch, energy, and spectral characteristics
3. **Optional**: Deep embeddings (Wav2Vec2), transcripts (Whisper), visualizations (Mel Spectrogram)

**Output:** Structured files (CSV, NPY, TXT) ready for statistical analysis or model training

---

### 1. OpenFace (Required) - Video Features

Extracts facial features from video recordings.

**Features:**
- 35 Facial Action Units (AUs) - intensity (0-5) and presence (0/1)
- Head pose - rotation (pitch, yaw, roll) and translation (x, y, z)
- Gaze direction and eye landmarks (2D and 3D)
- Confidence scores and detection flags

**Output:** CSV files (~700 features per frame)

**Processing:** Parallel with ProcessPoolExecutor, video subsampling to 10 FPS

### 2. OpenSmile (Required) - Audio Features

Extracts acoustic features using eGeMAPSv02 feature set.

**Features:**
- 88 Low-Level Descriptors (LLDs): pitch, energy, spectral features
- Functionals: mean, std, min, max, range, percentiles
- Prosody: F0, energy, voicing
- Voice quality: jitter, shimmer, HNR
- Total: ~2,000 features per audio file

**Output:** CSV files

### 3. Wav2Vec2 (Optional) - Deep Learning

Extracts transformer-based embeddings using multilingual model.

**Model:** `facebook/wav2vec2-large-xlsr-53` (24-layer, 53 languages)

**Output:**
- Frame-level: (T, 1024) embeddings
- Aggregated: (6144,) statistics across layers

**Requirements:** GPU recommended, 16GB+ RAM

**Enable:** `--use-wav2vec`

### 4. Whisper (Enabled by Default) - Transcription

Transcribes Spanish audio to text.

**Models:** tiny, base, small (default), medium, large-v3

**Output:**
- TXT: Plain transcription
- JSON: With word-level timestamps (enabled by default)

**Disable:** `--no-whisper`
**Change model:** `--whisper-model medium`
**Disable timestamps:** `--no-whisper-timestamps`

### 5. Mel Spectrogram (Optional) - Visualization

Generates visual audio representations.

**Output:** PNG images (mel-scaled frequency over time)

**Parameters:** 16kHz, 128 mel bands, 80-8000 Hz range

**Enable:** `--use-mel-spectrogram`

### 6. Feature Synchronizer (Enabled by Default) - Multimodal Alignment

Synchronizes features from different modalities at the utterance level using VAD (Voice Activity Detection).

**Output:** Excel files with multiple sheets:
- **Metadata**: Utterance info (ID, start, end, duration, transcription)
- **Video**: Facial action units and head pose (from OpenFace)
- **Audio_eGeMAPS**: Prosodic and acoustic features
- **Audio_MFCC**: MFCC coefficients
- **Texto**: Text embeddings (from BETO)
- **Wav2Vec2**: Deep learning embeddings (if available)
- **Summary**: Overview statistics

**VAD Parameters:**
- `--vad-threshold`: Energy threshold for speech detection (default: 0.02)
- `--vad-min-duration`: Minimum utterance duration in seconds (default: 0.5)
- `--vad-min-silence`: Minimum silence between utterances (default: 0.3)

**Disable:** `--no-sync`

---

## Configuration

**Edit `config.py` for:**
- Asset paths (`BASE_DIR`)
- Colors and typography
- Interview questions
- Questionnaire items

**Edit `extract_features.py` for:**
- OpenFace path
- Parallel workers
- Video subsampling settings
- Optional extractors

**Example customization:**
```python
# config.py
class Colors:
    PRIMARY = (26, 115, 191)      # Main theme color
    BACKGROUND = (242, 245, 250)  # Background

class Questionnaires:
    INTERVIEW_QUESTIONS = [
        "Your custom question 1",
        "Your custom question 2",
        # ...
    ]
```

---


**Related Tools:**

- **OpenFace**: Baltrusaitis, T., Zadeh, A., Lim, Y. C., & Morency, L. P. (2018). OpenFace 2.0: Facial behavior analysis toolkit. IEEE FG.

- **OpenSmile**: Eyben, F., Wöllmer, M., & Schuller, B. (2010). OpenSMILE: the Munich versatile and fast open-source audio feature extractor. ACM MM.

- **Wav2Vec2**: Baevski, A., Zhou, H., Mohamed, A., & Auli, M. (2020). wav2vec 2.0: A framework for self-supervised learning of speech representations. NeurIPS.

- **Whisper**: Radford, A., Kim, J. W., Xu, T., et al. (2022). Robust speech recognition via large-scale weak supervision. OpenAI.

---

## Contact

**Universidad Tecnológica de Bolívar**  
**Research Team**: VerbaNex AI
**Email**: jalvear@utb.edu.co  
**Location**: Cartagena, Colombia
