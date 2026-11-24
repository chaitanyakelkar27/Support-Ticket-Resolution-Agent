"""
logger.py — Structured log.txt writer for the hackathon chat transcript.

The judges read log.txt to evaluate AI fluency, reasoning quality,
and how well the agent traces its decisions. Each ticket gets a
clearly delimited entry with: input, triage reasoning, retrieval
context, generation output, and final decision.
"""
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from config import LOG_PATH, LOG_DIR, RUN_LOG_PATH

# ── Python stdlib logging setup ──────────────────────────────────────────────

def setup_logging(verbose: bool = False) -> None:
    """Configure logging to stdout and run.log (log.txt is reserved for the transcript)."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # Windows consoles default to cp1252, which can't encode characters such as "→".
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    level = logging.DEBUG if verbose else logging.INFO
    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

    handlers = [
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(RUN_LOG_PATH, mode="a", encoding="utf-8"),
    ]

    logging.basicConfig(level=level, format=fmt, handlers=handlers)
    logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
    logging.getLogger("faiss").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


# ── Transcript logger ─────────────────────────────────────────────────────────

class TranscriptLogger:
    """
    Writes human-readable, judge-friendly entries to log.txt.
    
    Each entry is fenced with === markers for easy parsing.
    The format is designed to demonstrate:
      1. Clear reasoning chains (required for judge interview)
      2. Retrieval grounding (required for corpus fidelity scoring)
      3. Decision traceability (required for output CSV scoring)
    """

    def __init__(self, log_path: Path = LOG_PATH):
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._session_start()

    def _write(self, text: str) -> None:
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(text + "\n")

    def _session_start(self) -> None:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._write(f"\n{'='*80}")
        self._write(f"SESSION START: {ts}")
        self._write(f"{'='*80}\n")

    def log_ticket(
        self,
        row_index: int,
        issue: str,
        subject: str,
        company: str,
        triage_result: Any,
        retrieved_chunks: List[Dict[str, Any]],
        generation_result: Any,
        final_status: str,
        final_response: str,
        final_justification: str,
        deterministic_escalation: Optional[Dict] = None,
    ) -> None:
        """Write a complete, structured log entry for one ticket."""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sep = "-" * 60

        lines = [
            f"\n{'='*80}",
            f"TICKET #{row_index:04d} | {ts}",
            f"{'='*80}",
            "",
            "── INPUT ──────────────────────────────────────────────────",
            f"  Company   : {company}",
            f"  Subject   : {subject or '(none)'}",
            f"  Issue     : {issue[:300]}{'...' if len(issue) > 300 else ''}",
            "",
        ]

        # Deterministic escalation layer
        if deterministic_escalation:
            lines += [
                "── SAFETY LAYER (Deterministic) ───────────────────────────",
                f"  ⚠ Pattern matched : {deterministic_escalation.get('matched_pattern')}",
                f"  Escalation reason : {deterministic_escalation.get('escalation_reason')}",
                f"  Product area      : {deterministic_escalation.get('product_area')}",
                "",
            ]

        # LLM triage result
        lines += [
            "── LLM TRIAGE RESULT ──────────────────────────────────────",
            f"  Domain         : {getattr(triage_result, 'domain', 'N/A')}",
            f"  Product Area   : {getattr(triage_result, 'product_area', 'N/A')}",
            f"  Request Type   : {getattr(triage_result, 'request_type', 'N/A')}",
            f"  Status         : {getattr(triage_result, 'status', 'N/A')}",
            f"  Escalation     : {getattr(triage_result, 'escalation_reason', '') or 'N/A'}",
            f"  Reasoning      : {getattr(triage_result, 'triage_reasoning', '')}",
            "",
        ]

        # Retrieval results
        if retrieved_chunks:
            lines += ["── RETRIEVAL CONTEXT ───────────────────────────────────────"]
            for i, chunk in enumerate(retrieved_chunks, 1):
                lines += [
                    f"  [{i}] {chunk.get('domain')} | {chunk.get('source_file')} | score={chunk.get('score', 0):.3f}",
                    f"      {chunk.get('text', '')[:200]}{'...' if len(chunk.get('text','')) > 200 else ''}",
                ]
            lines.append("")
        else:
            lines += ["── RETRIEVAL CONTEXT ─── (skipped — escalation path)", ""]

        # Generation result
        lines += [
            "── GENERATION RESULT ──────────────────────────────────────",
            f"  Insufficient ctx : {getattr(generation_result, 'is_insufficient', 'N/A')}",
            f"  Justification    : {getattr(generation_result, 'justification', 'N/A')}",
            "",
        ]

        # Final output
        lines += [
            "── FINAL OUTPUT ───────────────────────────────────────────",
            f"  status       : {final_status}",
            f"  product_area : {getattr(triage_result, 'product_area', 'N/A')}",
            f"  request_type : {getattr(triage_result, 'request_type', 'N/A')}",
            f"  justification: {final_justification}",
            f"  response     : {final_response[:400]}{'...' if len(final_response) > 400 else ''}",
            "",
        ]

        self._write("\n".join(lines))

    def log_summary(self, total: int, replied: int, escalated: int, errors: int) -> None:
        """Write a session summary at the end of a run."""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = [
            f"\n{'='*80}",
            f"SESSION SUMMARY | {ts}",
            f"{'='*80}",
            f"  Total tickets   : {total}",
            f"  Replied         : {replied}  ({100*replied/max(total,1):.1f}%)",
            f"  Escalated       : {escalated}  ({100*escalated/max(total,1):.1f}%)",
            f"  Errors          : {errors}",
            f"{'='*80}\n",
        ]
        self._write("\n".join(lines))
