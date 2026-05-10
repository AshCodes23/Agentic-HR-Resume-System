"""
Agent 1 — JD Parser Agent
Extracts structured hiring requirements from a Job Description.
"""
import json
from services.gemini_client import generate_json

SYSTEM_PROMPT = """You are an expert HR analyst. Your job is to extract structured 
hiring requirements from a Job Description (JD).

Extract the following fields and return ONLY a JSON object:
{
  "role_title": "",
  "must_have_skills": [],
  "good_to_have_skills": [],
  "min_experience_years": 0,
  "education_requirement": "",
  "keywords": [],
  "red_flags": []
}

Rules:
- Do NOT infer or add anything not present in the JD
- If a field is missing, return null for that field
- must_have_skills are hard requirements explicitly stated
- good_to_have_skills are preferred/optional qualifications
- keywords are important domain terms that would appear in relevant resumes
- red_flags are things that would disqualify a candidate (e.g. "no freelancers", "must have US work authorization")
- Return ONLY the JSON. No explanation, no preamble."""


def parse_jd(jd_text):
    """
    Parse a job description into structured JSON requirements.
    
    Args:
        jd_text: Raw job description text
        
    Returns:
        dict: Structured JD with role_title, skills, experience, etc.
    """
    result = generate_json(
        prompt=jd_text,
        system_prompt=SYSTEM_PROMPT
    )
    
    # Validate required fields exist
    required_fields = [
        "role_title", "must_have_skills", "good_to_have_skills",
        "min_experience_years", "education_requirement", "keywords", "red_flags"
    ]
    
    for field in required_fields:
        if field not in result:
            result[field] = None
    
    # Ensure list fields are lists
    for field in ["must_have_skills", "good_to_have_skills", "keywords", "red_flags"]:
        if result[field] is None:
            result[field] = []
        elif not isinstance(result[field], list):
            result[field] = [result[field]]
    
    return result
