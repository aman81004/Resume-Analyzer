# AI Resume Analyzer

AI Resume Analyzer is a full-stack app that compares a resume against a job description and returns ATS-style feedback.

## Features
- Paste resume text and analyze against a job description
- Upload resume PDF and extract text automatically
- ATS score, skill gaps, suggestions, and summary
- Local fallback analysis when Gemini API is rate-limited/quota-limited

## Project Structure
```text
resume-analyzer/
  backend/
    main.py
    analyzer.py
    requirement.txt
    .env
  frontend/
    src/
    package.json
```

## Prerequisites
- Python 3.10+
- Node.js 18+
- npm

## Backend Setup
1. Open terminal in `backend/`
2. Create and activate virtual environment:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
3. Install dependencies:
```powershell
pip install -r requirement.txt
pip install pymupdf google-generativeai
```
4. Create `backend/.env`:
```env
GEMINI_API_KEY=your_api_key_here
```
5. Start backend:
```powershell
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend runs on `http://localhost:8000`.

## Frontend Setup
1. Open terminal in `frontend/`
2. Install dependencies:
```powershell
npm install
```
3. Optional: set custom backend URL in `frontend/.env`:
```env
REACT_APP_API_URL=http://localhost:8000
```
4. Start frontend:
```powershell
npm start
```

Frontend runs on `http://localhost:3000`.

## API Endpoints
- `GET /` health check
- `POST /analyze`
  - body:
  ```json
  {
    "resume_text": "string",
    "job_description": "string"
  }
  ```
- `POST /upload-resume`
  - multipart form:
    - `file` (PDF)
    - `job_description` (string)

## Troubleshooting
- `429 quota exceeded` from Gemini:
  - App now uses fallback local analysis automatically.
- `404 model not found`:
  - Backend auto-selects an available Gemini model.
- CORS/connection errors:
  - Verify backend is running on port `8000`.
  - Confirm `REACT_APP_API_URL` matches backend URL.
- PDF parsing issues:
  - Ensure `pymupdf` is installed.

## Notes
- `google-generativeai` currently shows a deprecation warning; migration to the newer SDK can be done later without changing UI flow.
