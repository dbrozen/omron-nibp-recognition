# 🩺 Blood Pressure AI Logger

A Python-based utility that uses the **Gemini 2.0 Flash API** to automatically extract Systolic, Diastolic, and Pulse readings from photos of an Omron blood pressure monitor.

## 🌟 Key Features
* **AI Extraction:** Automatically reads digital monitor screens using Computer Vision.
* **Persistent Cache:** Stores results in `ocr_cache.json` to avoid re-processing images (saves time and money).
* **Smart Averaging:** Automatically detects multiple readings for the same morning/evening period and averages them.
* **LibreOffice/Excel Ready:** Outputs a pivoted CSV with dates as columns for easy medical review.

---

## 🛠 Setup & Installation

### 1. Requirements
* **Python 3.14+**
* **Google AI Studio API Key:** Get one at [aistudio.google.com](https://aistudio.google.com/).

### 2. Environment Setup
```bash
# Create the virtual environment
python3 -m venv bpenv

# Activate it
source bpenv/bin/activate

# Install dependencies
pip install -U google-genai pandas Pillow tqdm
