"""
config.py — Central configuration for the Support Triage Agent.
All paths, model names, thresholds, and constants live here.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load code/.env BEFORE reading any os.environ values. override=True so the .env
# file wins over stale variables already set in the shell.
load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env", override=True)

# ── Repository root (two levels up from code/) ────────────────────────────────
REPO_ROOT = Path(__file__).resolve().parent.parent

# ── Data corpus paths ─────────────────────────────────────────────────────────
DATA_DIR = REPO_ROOT / "data"

# ── Support tickets paths ────────────────────────────────────────────────────
SUPPORT_TICKETS_DIR = REPO_ROOT / "support_tickets"
SAMPLE_CSV = SUPPORT_TICKETS_DIR / "sample_support_tickets.csv"
INPUT_CSV = SUPPORT_TICKETS_DIR / "support_tickets.csv"
OUTPUT_CSV = SUPPORT_TICKETS_DIR / "output.csv"

# ── Log transcript path ───────────────────────────────────────────────────────
LOG_DIR = Path.home() / "hackerrank_orchestrate"
LOG_PATH = LOG_DIR / "log.txt"          # structured per-ticket transcript
RUN_LOG_PATH = LOG_DIR / "run.log"      # Python logging output (INFO/DEBUG lines)

# ── Model configuration ───────────────────────────────────────────────────────
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
MAX_TOKENS_TRIAGE = 1500        # headroom: gpt-oss reasoning tokens count against this
MAX_TOKENS_GENERATION = 2000
LLM_TEMPERATURE = 0.0                           # Deterministic outputs

# ── Retrieval configuration ───────────────────────────────────────────────────
CHUNK_SIZE = 1000           # target characters per chunk
MIN_CHUNK_CHARS = 80        # drop tiny fragments (nav links, headings only)
TOP_K_RETRIEVAL = 5         # number of chunks to retrieve per query
DOMAIN_SCORE_BONUS = 0.3   # boost for chunks matching declared company domain
PACING_SECONDS = float(os.environ.get("PACING_SECONDS", "0"))  # optional pause after each LLM-using ticket; 429s are handled by retry/backoff
MAX_CHUNKS_PER_FILE = 2     # diversity cap per source article
MIN_RELEVANCE_SCORE = 0.1   # raw TF-IDF cosine below this = not relevant enough to answer from

# ── Domain labels (must match company column values exactly) ──────────────────
DOMAIN_HACKERRANK = "HackerRank"
DOMAIN_CLAUDE = "Claude"
DOMAIN_VISA = "Visa"
DOMAIN_UNKNOWN = "Unknown"
VALID_DOMAINS = {DOMAIN_HACKERRANK, DOMAIN_CLAUDE, DOMAIN_VISA, DOMAIN_UNKNOWN}

# ── Output column names ───────────────────────────────────────────────────────
OUTPUT_COLUMNS = ["status", "product_area", "response", "justification", "request_type"]
INPUT_COLUMNS = ["issue", "subject", "company"]

# ── Allowed output values (for validation) ────────────────────────────────────
VALID_STATUS = {"replied", "escalated"}
VALID_REQUEST_TYPES = {"product_issue", "feature_request", "bug", "invalid"}
