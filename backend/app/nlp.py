# backend/app/nlp.py
import json
from pathlib import Path
from collections import Counter
import spacy

# ---- spaCy model (download once: python -m spacy download en_core_web_sm)
try:
    nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = None

# ---- Canonical skills are loaded from skills.json into SKILLS
SKILLS = set()

# ---- Common aliases / variants mapped to a canonical form
ALIASES = {
    # Frameworks / libs
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
    "node js": "node.js",
    "nextjs": "next.js",
    "sentence-transformers": "sentence transformers",
    "transformer": "transformers",
    "sklearn": "scikit-learn",

    # Vendors / services
    "amazon web services": "aws",
    "gpt": "llm",
    "llms": "llm",

    # NLP spellings
    "huggingface": "hugging face",
    "spacy": "spacy",  # keep lowercase for normalization; display title-cased later

    # Misc punctuation/spacing variants handled by normalization below
}

def load_skills(skills_path: Path):
    """Load canonical skills list (case-insensitive set)."""
    global SKILLS
    data = json.loads(skills_path.read_text(encoding="utf-8"))
    # keep canonical text as-is for later nice casing, but match on normalized form
    SKILLS = set(data)

def ensure_nlp_loaded():
    global nlp
    if nlp is None:
        raise RuntimeError("spaCy model not loaded. Run: python -m spacy download en_core_web_sm")

def normalize_text_for_match(text: str) -> str:
    """
    Lowercase, collapse punctuation that commonly varies, and apply alias mapping.
    This is used on BOTH the source text and each skill for robust contains() matching.
    """
    if not text:
        return ""
    t = text.lower()

    # Normalize common separators so "sentence-transformers" == "sentence transformers"
    t = (
        t.replace("_", " ")
         .replace("-", " ")
         .replace(".", ".")  # keep dots for things like node.js but we also add alias above
    )

    # Collapse multiple spaces
    t = " ".join(t.split())

    # Apply aliases (simple substring replace)
    for alias, canonical in ALIASES.items():
        if alias in t:
            t = t.replace(alias, canonical)

    return t.strip()

def nice_case(skill: str) -> str:
    """
    Return a readable version for UI (title-ish with small exceptions).
    We keep known proper casing for certain terms.
    """
    s = skill.strip()

    # Known special cases
    specials = {
        "aws": "AWS",
        "ci/cd": "CI/CD",
        "llm": "LLM",
        "sql": "SQL",
        "html": "HTML",
        "css": "CSS",
        "spacy": "spaCy",
        "node.js": "Node.js",
        "next.js": "Next.js",
        "react": "React",
        "hugging face": "Hugging Face",
        "sentence transformers": "Sentence Transformers",
        "scikit-learn": "Scikit-learn",
        "langchain": "LangChain",
        "chart.js": "Chart.js",
        "grpc": "gRPC",
    }
    s_lower = s.lower()
    if s_lower in specials:
        return specials[s_lower]

    # Default: Title Case words, but keep slashes as-is
    return " ".join(w.capitalize() for w in s.split(" "))

def normalize(text: str) -> str:
    """Simple trim used by API layer (keep for backward-compat)."""
    return (text or "").strip()

def extract_keywords(text: str, top_k: int = 25):
    """Return top lemma tokens using spaCy (excluding stopwords, short tokens)."""
    ensure_nlp_loaded()
    doc = nlp(text)
    words = [
        t.lemma_.lower()
        for t in doc
        if t.is_alpha and not t.is_stop and len(t) > 2
    ]
    freq = Counter(words)
    return dict(freq.most_common(top_k))

def extract_skills(text: str):
    """
    Robust skill extraction:
    - normalize resume/JD text
    - normalize each skill (from skills.json)
    - substring match on normalized strings
    - return nice-cased skills for display
    """
    ensure_nlp_loaded()
    if not SKILLS:
        return []

    lower = normalize_text_for_match(text)
    found_norm = set()

    for skill in SKILLS:
        skill_norm = normalize_text_for_match(skill)
        if skill_norm and skill_norm in lower:
            found_norm.add(skill_norm)

    # Map normalized back to readable
    return sorted({nice_case(s) for s in found_norm})
