# app/main.py
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from io import BytesIO

from sentence_transformers import SentenceTransformer
from pypdf import PdfReader
from docx import Document

from .models import MatchRequest, MatchResponse, CoverLetterRequest, CoverLetterResponse
from .nlp import load_skills, extract_keywords, extract_skills, normalize, ensure_nlp_loaded
from .scoring import compute_similarity, skill_overlap
from .cover_letter import generate_cover_letter

app = FastAPI(title="AI Resume Matcher", version="1.0.0")

# ---------------------------------------------------------------------
# CORS (open for dev; tighten to your domain(s) in prod)
# ---------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SKILLS_PATH = Path(__file__).parent / "skills.json"
EMBEDDER = None
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

# ---------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------
@app.on_event("startup")
def startup_event():
    global EMBEDDER
    if not SKILLS_PATH.exists():
        raise RuntimeError("skills.json not found")
    load_skills(SKILLS_PATH)
    ensure_nlp_loaded()
    EMBEDDER = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# ---------------------------------------------------------------------
# Index / health
# ---------------------------------------------------------------------
@app.get("/")
def index():
    return {"ok": True, "message": "AI Resume Matcher API. See /docs for Swagger UI."}

@app.get("/health")
def health():
    return {"status": "ok"}

# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def _coalesce_lines(lines):
    """Join page/paragraph text; coalesce None -> ''."""
    return "\n".join((line or "") for line in lines)

def read_text_from_file(file: UploadFile) -> str:
    """
    Robust file reader that supports PDF, DOCX, and plain text.
    Reads the upload into memory (BytesIO) so libraries can parse it.
    """
    raw = file.file.read()  # bytes
    if not raw:
        raise HTTPException(status_code=400, detail=f"Empty file: {file.filename or '(no name)'}")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File too large (> {MAX_UPLOAD_BYTES//(1024*1024)}MB): {file.filename}")

    name = (file.filename or "").lower()
    ctype = (file.content_type or "").lower()

    # PDF
    if name.endswith(".pdf") or ctype == "application/pdf":
        try:
            reader = PdfReader(BytesIO(raw))
            text = _coalesce_lines(page.extract_text() for page in reader.pages)
            return text
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to read PDF: {file.filename} ({e})")

    # DOCX
    if name.endswith(".docx") or ctype == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        try:
            doc = Document(BytesIO(raw))
            text = _coalesce_lines(p.text for p in doc.paragraphs)
            return text
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to read DOCX: {file.filename} ({e})")

    # Fallback TXT
    try:
        return raw.decode("utf-8", errors="ignore")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read text file: {file.filename} ({e})")

def _prepare_nlp_features(resume_text: str, job_text: str):
    """Normalize + compute skills, keywords, and missing set."""
    r_norm = normalize(resume_text or "")
    j_norm = normalize(job_text or "")
    if not r_norm or not j_norm:
        raise HTTPException(status_code=400, detail="resume_text and job_text are required")

    resume_skills = extract_skills(r_norm)
    job_skills = extract_skills(j_norm)
    _, missing = skill_overlap(resume_skills, job_skills)

    resume_kw = extract_keywords(r_norm)
    job_kw = extract_keywords(j_norm)

    return r_norm, j_norm, resume_skills, job_skills, missing, resume_kw, job_kw

# ---------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------
@app.post("/match", response_model=MatchResponse)
def match(req: MatchRequest):
    if EMBEDDER is None:
        raise HTTPException(status_code=503, detail="Model not ready. Try again.")

    r_norm, j_norm, resume_skills, job_skills, missing, resume_kw, job_kw = _prepare_nlp_features(
        req.resume_text, req.job_text
    )

    similarity = compute_similarity(EMBEDDER, r_norm, j_norm)

    return MatchResponse(
        similarity=similarity,
        matched_skills=resume_skills,
        missing_skills=missing,
        resume_keywords=resume_kw,
        job_keywords=job_kw,
    )

@app.post("/match-file", response_model=MatchResponse)
async def match_file(resume: UploadFile = File(...), job: UploadFile = File(...)):
    r_text = read_text_from_file(resume)
    j_text = read_text_from_file(job)
    # Reuse the text route logic
    return match(MatchRequest(resume_text=r_text, job_text=j_text))

@app.post("/cover-letter", response_model=CoverLetterResponse)
def cover_letter(req: CoverLetterRequest):
    _, _, resume_skills, job_skills, missing, resume_kw, job_kw = _prepare_nlp_features(
        req.resume_text, req.job_text
    )

    letter = generate_cover_letter(
        candidate_name=req.candidate_name,
        role=req.role,
        company=req.company,
        matched_skills=resume_skills,
        missing_skills=missing,
        resume_keywords=resume_kw,
        job_keywords=job_kw,
    )
    return CoverLetterResponse(letter=letter)

@app.post("/cover-letter-file", response_model=CoverLetterResponse)
async def cover_letter_file(
    resume: UploadFile = File(...),
    job: UploadFile = File(...),
    candidate_name: str = Form(...),
    role: str = Form(...),
    company: str = Form(...),
):
    r_text = read_text_from_file(resume)
    j_text = read_text_from_file(job)

    _, _, resume_skills, job_skills, missing, resume_kw, job_kw = _prepare_nlp_features(
        r_text, j_text
    )

    letter = generate_cover_letter(
        candidate_name=candidate_name,
        role=role,
        company=company,
        matched_skills=resume_skills,
        missing_skills=missing,
        resume_keywords=resume_kw,
        job_keywords=job_kw,
    )
    return CoverLetterResponse(letter=letter)
