# EduPilot AI — beginner-friendly local version

This starter application uses Flask + SQLite + HTML/CSS/JavaScript so it can be created and run from Windows Notepad and Command Prompt.

## Features
- Registration, login and logout
- Private per-user tasks
- PDF syllabus upload and selectable-text extraction
- AI Tutor with an explicitly labelled demo fallback; add a Gemini API key for live responses
- General practice quiz with saved scores and explanations
- Analytics and agent activity log

This is a runnable learning foundation, not the complete production architecture in the original specification. Firebase, React, LangGraph, OCR, push notifications, advanced autonomous scheduling and production deployment are not included yet.

## Windows setup
1. Install Python 3.11 or newer and Git.
2. Open Command Prompt and change directory to this project folder.
3. Create a virtual environment:
   `py -m venv venv`
4. Activate it:
   `venv\Scripts\activate`
5. Install packages:
   `python -m pip install --upgrade pip`
   `pip install -r requirements.txt`
6. Copy `.env.example` to `.env` and edit `SECRET_KEY`. To enable live Gemini responses, add your own `GEMINI_API_KEY`.
7. Run:
   `python app.py`
8. Open `http://127.0.0.1:5000` in your browser.
9. Register a new account.

## Git commands
Run these inside the project folder:
`git init`
`git add .`
`git commit -m "Create EduPilot AI starter"`
Create an empty repository on GitHub, then connect it:
`git branch -M main`
`git remote add origin https://github.com/YOUR-USERNAME/EduPilotAI.git`
`git push -u origin main`

Never upload `.env`, passwords, API keys, the database, or private student documents. `.gitignore` excludes these.

## Troubleshooting
- `py is not recognized`: install Python from python.org and select "Add Python to PATH".
- `git is not recognized`: install Git for Windows, then close and reopen Command Prompt.
- Port busy: stop the other Flask process or change the port in the final app.run line.
- PDF has no extracted text: it may be scanned; OCR is not included in this starter.
