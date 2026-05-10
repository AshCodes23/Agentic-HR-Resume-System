"""
Agent 2 — Resume Retrieval Agent
Generates semantic search queries from JD and retrieves candidates from FAISS.
"""
import json
from services.gemini_client import generate_json

SYSTEM_PROMPT = """You are a resume retrieval agent working with a FAISS vector 
database of candidate resumes.

Given a structured JD JSON object, generate 3 semantic search 
queries to retrieve the most relevant resumes.

Return ONLY a JSON object:
{
  "query_1": "",
  "query_2": "",
  "query_3": ""
}

Rules:
- query_1 must be skills-focused (target technical skills and tools mentioned)
- query_2 must be experience-focused (target years of experience and domain expertise)
- query_3 must be role-title/domain focused (target job titles and industry)
- Queries must be natural language sentences, not keyword dumps
- Each query must target a different dimension of the JD
- Make queries specific enough to find highly relevant candidates
- Return ONLY the JSON. No explanation."""


def generate_search_queries(jd_json):
    """
    Generate 3 semantic search queries from structured JD.
    
    Args:
        jd_json: Structured JD dict from Agent 1
        
    Returns:
        list: Three search query strings
    """
    prompt = f"Generate search queries for this job description:\n{json.dumps(jd_json, indent=2)}"
    
    result = generate_json(
        prompt=prompt,
        system_prompt=SYSTEM_PROMPT
    )
    
    queries = [
        result.get("query_1", ""),
        result.get("query_2", ""),
        result.get("query_3", "")
    ]
    
    # Filter out empty queries
    queries = [q for q in queries if q.strip()]
    
    return queries


def retrieve_candidates(jd_json, faiss_store):
    """
    Full retrieval pipeline: generate queries → search FAISS → deduplicate.
    
    Args:
        jd_json: Structured JD dict from Agent 1
        faiss_store: FAISSStore instance
        
    Returns:
        tuple: (queries_list, candidates_list)
    """
    queries = generate_search_queries(jd_json)
    
    if not queries:
        return [], []
    
    candidates = faiss_store.multi_query_search(queries)
    
    return queries, candidates
