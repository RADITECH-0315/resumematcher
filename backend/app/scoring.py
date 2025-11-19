from typing import List, Tuple
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

def compute_similarity(embedder, resume_text: str, job_text: str) -> float:
    if not resume_text or not job_text:
        return 0.0
    embeddings = embedder.encode([resume_text, job_text], convert_to_numpy=True, normalize_embeddings=True)
    sim = float(cosine_similarity([embeddings[0]], [embeddings[1]])[0][0])
    return round((sim + 1) * 50, 2)  # map [-1,1] -> [0,100]

def skill_overlap(matched: List[str], job_skills: List[str]) -> Tuple[float, List[str]]:
    s_resume = set([m.lower() for m in matched])
    s_job = set([j.lower() for j in job_skills])
    common = s_resume.intersection(s_job)
    missing = [s for s in s_job if s not in s_resume]
    score = round(100 * len(common) / max(1, len(s_job)), 2)
    return score, sorted(missing)

def blend_score(similarity: float, overlap_score: float, w_sim: float = 0.6, w_overlap: float = 0.4) -> float:
    return round(w_sim * similarity + w_overlap * overlap_score, 2)
