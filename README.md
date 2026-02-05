# HireSense: Intelligent Resume Screening & Interview Evaluation Platform

HireSense is an AI-powered platform for conducting automated mock interviews. It uses Computer Vision for proctoring and Generative AI (Google Gemini) for generating questions and scoring answers.

## Features

- **Authentication**: Secure Login/Signup.
- **Dashboard**: CV Upload, Job Search (UI), Profile Management.
- **AI Interview**:
    - Generates 10 questions based on your profile (Profession/Language).
    - Speech-to-Text answer capture.
    - AI Proctoring: Detects multiple people and gaze direction (looking away).
    - AI Scoring: Evaluates answers for correctness and quality using Gemini.

## Requirements

- Python 3.11+
- Google Gemini API Key
- Webcam (for proctoring)
- Google Chrome (for Web Speech API support)

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up environment variables:
   - Create a `.env` file or export variables:
     ```bash
     export GEMINI_API_KEY="your_api_key_here"
     export SECRET_KEY="your_secret_key"
     ```

## Running the Application

1. Run the Flask app:
   ```bash
   python app.py
   ```

2. Open your browser and navigate to `http://127.0.0.1:5000`.

## Usage Flow

1. **Sign Up/Login**.
2. **Upload CV** on the dashboard.
3. **Complete Profile** (LinkedIn, Languages, Profession).
4. Click **Start Mock Interview**.
5. Grant permissions for Camera and Microphone.
6. Answer the 10 questions.
7. View your **Score and Feedback**.

## Tech Stack

- **Backend**: Flask, SQLAlchemy, SQLite
- **AI/ML**: Google Gemini (GenerativeAI), MediaPipe (Computer Vision)
- **Frontend**: HTML5, CSS3, JavaScript (Web Speech API)
