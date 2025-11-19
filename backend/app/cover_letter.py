from typing import List

def generate_cover_letter(candidate_name: str, role: str, company: str,
                          matched_skills: List[str], missing_skills: List[str],
                          resume_keywords: dict, job_keywords: dict) -> str:
    highlights = ", ".join(matched_skills[:8]) or "relevant experience"
    learning = ", ".join(missing_skills[:3]) if missing_skills else None
    top_resume = ", ".join(list(resume_keywords.keys())[:5])
    top_job = ", ".join(list(job_keywords.keys())[:5])
    body_learning = f" I’m actively deepening my skills in {learning}," if learning else ""
    return f"""Dear Hiring Team at {company},

I’m excited to apply for the {role} role. My background aligns strongly with your needs, especially across {highlights}.{body_learning} and I’m confident I can contribute from day one.

In my previous work, I focused on: {top_resume}.
Your description emphasizes: {top_job}. These areas are a great match with my experience, and I enjoy building production-ready solutions with strong engineering practices and clear business impact.

I value speed, clarity, and ownership—shipping iteratively while maintaining quality (testing, CI/CD, and documentation). I’d love to discuss how I can support {company} in this role.

Best regards,
{candidate_name}
"""
