from fastapi import FastAPI, UploadFile, File, Form
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from analyzer import analyze_resume, extract_text_from_pdf

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ResumeRequest(BaseModel):
    resume_text: str
    job_description: str

@app.get("/")
def root():
    return {"message": "Resume Analyzer API is running!"}

@app.post("/analyze")
def analyze(request: ResumeRequest):
    try:
        result = analyze_resume(request.resume_text, request.job_description)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}") from exc

@app.post("/upload-resume")
async def upload_resume(
    file: UploadFile = File(...),
    job_description: str = Form(...)
):
    try:
        file_bytes = await file.read()
        resume_text = extract_text_from_pdf(file_bytes)
        result = analyze_resume(resume_text, job_description)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Upload analysis failed: {exc}") from exc
