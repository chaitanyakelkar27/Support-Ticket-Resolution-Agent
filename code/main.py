"""
main.py — Entry point for the Multi-Domain Support Triage Agent.

Usage:
    python main.py                          # process support_tickets.csv
    python main.py --input path/to/file.csv  # custom input file
    python main.py --rebuild-index           # force re-index the corpus
    python main.py --sample                  # run on sample_support_tickets.csv (dev mode)
    python main.py --verbose                 # enable DEBUG logging

Outputs:
    support_tickets/output.csv               # predictions for each ticket
    ~/hackerrank_orchestrate/log.txt         # full reasoning transcript
"""
import argparse
import logging
import os
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from groq import Groq

# ── Path setup: allow running from repo root OR from code/ ──────────────────
CODE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE_DIR))

from config import (  # noqa: E402
    INPUT_CSV, SAMPLE_CSV, OUTPUT_CSV, OUTPUT_COLUMNS, INPUT_COLUMNS,
    LOG_PATH,
)
from agent import SupportTriageAgent  # noqa: E402
from logger import TranscriptLogger, setup_logging  # noqa: E402
from llm_utils import FatalLLMError  # noqa: E402

logger = logging.getLogger(__name__)


# ── CLI argument parsing ──────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Multi-Domain Support Triage Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--input", "-i",
        type=Path,
        default=None,
        help="Path to input CSV (default: support_tickets/support_tickets.csv)",
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=OUTPUT_CSV,
        help=f"Path to output CSV (default: {OUTPUT_CSV})",
    )
    parser.add_argument(
        "--rebuild-index",
        action="store_true",
        help="Force rebuild the FAISS index from the corpus (ignores cached index)",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Run on sample_support_tickets.csv instead (development mode)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable DEBUG-level logging",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Process only the first N rows (useful for testing)",
    )
    return parser.parse_args()


# ── Input loading ─────────────────────────────────────────────────────────────

def load_input_csv(path: Path) -> pd.DataFrame:
    """Load and validate the input CSV."""
    if not path.exists():
        logger.error(f"Input CSV not found: {path}")
        sys.exit(1)

    df = pd.read_csv(path, dtype=str)
    logger.info(f"Loaded {len(df)} rows from {path}")

    # Normalize column names to lowercase for consistent access
    df.columns = df.columns.str.lower()

    # Ensure required columns exist (fill missing with empty string)
    for col in INPUT_COLUMNS:
        if col not in df.columns:
            logger.warning(f"Column '{col}' not found in input — filling with empty string")
            df[col] = ""

    # Normalize NaN → empty string for safe string operations
    df = df.fillna("")
    return df


# ── Output helpers ────────────────────────────────────────────────────────────

def init_output_df(input_df: pd.DataFrame) -> pd.DataFrame:
    """Create an output DataFrame with the same index as input, empty output columns."""
    out = input_df.copy()
    for col in OUTPUT_COLUMNS:
        out[col] = ""
    return out


def save_output_csv(df: pd.DataFrame, path: Path) -> None:
    """Save the output DataFrame to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    out_cols = [c for c in OUTPUT_COLUMNS if c in df.columns]
    df[out_cols].to_csv(path, index=False, encoding="utf-8")
    logger.info(f"Output written to {path}")


# ── Main pipeline ─────────────────────────────────────────────────────────────

def main() -> None:
    args = parse_args()

    # Load code/.env (wins over variables already set in the shell)
    load_dotenv(dotenv_path=CODE_DIR / ".env", override=True)

    # Setup logging
    setup_logging(verbose=args.verbose)

    logger.info("=" * 60)
    logger.info("Multi-Domain Support Triage Agent — Starting")
    logger.info("=" * 60)

    # ── API key check ─────────────────────────────────────────────
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        logger.error(
            "GROQ_API_KEY not found. Get a free key at https://console.groq.com. "
            "Set it in your .env file or export it before running."
        )
        sys.exit(1)

    # ── Resolve input path ────────────────────────────────────────
    if args.input:
        input_path = args.input
    elif args.sample:
        input_path = SAMPLE_CSV
        logger.info("Running in SAMPLE mode (development)")
    else:
        input_path = INPUT_CSV

    # ── Load input ────────────────────────────────────────────────
    input_df = load_input_csv(input_path)

    if args.limit:
        input_df = input_df.head(args.limit)
        logger.info(f"Limited to first {args.limit} rows")

    # ── Initialize agent ──────────────────────────────────────────
    groq_client = Groq(api_key=api_key)
    transcript_logger = TranscriptLogger(LOG_PATH)
    agent = SupportTriageAgent(groq_client, transcript_logger)

    logger.info("Building/loading vector index...")
    agent.initialize(
        force_rebuild_index=args.rebuild_index,
        lightweight=args.sample,
    )

    # ── Process tickets ───────────────────────────────────────────
    output_df = init_output_df(input_df)

    total = len(input_df)
    replied_count = 0
    escalated_count = 0
    error_count = 0

    logger.info(f"\nProcessing {total} tickets...\n")

    for idx, row in input_df.iterrows():
        row_num = int(idx) + 1  # 1-based for display
        try:
            result = agent.process_ticket(
                row_index=row_num,
                issue=row.get("issue", ""),
                subject=row.get("subject", ""),
                company=row.get("company", "None"),
            )

            for col, val in result.items():
                if col in output_df.columns:
                    output_df.at[idx, col] = val

            llm_calls = result.get("llm_calls", 0)

            if result["status"] == "replied":
                replied_count += 1
            else:
                escalated_count += 1

            if row_num % 10 == 0 or row_num == total:
                logger.info(
                    f"Progress: {row_num}/{total} | "
                    f"replied={replied_count} escalated={escalated_count} errors={error_count}"
                )

            # Delay only after tickets that actually hit the Groq API (429 avoidance)
            if llm_calls and row_num < total:
                time.sleep(5)

        except FatalLLMError as e:
            logger.error(f"Fatal API problem, aborting run: {e}")
            sys.exit(1)

        except Exception as e:
            logger.error(f"[Ticket #{row_num:04d}] Unhandled error: {e}", exc_info=True)
            error_count += 1
            escalated_count += 1
            output_df.at[idx, "status"] = "escalated"
            output_df.at[idx, "product_area"] = "General Support"
            output_df.at[idx, "response"] = (
                "Thank you for reaching out. Your request requires human review. "
                "A support agent will follow up with you shortly."
            )
            output_df.at[idx, "justification"] = "Processing error — escalated as precaution"
            output_df.at[idx, "request_type"] = "product_issue"

    # ── Write output ──────────────────────────────────────────────
    save_output_csv(output_df, args.output)

    # ── Write summary ─────────────────────────────────────────────
    agent.finalize(total, replied_count, escalated_count, error_count)

    # ── Terminal summary ──────────────────────────────────────────
    print("\n" + "=" * 60)
    print("TRIAGE AGENT COMPLETE")
    print("=" * 60)
    print(f"  Total tickets  : {total}")
    print(f"  Replied        : {replied_count} ({100 * replied_count / max(total, 1):.1f}%)")
    print(f"  Escalated      : {escalated_count} ({100 * escalated_count / max(total, 1):.1f}%)")
    print(f"  Errors         : {error_count}")
    print(f"  Output CSV     : {args.output}")
    print(f"  Transcript log : {LOG_PATH}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
