"""
Flask Application — HR Resume Shortlisting API Server
Serves the frontend and provides REST API + SSE for the agent pipeline.
"""
import os
import json
import uuid
import time
import threading
from datetime import datetime
from flask import Flask, request, jsonify, Response, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS, LOG_FOLDER, GEMINI_API_KEY
from services.faiss_store import FAISSStore
from services.resume_parser import parse_resume
from agents.jd_parser import parse_jd
from agents.resume_retriever import retrieve_candidates
from agents.resume_scorer import score_all_resumes
from agents.validator import validate_scores
from agents.report_generator import generate_report

# ── Flask Setup ──────────────────────────────────────────────
app = Flask(__name__, static_folder=None)
CORS(app)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max upload

# ── Global State ─────────────────────────────────────────────
faiss_store = FAISSStore()
pipeline_jobs = {}  # job_id → {status, progress, results, events}

# Frontend path
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")


# ── Helpers ──────────────────────────────────────────────────
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_audit_log(job_id, data):
    """Save full pipeline audit trail to JSON."""
    log_path = os.path.join(LOG_FOLDER, f"{job_id}.json")
    with open(log_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False, default=str)


def emit_event(job_id, event_type, data):
    """Push an SSE event to the job's event queue."""
    if job_id in pipeline_jobs:
        event = {
            "type": event_type,
            "data": data,
            "timestamp": datetime.now().isoformat()
        }
        pipeline_jobs[job_id]["events"].append(event)


# ── Static File Serving ──────────────────────────────────────
@app.route('/')
def serve_index():
    return send_from_directory(FRONTEND_DIR, 'index.html')


@app.route('/css/<path:filename>')
def serve_css(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, 'css'), filename)


@app.route('/js/<path:filename>')
def serve_js(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, 'js'), filename)


@app.route('/assets/<path:filename>')
def serve_assets(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, 'assets'), filename)


# ── API: Health Check ────────────────────────────────────────
@app.route('/api/health')
def health():
    return jsonify({
        "status": "ok",
        "resumes_indexed": faiss_store.count,
        "api_key_set": bool(GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here"),
        "timestamp": datetime.now().isoformat()
    })


# ── API: Set API Key ─────────────────────────────────────────
@app.route('/api/set-key', methods=['POST'])
def set_api_key():
    """Allow setting the Gemini API key from the UI."""
    data = request.get_json()
    api_key = data.get("api_key", "").strip()
    
    if not api_key:
        return jsonify({"error": "API key is required"}), 400
    
    # Write to .env file
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    with open(env_path, 'w') as f:
        f.write(f"GEMINI_API_KEY={api_key}\n")
    
    # Update in-memory config
    import config
    config.GEMINI_API_KEY = api_key
    
    # Reconfigure the SDK
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    
    return jsonify({"status": "ok", "message": "API key updated successfully"})


# ── API: Upload Resumes ──────────────────────────────────────
@app.route('/api/upload-resumes', methods=['POST'])
def upload_resumes():
    """Upload resume files, parse them, and add to FAISS index."""
    if 'files' not in request.files:
        return jsonify({"error": "No files provided"}), 400
    
    files = request.files.getlist('files')
    results = []
    errors = []
    
    for file in files:
        if not file.filename:
            continue
            
        if not allowed_file(file.filename):
            errors.append(f"{file.filename}: Unsupported format (use PDF or DOCX)")
            continue
        
        try:
            # Save file
            filename = secure_filename(file.filename)
            # Add timestamp to avoid collisions
            unique_name = f"{int(time.time())}_{filename}"
            file_path = os.path.join(UPLOAD_FOLDER, unique_name)
            file.save(file_path)
            
            # Parse text
            text = parse_resume(file_path)
            
            if not text.strip():
                errors.append(f"{filename}: Could not extract text")
                continue
            
            # Add to FAISS
            resume_id = str(uuid.uuid4())
            faiss_store.add_resume(resume_id, filename, text)
            
            results.append({
                "id": resume_id,
                "filename": filename,
                "text_length": len(text),
                "status": "indexed"
            })
            
        except Exception as e:
            errors.append(f"{file.filename}: {str(e)}")
    
    # Save FAISS index to disk
    if results:
        faiss_store.save_index()
    
    return jsonify({
        "indexed": len(results),
        "errors": len(errors),
        "total_in_index": faiss_store.count,
        "results": results,
        "error_details": errors
    })


# ── API: Clear Index ─────────────────────────────────────────
@app.route('/api/clear-index', methods=['POST'])
def clear_index():
    """Clear all resumes from the FAISS index."""
    faiss_store.clear()
    faiss_store.save_index()
    
    # Clear upload folder
    for f in os.listdir(UPLOAD_FOLDER):
        fp = os.path.join(UPLOAD_FOLDER, f)
        if os.path.isfile(fp):
            os.remove(fp)
    
    return jsonify({"status": "ok", "message": "Index cleared"})


# ── API: Analyze JD (Start Pipeline) ─────────────────────────
@app.route('/api/analyze-jd', methods=['POST'])
def analyze_jd():
    """Start the full 5-agent pipeline for a job description."""
    data = request.get_json()
    jd_text = data.get("jd_text", "").strip()
    
    if not jd_text:
        return jsonify({"error": "Job description text is required"}), 400
    
    if faiss_store.count == 0:
        return jsonify({"error": "No resumes indexed. Upload resumes first."}), 400
    
    # Create job
    job_id = str(uuid.uuid4())[:8]
    pipeline_jobs[job_id] = {
        "status": "running",
        "progress": 0,
        "current_agent": "Starting...",
        "results": None,
        "events": [],
        "created_at": datetime.now().isoformat()
    }
    
    # Run pipeline in background thread
    thread = threading.Thread(target=_run_pipeline, args=(job_id, jd_text))
    thread.daemon = True
    thread.start()
    
    return jsonify({"job_id": job_id, "status": "started"})


def _run_pipeline(job_id, jd_text):
    """Run the full 5-agent pipeline in a background thread."""
    job = pipeline_jobs[job_id]
    audit_trail = {"job_id": job_id, "started_at": datetime.now().isoformat()}
    
    try:
        # ── Agent 1: JD Parser ───────────────────────────────
        job["current_agent"] = "Agent 1: Parsing Job Description"
        job["progress"] = 10
        emit_event(job_id, "agent_start", {"agent": 1, "name": "JD Parser"})
        
        jd_json = parse_jd(jd_text)
        audit_trail["jd_parsed"] = jd_json
        
        job["progress"] = 20
        emit_event(job_id, "agent_complete", {
            "agent": 1, "name": "JD Parser",
            "result": {"role_title": jd_json.get("role_title", ""),
                       "skills_found": len(jd_json.get("must_have_skills", []))}
        })
        
        # ── Agent 2: Resume Retrieval ────────────────────────
        job["current_agent"] = "Agent 2: Retrieving Relevant Resumes"
        job["progress"] = 30
        emit_event(job_id, "agent_start", {"agent": 2, "name": "Resume Retrieval"})
        
        queries, candidates = retrieve_candidates(jd_json, faiss_store)
        audit_trail["search_queries"] = queries
        audit_trail["candidates_retrieved"] = len(candidates)
        
        if not candidates:
            job["status"] = "completed"
            job["progress"] = 100
            job["results"] = {
                "markdown_report": "# No Candidates Found\n\nNo matching resumes were found in the database.",
                "summary_data": {
                    "job_title": jd_json.get("role_title", "Unknown"),
                    "total_analyzed": 0,
                    "shortlisted_count": 0,
                    "maybe_count": 0,
                    "rejected_count": 0,
                    "average_score": 0,
                    "top_candidates": [],
                    "audit_notes": "No candidates retrieved from FAISS index."
                },
                "jd_parsed": jd_json
            }
            emit_event(job_id, "pipeline_complete", {"message": "No candidates found"})
            save_audit_log(job_id, audit_trail)
            return
        
        job["progress"] = 40
        emit_event(job_id, "agent_complete", {
            "agent": 2, "name": "Resume Retrieval",
            "result": {"queries": queries, "candidates_found": len(candidates)}
        })
        
        # ── Agent 3: Resume Scoring ──────────────────────────
        job["current_agent"] = "Agent 3: Scoring Resumes"
        job["progress"] = 50
        emit_event(job_id, "agent_start", {"agent": 3, "name": "Resume Scoring"})
        
        scored_candidates = score_all_resumes(jd_json, candidates)
        audit_trail["scored_candidates"] = scored_candidates
        
        job["progress"] = 70
        emit_event(job_id, "agent_complete", {
            "agent": 3, "name": "Resume Scoring",
            "result": {"candidates_scored": len(scored_candidates),
                       "avg_score": round(sum(c["match_score"] for c in scored_candidates) / max(len(scored_candidates), 1), 1)}
        })
        
        # ── Agent 4: Validation ──────────────────────────────
        job["current_agent"] = "Agent 4: Validating Scores"
        job["progress"] = 80
        emit_event(job_id, "agent_start", {"agent": 4, "name": "Validation"})
        
        validated_result = validate_scores(jd_json, scored_candidates)
        audit_trail["validated_result"] = validated_result
        
        job["progress"] = 90
        emit_event(job_id, "agent_complete", {
            "agent": 4, "name": "Validation",
            "result": {"audit_notes": validated_result.get("audit_notes", "")}
        })
        
        # ── Agent 5: Report Generation ───────────────────────
        job["current_agent"] = "Agent 5: Generating Report"
        emit_event(job_id, "agent_start", {"agent": 5, "name": "Report Generator"})
        
        report = generate_report(
            validated_result,
            jd_json.get("role_title", "Unknown Position")
        )
        audit_trail["report"] = report
        
        # ── Complete ─────────────────────────────────────────
        job["status"] = "completed"
        job["progress"] = 100
        job["current_agent"] = "Complete"
        job["results"] = {
            **report,
            "jd_parsed": jd_json,
            "search_queries": queries
        }
        
        emit_event(job_id, "pipeline_complete", {
            "message": "Pipeline completed successfully",
            "total_candidates": len(scored_candidates),
            "shortlisted": report["summary_data"]["shortlisted_count"]
        })
        
        audit_trail["completed_at"] = datetime.now().isoformat()
        save_audit_log(job_id, audit_trail)
        
    except Exception as e:
        job["status"] = "error"
        job["error"] = str(e)
        job["progress"] = 0
        emit_event(job_id, "pipeline_error", {"error": str(e)})
        
        audit_trail["error"] = str(e)
        audit_trail["failed_at"] = datetime.now().isoformat()
        save_audit_log(job_id, audit_trail)
        
        print(f"[Pipeline] Job {job_id} failed: {e}")
        import traceback
        traceback.print_exc()


# ── API: Pipeline Status (SSE) ───────────────────────────────
@app.route('/api/pipeline-status/<job_id>')
def pipeline_status(job_id):
    """Server-Sent Events endpoint for real-time pipeline progress."""
    if job_id not in pipeline_jobs:
        return jsonify({"error": "Job not found"}), 404
    
    def event_stream():
        last_idx = 0
        while True:
            job = pipeline_jobs.get(job_id)
            if not job:
                break
            
            # Send new events
            events = job["events"]
            while last_idx < len(events):
                event = events[last_idx]
                yield f"data: {json.dumps(event)}\n\n"
                last_idx += 1
            
            # Send periodic status update
            status_event = {
                "type": "status",
                "data": {
                    "status": job["status"],
                    "progress": job["progress"],
                    "current_agent": job.get("current_agent", "")
                }
            }
            yield f"data: {json.dumps(status_event)}\n\n"
            
            if job["status"] in ("completed", "error"):
                break
            
            time.sleep(1)
    
    return Response(
        event_stream(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection': 'keep-alive'
        }
    )


# ── API: Get Results ─────────────────────────────────────────
@app.route('/api/results/<job_id>')
def get_results(job_id):
    """Fetch completed analysis results."""
    if job_id not in pipeline_jobs:
        return jsonify({"error": "Job not found"}), 404
    
    job = pipeline_jobs[job_id]
    
    return jsonify({
        "job_id": job_id,
        "status": job["status"],
        "progress": job["progress"],
        "current_agent": job.get("current_agent", ""),
        "results": job.get("results"),
        "error": job.get("error"),
        "created_at": job.get("created_at")
    })


# ── Main ─────────────────────────────────────────────────────
if __name__ == '__main__':
    print("\n" + "="*60)
    print("  HR Resume Shortlisting - Agentic System")
    print("="*60)
    print(f"  Resumes indexed: {faiss_store.count}")
    print(f"  API key set: {bool(GEMINI_API_KEY and GEMINI_API_KEY != 'your_gemini_api_key_here')}")
    print(f"  Dashboard: http://localhost:5000")
    print("="*60 + "\n")
    
    app.run(debug=True, port=5000, threaded=True)
