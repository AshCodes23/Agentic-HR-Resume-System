"""
Configuration module for the HR Resume Shortlisting System.
Loads environment variables and defines model/system constants.
"""
import os
from dotenv import load_dotenv

# Load .env from project root (with override to always use latest value)
_env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
load_dotenv(_env_path, override=True)

# ── Gemini API ───────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_FLASH_MODEL = "gemini-2.5-flash"
EMBEDDING_MODEL = "models/gemini-embedding-001"

# ── FAISS Config ─────────────────────────────────────────────
FAISS_INDEX_PATH = os.path.join(os.path.dirname(__file__), "faiss_index")
TOP_K_PER_QUERY = 10          # Results per semantic query
MAX_CANDIDATES = 15           # Max unique candidates after dedup
EMBEDDING_DIMENSION = 3072     # gemini-embedding-001 output dimension

# ── Upload Config ────────────────────────────────────────────
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
ALLOWED_EXTENSIONS = {"pdf", "docx"}
MAX_FILE_SIZE_MB = 10

# ── Logging ──────────────────────────────────────────────────
LOG_FOLDER = os.path.join(os.path.dirname(__file__), "logs")

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(LOG_FOLDER, exist_ok=True)
os.makedirs(FAISS_INDEX_PATH, exist_ok=True)
