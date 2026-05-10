"""
Agent 5 — Shortlist Report Generator
Generates a clean, human-readable shortlisting report for hiring managers.
"""
import json
from services.gemini_client import generate_text

SYSTEM_PROMPT = """You are an HR report writer. Generate a clean, human-readable 
shortlisting report for a hiring manager.

Given a validated shortlist JSON and job title, produce a structured report with:
- Executive Summary (2-3 lines summarizing the analysis)
- Pipeline Statistics (total resumes analyzed, shortlisted count, average score)
- Top Candidates table in this exact markdown format:
  | Rank | Name | Score | Key Strengths | Recommendation |
- Maybe Candidates (candidates with MAYBE recommendation, if any)
- Red Flag Candidates (candidates with red flags, if any)
- Audit Notes from Validation Agent
- Hiring Recommendation (your final 2-3 sentence advice)

Tone: Professional, concise, direct.
Format: Clean Markdown with proper headers and tables.
Do NOT include any JSON in the report.
Do NOT add fictional information — only use data from the input."""


def generate_report(validated_result, jd_title=""):
    """
    Generate a markdown shortlisting report.
    
    Args:
        validated_result: Dict from Agent 4 with validated_shortlist and audit_notes
        jd_title: Job title string for the report header
        
    Returns:
        dict: Contains 'markdown_report' and 'summary_data'
    """
    shortlist = validated_result.get("validated_shortlist", [])
    audit_notes = validated_result.get("audit_notes", "")
    
    prompt = f"""Generate a shortlisting report for the following:

JOB TITLE: {jd_title}

VALIDATED SHORTLIST:
{json.dumps(shortlist, indent=2)}

AUDIT NOTES: {audit_notes}

Total resumes analyzed: {len(shortlist)}"""
    
    markdown_report = generate_text(
        prompt=prompt,
        system_prompt=SYSTEM_PROMPT
    )
    
    # Build structured summary data for the UI
    yes_candidates = [c for c in shortlist if c.get("validated_recommendation") == "YES"]
    maybe_candidates = [c for c in shortlist if c.get("validated_recommendation") == "MAYBE"]
    no_candidates = [c for c in shortlist if c.get("validated_recommendation") == "NO"]
    
    avg_score = 0
    if shortlist:
        avg_score = round(sum(c.get("validated_score", 0) for c in shortlist) / len(shortlist), 1)
    
    top_candidates = []
    for i, c in enumerate(shortlist[:5]):
        top_candidates.append({
            "rank": i + 1,
            "name": c.get("candidate_name", "Unknown"),
            "score": c.get("validated_score", 0),
            "recommendation": c.get("validated_recommendation", "NO"),
            "strengths": c.get("strengths", []),
            "weaknesses": c.get("weaknesses", []),
            "skills_matched": c.get("skills_match", {}).get("matched", []),
            "skills_missing": c.get("skills_match", {}).get("missing", []),
            "source_file": c.get("source_file", ""),
            "reasoning": c.get("reasoning", ""),
            "validation_status": c.get("validation_status", "APPROVED"),
            "adjustment_reason": c.get("adjustment_reason")
        })
    
    summary_data = {
        "job_title": jd_title,
        "total_analyzed": len(shortlist),
        "shortlisted_count": len(yes_candidates),
        "maybe_count": len(maybe_candidates),
        "rejected_count": len(no_candidates),
        "average_score": avg_score,
        "top_candidates": top_candidates,
        "audit_notes": audit_notes
    }
    
    return {
        "markdown_report": markdown_report,
        "summary_data": summary_data
    }
