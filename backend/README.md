# AI Resume Matcher (Prototype)

Features:
- Text or file input (PDF/DOCX) for resume + job description
- Embedding similarity (Sentence-Transformers all-MiniLM-L6-v2)
- Skill extraction (keyword list + spaCy)
- Overlap/missing skills
- Tailored cover letter generator (templated)

## Setup

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
uvicorn app.main:app --reload
