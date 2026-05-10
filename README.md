# HR Resume Shortlister — Agentic AI System

A production-ready, multi-agent AI pipeline designed to automate and enhance the HR resume shortlisting process. The system accepts candidate resumes (PDF/DOCX) and a Job Description (JD), utilizing advanced Large Language Models (LLMs) and Vector Databases to parse, retrieve, score, and validate candidates in real-time.

![HR Dashboard Preview](frontend/assets/screenshot.png) *(Note: Add screenshot to frontend/assets/)*

## Features
- **5-Agent Architecture:** A strictly orchestrated pipeline including JD Parsing, Semantic Retrieval, Resume Scoring, Validation/Audit, and Report Generation.
- **Semantic Search:** Fast, deduplicated vector retrieval using FAISS and Cosine Similarity.
- **Real-Time Monitoring:** Server-Sent Events (SSE) stream the pipeline's progress directly to a premium dark-mode UI.
- **Structured Output Enforcement:** Employs strict JSON parsing to ensure AI models follow scoring rules and penalty conditions.
- **Local Document Processing:** Parses documents securely on the backend before sending text chunks to the LLM.

---

## 🛑 Mandatory Disclosure

### 1. LLM Model Chosen
- **Reasoning & Orchestration:** `gemini-2.5-flash`
  - **Why?** Chosen for its exceptionally fast inference speed, large context window, and high accuracy in structured data extraction (JSON). It is significantly more cost-efficient and faster than larger models while maintaining the necessary reasoning capabilities for complex resume-to-JD comparisons.
- **Embeddings:** `gemini-embedding-001` (3072 dimensions)
  - **Why?** Provides high-dimensional, nuanced semantic representations of text, making it ideal for the semantic matching of specific skills and abstract experience descriptions.

### 2. Agent Framework Used
- **Framework:** **Custom Native Python Orchestrator**
  - **Why?** Rather than using heavy, abstracted frameworks like LangChain, CrewAI, or AutoGen, this system utilizes a custom-built, lightweight sequential orchestrator. This design decision was made to ensure:
    - **Zero Abstraction Overhead:** Absolute control over every prompt and API call.
    - **Determinism:** Strict JSON schema enforcement and parsing at every agent hand-off.
    - **Real-Time Streaming:** Deep integration with Flask's Server-Sent Events (SSE) to broadcast live agent state to the frontend without middleware interference.

### 3. Security Risk Mitigation
Security and privacy are critical when handling PII (Personally Identifiable Information) in resumes. The following mitigations have been implemented:

- **Prompt Injection Defense:** 
  - Candidate resumes are treated strictly as *data*, not instructions. The agents enforce strict `response_mime_type="application/json"` formats with low temperatures (`0.1`), ensuring the LLM focuses only on extracting data to fit the schema rather than executing malicious text hidden in a resume.
  - The Validation Agent (Agent 4) acts as a secondary audit layer to detect anomalies or biased scoring that could result from injection attempts.
- **Data Privacy & Storage:**
  - **Local Vector DB:** Embeddings are stored in a local `FAISS` index (`backend/faiss_index`) rather than being transmitted to a third-party cloud database (like Pinecone).
  - **Local Parsing:** Files are parsed securely on the server using `PyMuPDF` and `python-docx`. The original files are kept strictly on the backend.
- **Credential Handling:**
  - API keys are completely isolated from the frontend. The `GEMINI_API_KEY` is managed via a `.env` file on the server.
  - While the UI allows updating the key for ease of use in local deployments, the key is immediately transmitted securely and saved to the backend `.env` file, never exposed in client-side JavaScript.
- **File Upload Security:**
  - Strict file extension whitelisting (`ALLOWED_EXTENSIONS = {"pdf", "docx"}`).
  - File sanitization using `werkzeug.utils.secure_filename` to prevent directory traversal attacks.
  - Enforced `MAX_CONTENT_LENGTH` (50MB) to mitigate Denial of Service (DoS) via massive file uploads.

---

## Architecture Overview

```mermaid
graph TD
    JD["Job Description"] --> A1["Agent 1: JD Parser (JSON)"]
    Resumes["Resumes (PDF/DOCX)"] --> Ext["Text Extraction"]
    Ext --> Emb["Gemini Embeddings"]
    Emb --> FAISS["FAISS Vector DB"]
    
    A1 --> A2["Agent 2: Resume Retrieval"]
    FAISS -.->|Semantic Search| A2
    
    A2 --> A3["Agent 3: Resume Scorer"]
    A3 --> A4["Agent 4: Validator (Audit)"]
    A4 --> A5["Agent 5: Report Generator"]
    A5 --> UI["Final Markdown Report & UI Stats"]
```

## Setup & Installation

### Prerequisites
- Python 3.10+
- Google Gemini API Key

### Installation

1. **Clone the repository and navigate to the project directory:**
   ```bash
   cd travel assignment
   ```

2. **Install the dependencies:**
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Configure Environment:**
   Create a `.env` file in the root directory (or enter your key in the web UI later):
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   ```

4. **Run the Application:**
   ```bash
   python backend/app.py
   ```

5. **Access the Dashboard:**
   Open your browser and navigate to `http://localhost:5000`

## Usage Workflow
1. Navigate to the dashboard.
2. Drag and drop PDF or DOCX resumes into the Upload zone (they will automatically upload, parse, and index into FAISS).
3. Paste a Job Description into the JD text area.
4. Click **"Analyze & Shortlist"**.
5. Watch the real-time agent pipeline progress bar.
6. Review the generated candidate cards and the comprehensive markdown report.
