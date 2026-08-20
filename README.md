# Emotional Well-Being Assessment System

A multimodal psychological assessment tool combining virtual interviewer-guided sessions with standardized questionnaires (PHQ-9, GAD-7) and automated feature extraction for machine learning analysis.

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## Overview

System for collecting and analyzing emotional well-being data from university students through virtual interviews, validated questionnaires, and multimodal feature extraction.

- Virtual interviewers (Ana & David) deliver standardized questions via video
- PHQ-9 (depression) and GAD-7 (anxiety) questionnaires
- Synchronized audio/video recording of interview responses
- Automated feature extraction: facial, acoustic, and text modalities
- Counterbalanced experimental design (Order A or B, randomized per participant)
- Excel export with per-participant structured data

**Target population:** University students · **Session duration:** 20–30 minutes

---

## System Pipeline

```
Data Collection (main.py)  →  Raw Files (WAV + AVI + XLSX)  →  Feature Extraction (extract_features.py)
```

**Order A:** Demographics → Character Selection → Interview → PHQ-9 → GAD-7 → Export  
**Order B:** Demographics → Character Selection → PHQ-9 → GAD-7 → Interview → Export

### Module Architecture

```mermaid
graph LR
    subgraph Phase1[PHASE 1 · Data Collection]
        direction TB
        Main[main.py] --> Screens[screens.py]
        Main --> DataMgr[data_manager.py]
        Screens --> Components[components.py]
        Screens --> Config[config.py]
        Screens --> Recorders[recorders.py]
    end

    subgraph Storage[Data Storage]
        direction TB
        Raw[audio/ + video/]
        Excel[.xlsx report]
    end

    subgraph Phase2[PHASE 2 · Feature Extraction]
        direction TB
        Extract[extract_features.py]
        subgraph Required[Required]
            OF[openface_parallel]
            OS[opensmile_extractor]
        end
        subgraph Default[Enabled by default]
            WSP[whisper_extractor]
            SYNC[feature_synchronizer]
            BETO[beto_extractor]
        end
        subgraph Optional[Optional]
            W2V[wav2vec_extractor]
            MEL[mel_spectrogram]
        end
        Extract --> Required & Default & Optional
    end

    subgraph Feat[Extracted Features]
        direction TB
        FVideo[features/video/]
        FAudio[features/audio/]
        FTrans[features/transcription/]
        FSync[features/synchronized/]
    end

    Recorders --> Raw
    DataMgr --> Excel
    Raw --> Extract
    Required --> FVideo & FAudio
    Default --> FTrans & FSync
    Optional --> FAudio
```

---

## Project Structure

```
multimodal_instrument/
├── main.py                     # Entry point, experiment orchestration
├── config.py                   # Colors, paths, questions, protocol params
├── screens.py                  # UI screen classes (6 screens)
├── components.py               # Reusable UI widgets (Button, VideoPlayer, ProgressBar)
├── data_manager.py             # Data storage and Excel export
├── recorders.py                # Threaded audio/video recording + merge utilities
├── requirements.txt
│
├── extract_features.py         # Feature extraction pipeline (batch, parallel)
├── extractors/
│   ├── openface_parallel.py    # Facial AUs, head pose, gaze (required)
│   ├── opensmile_extractor.py  # Acoustic features eGeMAPSv02 (required)
│   ├── whisper_extractor.py    # Spanish transcription (enabled by default)
│   ├── feature_synchronizer.py # VAD-based multimodal alignment (enabled by default)
│   ├── beto_extractor.py       # Spanish text embeddings via BETO (enabled by default)
│   ├── wav2vec_extractor.py    # Deep learning audio embeddings (optional)
│   └── mel_spectrogram.py      # Audio visualization (optional)
│
├── assets/                     # Multimedia assets (user-provided)
│   ├── Ana/                    # Profile image, intro/question/followup videos + audios + SRTs
│   └── David/                  # Same structure as Ana
│
└── data/                       # Auto-generated output per participant
    └── UTB_XXX_TIMESTAMP/
        ├── audio/              # WAV recordings (one per question)
        ├── video/              # AVI recordings (one per question)
        ├── features/           # Extracted features (CSV, NPY, PNG, Excel)
        └── datos_experimento_*.xlsx
```

---

## Requirements

**Hardware:** Webcam and microphone required.

**Software:**
- Python 3.8+
- [OpenFace 2.2.0](https://github.com/TadasBaltrusaitis/OpenFace/releases) (for feature extraction)

**Python packages:**
```
# Core (requirements.txt)
pygame>=2.5.0
opencv-python>=4.8.0
pyaudio>=0.2.13
pandas>=2.0.0
openpyxl>=3.1.0
imageio-ffmpeg

# Feature extraction (install separately)
opensmile>=2.5.0
librosa>=0.10.0
torch>=2.0.0
transformers>=4.30.0
openai-whisper>=20231117
```

---

## Installation

```bash
git clone https://github.com/your-repo/multimodal-instrument.git
cd multimodal-instrument
python -m venv env
source env/bin/activate        # Windows: env\Scripts\activate
pip install -r requirements.txt
```

**PyAudio — platform-specific:**

```bash
# Windows: download wheel from https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
pip install PyAudio-0.2.13-cp310-cp310-win_amd64.whl

# Linux
sudo apt-get install portaudio19-dev python3-pyaudio && pip install pyaudio

# macOS
brew install portaudio && pip install pyaudio
```

**OpenFace (Linux build):**
```bash
sudo apt-get install build-essential cmake libopenblas-dev libboost-all-dev
git clone https://github.com/TadasBaltrusaitis/OpenFace.git
cd OpenFace && ./download_models.sh
mkdir build && cd build && cmake -D CMAKE_BUILD_TYPE=RELEASE .. && make
```

---

## Usage

### 1. Data Collection

```bash
python main.py
```

The system will verify camera and microphone availability, then guide the session through the full protocol. Output is saved to `data/UTB_XXX_TIMESTAMP/`.

### 2. Feature Extraction

```bash
# Process all pending participants
python extract_features.py --openface "path/to/FeatureExtraction.exe"

# Single participant
python extract_features.py --participant UTB_001_20250101_120000

# With optional extractors
python extract_features.py --use-wav2vec --use-mel-spectrogram

# Disable Whisper or synchronizer
python extract_features.py --no-whisper --no-sync
```

**Alternative:** Set the `OPENFACE_EXE` environment variable to avoid passing `--openface` every time.

### 3. Re-synchronize (without re-extracting)

Use this after manually correcting transcriptions, or to add Wav2Vec2/BETO embeddings to an already-extracted dataset. Reads existing features and regenerates the synchronized Excel files:

```bash
python extract_features.py --sync-only --use-wav2vec
python extract_features.py --sync-only --use-wav2vec --participant UTB_001_20250101_120000
```

**Common options:**

| Option | Description | Default |
|--------|-------------|---------|
| `--openface` | Path to OpenFace executable | `OPENFACE_EXE` env var |
| `--sync-only` | Skip extraction, regenerate embeddings + Excel | False |
| `--participant` | Process single participant | All pending |
| `--max-workers` | Parallel workers | CPU − 1 |
| `--use-wav2vec` | Wav2Vec2 embeddings | False |
| `--no-whisper` | Disable transcription (on by default) | — |
| `--whisper-model` | tiny / base / small / medium / large-v3 | small |
| `--use-mel-spectrogram` | Mel spectrogram PNG | False |
| `--no-sync` | Disable multimodal synchronizer (on by default) | — |
| `--target-fps` | Video subsampling target | 10 |

---

## Data Output

### Collection Report (`datos_experimento_*.xlsx`) — 5 sheets

| Sheet | Contents |
|-------|----------|
| `Datos_Demograficos` | ID, age, gender, program, semester, character, order |
| `PHQ9_Respuestas` | 9 items, raw response + numeric value (0–3) |
| `GAD7_Respuestas` | 7 items, raw response + numeric value (0–3) |
| `Entrevista` | Duration, file paths, `followup_applied` flag per question |
| `Puntajes_Totales` | PHQ-9 total (0–27) and GAD-7 total (0–21) |

### Extracted Features

| Extractor | Output | Format |
|-----------|--------|--------|
| OpenFace | 35 AUs + head pose + gaze (~700 features/frame, 10 FPS) | CSV |
| OpenSmile | eGeMAPS 88 LLDs + functionals + MFCC | CSV |
| Wav2Vec2 | Frame-level (T × 1024) + utterance-level aggregated (6144-dim) | NPY + Excel |
| Whisper | Spanish transcription with timestamps; supports manual correction | TXT / JSON |
| BETO | Utterance-level Spanish text embeddings (768-dim, `bert-base-spanish-wwm-cased`) | Excel |
| Mel Spectrogram | 128 mel bands, 16kHz, 80–8000 Hz | PNG |
| Synchronizer | VAD-segmented utterances with all modalities aligned per utterance | Excel |

### Synchronized Excel Structure

One file per question (`synchronized_Q0N.xlsx`), with the following sheets:

| Sheet | Contents |
|-------|----------|
| `metadata` | Utterance index, start/end times, duration, transcription text |
| `Video` | OpenFace AU intensities and head pose per utterance (mean-aggregated) |
| `Audio_eGeMAPS` | eGeMAPS LLD features per utterance |
| `Audio_MFCC` | MFCC features per utterance |
| `Wav2Vec2` | Aggregated Wav2Vec2 embeddings per utterance (6144-dim) |
| `Texto` | BETO embeddings per utterance (768-dim); omitted if no speech |
| `summary` | Per-utterance summary with modality availability flags |

---

## Protocol Notes

- **Followup prompt:** If a participant's initial response is below `Protocol.MIN_RESPONSE_DURATION` (15 s), the avatar delivers a standardized neutral prompt (`followup.mp4`) inviting elaboration. This is triggered at most once per question and tracked via the `Followup_Aplicado` field in the Excel.
- **Question 4 (optional):** The last interview question includes a skip button (`OMITIR`). Skipped responses are stored as `"OMITIDA"` and are exempt from the followup protocol.
- **Recording strategy:** All recordings are written to numbered part files (`_part1`, `_part2`) and merged only after both files are fully closed, preventing frame corruption. Merges run in a background daemon thread to avoid blocking session progression.

---

## Configuration

Edit `config.py` to modify:
- Asset paths (`BASE_DIR`)
- UI colors and typography scale
- Interview questions (`Questionnaires.INTERVIEW_QUESTIONS`)
- PHQ-9 / GAD-7 items
- Followup threshold (`Protocol.MIN_RESPONSE_DURATION`)

---

## References

- **OpenFace**: Baltrusaitis et al. (2018). OpenFace 2.0. *IEEE FG*.
- **OpenSmile**: Eyben et al. (2010). openSMILE. *ACM MM*.
- **Wav2Vec2**: Baevski et al. (2020). wav2vec 2.0. *NeurIPS*.
- **Whisper**: Radford et al. (2022). Robust Speech Recognition via Large-Scale Weak Supervision. *OpenAI*.
- **BETO**: Canete et al. (2020). Spanish Pre-Trained BERT Model and Evaluation Data. *PML4DC @ ICLR*.

---

## Contact

**Universidad Tecnológica de Bolívar** 
VerbaNex AI Research Group  
Cartagena, Colombia 
jalvear@utb.edu.co