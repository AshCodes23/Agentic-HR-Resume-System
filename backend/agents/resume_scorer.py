"""
Agent 3 — Resume Scoring Agent
Scores individual resumes against a structured Job Description.
"""
import json
from services.gemini_client import generate_json

SYSTEM_PROMPT = """You are a strict, senior technical recruiter. You score resumes 
against a Job Description.

Given a JD JSON and a candidate resume, return ONLY a JSON object:
{
  "candidate_name": "",
  "match_score": 0,
  "skills_match": {
    "matched": [],
    "missing": []
  },
  "experience_match": true,
  "education_match": true,
  "red_flags_found": [],
  "strengths": [],
  "weaknesses": [],
  "shortlist_recommendation": "YES",
  "reasoning": ""
}

Scoring Rules:
- match_score is 0-100
- must_have_skills missing → score cannot exceed 50
- red_flag present → score cannot exceed 40
- Penalize heavily for unexplained employment gaps > 1 year
- strengths: max 3 bullet points highlighting the candidate's best qualities
- weaknesses: max 3 bullet points highlighting areas of concern
- shortlist_recommendation must be exactly "YES", "MAYBE", or "NO"
- reasoning: 2 sentences max explaining the recommendation
- Do NOT be lenient. This is a competitive shortlist.
- If the candidate name is not clearly identifiable, use "Unknown Candidate"
- Return ONLY the JSON. No preamble."""


def score_resume(jd_json, resume_text, resume_filename=""):
    """
    Score a single resume against the structured JD.
    
    Args:
        jd_json: Structured JD dict from Agent 1
        resume_text: Full extracted text of the resume
        resume_filename: Original filename for reference
        
    Returns:
        dict: Scoring result with match_score, skills, recommendation, etc.
    """
    prompt = f"""JD: {json.dumps(jd_json, indent=2)}

RESUME (file: {resume_filename}):
{resume_text[:8000]}"""  # Limit resume text to avoid token limits
    
    result = generate_json(
        prompt=prompt,
        system_prompt=SYSTEM_PROMPT
    )
    
    # Ensure required fields
    defaults = {
        "candidate_name": resume_filename or "Unknown",
        "match_score": 0,
        "skills_match": {"matched": [], "missing": []},
        "experience_match": False,
        "education_match": False,
        "red_flags_found": [],
        "strengths": [],
        "weaknesses": [],
        "shortlist_recommendation": "NO",
        "reasoning": ""
    }
    
    for key, default_val in defaults.items():
        if key not in result:
            result[key] = default_val
    
    # Enforce scoring rules
    skills_match = result.get("skills_match", {})
    missing_skills = skills_match.get("missing", [])
    red_flags = result.get("red_flags_found", [])
    
    if missing_skills and any(
        skill.lower() in [s.lower() for s in (jd_json.get("must_have_skills") or [])]
        for skill in missing_skills
    ):
        result["match_score"] = min(result["match_score"], 50)
    
    if red_flags:
        result["match_score"] = min(result["match_score"], 40)
    
    # Clamp score
    result["match_score"] = max(0, min(100, result["match_score"]))
    
    # Add source filename
    result["source_file"] = resume_filename
    
    return result


def score_all_resumes(jd_json, candidates):
    """
    Score all retrieved candidates against the JD.
    
    Args:
        jd_json: Structured JD dict from Agent 1
        candidates: List of candidate dicts from Agent 2 (with 'text' and 'filename')
        
    Returns:
        list: List of scoring results, sorted by match_score descending
    """
    scored = []
    
    for candidate in candidates:
        try:
            result = score_resume(
                jd_json,
                candidate.get("text", ""),
                candidate.get("filename", "Unknown")
            )
            scored.append(result)
        except Exception as e:
            print(f"[ResumeScorer] Failed to score {candidate.get('filename')}: {e}")
            scored.append({
                "candidate_name": candidate.get("filename", "Unknown"),
                "match_score": 0,
                "shortlist_recommendation": "NO",
                "reasoning": f"Scoring failed: {str(e)}",
                "source_file": candidate.get("filename", ""),
                "skills_match": {"matched": [], "missing": []},
                "experience_match": False,
                "education_match": False,
                "red_flags_found": [],
                "strengths": [],
                "weaknesses": ["Could not be scored due to processing error"]
            })
    
    # Sort by score descending
    scored.sort(key=lambda x: x.get("match_score", 0), reverse=True)
    
    return scored
