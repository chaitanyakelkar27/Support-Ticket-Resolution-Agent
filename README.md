# HackerRank Orchestrate 2026 — Support Triage Agent

> A lightweight, thermal-safe support ticket triage agent that resolves real customer tickets for **HackerRank**, **Claude (Anthropic)**, and **Visa**. Uses a curated in-memory knowledge base with TF-IDF retrieval and Groq's LLM for grounded response generation.

**Final Results: 27/29 tickets replied (93.1%), 2 escalated, 0 errors.**

> [!NOTE]
> This repository contains commits made after the official HackerRank Orchestrate 2026 result declaration (May 15, 2026, 12:00 PM IST). Commits after that timestamp are for documentation quality, cleanup, and explanation clarity. The core solution logic was built during the 24-hour hackathon.

---

## Table of Contents

- [Recruiter Snapshot](#recruiter-snapshot)
- [Architecture](#architecture)
- [How It Works](#how-it-works)
- [Technical Deep Dive](#technical-deep-dive)
- [Difficulties Faced](#difficulties-faced--how-we-tackled-them)
- [Setup & Running](#setup)
- [Repository Layout](#repository-layout)
- [Design Decisions](#design-decisions)
- [License](#license)

---

## Recruiter Snapshot

Built for **HackerRank Orchestrate 2026**, this project is an AI support automation system that triages and resolves customer tickets across three domains (HackerRank, Claude, Visa).

- Designed a safety-first ticket resolution pipeline with deterministic escalation for high-risk requests
- Implemented lightweight retrieval and grounded response generation to reduce hallucinations
- Delivered **27/29 replied tickets (93.1%)**, **2 escalated**, and **0 processing errors**
- Optimized for low-resource hardware by replacing heavy embeddings with curated TF-IDF retrieval

---

## Architecture

The system uses a staged control-flow pipeline:

1. **Deterministic pre-LLM safety gate** — immediate escalation on matched high-risk patterns
2. **LLM triage** — structured JSON output for domain, product area, request type, status, and reasoning
3. **Retrieval layer** — TF-IDF ranking over curated documentation chunks with optional domain score bonus
4. **Grounded LLM generation** — response + justification based strictly on retrieved context
5. **Fail-safe output policy** — escalate on parsing failure, harmful intent, or insufficient context

### Reliability & Safety Strategy

- **Defense in depth**: deterministic rules prevent dangerous auto-replies even if LLM behavior drifts
- **Deterministic generation**: temperature set to 0 for reproducibility
- **Structured outputs**: JSON parsing and validation for triage and generation steps
- **Safe defaults**: any exception path resolves to escalation instead of speculative reply

---

## How It Works

```
Ticket Input
    │
    ▼
[1] Deterministic Safety Guardrails  (escalation_rules.py)
    │  Catches fraud, account takeover, legal threats, prompt injection
    │  Fires BEFORE any LLM call — zero hallucination risk
    │
    ▼
[2] LLM Triage & Classification      (classifier.py)
    │  Groq LLM → domain, product_area, request_type, status
    │
    ├── status=escalated → skip to output
    │
    ▼
[3] TF-IDF Retrieval                 (retriever.py)
    │  Query against 30 curated knowledge chunks
    │  Domain boost for matching company
    │
    ▼
[4] Grounded RAG Generation          (generator.py)
    │  Groq LLM + retrieved context → customer response
    │
    ▼
[5] Output CSV + Transcript Log      (agent.py + logger.py)
```

---

## Technical Deep Dive

### Problem Statement

Given a mixed-domain support ticket dataset, build an automated agent that can:

1. Classify ticket intent and domain
2. Provide accurate, grounded responses when possible
3. Safely escalate risky or unanswerable cases

See [`docs/problem_statement.md`](./docs/problem_statement.md) for the full task spec and [`docs/evaluation_criteria.md`](./docs/evaluation_criteria.md) for the scoring rubric.

### Resource-Constrained Engineering Decisions

- Replaced full-scale embedding-based indexing with a curated in-memory corpus due to thermal and memory constraints
- Used scikit-learn TF-IDF for fast startup and stable runtime on low-spec hardware
- Switched to a rate-limit-friendly model tier and introduced request pacing

### Evaluation Outcome

| Metric | Value |
|--------|-------|
| Tickets replied | 27 / 29 |
| Tickets escalated | 2 |
| Processing errors | 0 |
| Reply rate | **93.1%** |

Escalations were safety-driven (prompt injection and harmful-action class cases).

---

## Difficulties Faced & How We Tackled Them

### 1. Laptop Thermal Shutdown (the biggest problem)

**Problem:** The original architecture used FAISS + sentence-transformers to vectorize ~600 markdown files. On a low-spec laptop, this consumed all CPU/RAM and caused thermal shutdown before the index could finish.

**Solution:** Completely abandoned file-based RAG. Manually curated ~30 high-quality documentation chunks into a hardcoded `knowledge_base.py`. Rewrote the retriever to use scikit-learn's TF-IDF (sparse matrix, ~1MB RAM) — builds in under 1 second with zero file I/O.

### 2. Groq API Rate Limits (429 Too Many Requests)

**Problem:** The free Groq tier has tight limits — the 70b model's 100K tokens/day quota was exhausted in two runs.

**Solution:** Switched to `llama-3.1-8b-instant` with a 5-second inter-ticket delay. Higher daily limits, faster resets, sustainable for all 29 tickets.

### 3. Critical .env Loading Bug

**Problem:** `config.py` read `os.environ.get()` at module import time, before `load_dotenv()` was called — `.env` values were silently ignored.

**Solution:** Added `load_dotenv()` at the top of `config.py` so env vars load before any access.

### 4. False Positive Escalation on "issue" → "sue"

**Problem:** Pattern `"sue"` matched as a substring of `"issue"`, escalating normal tickets as legal threats.

**Solution:** Changed to multi-word patterns: `"i will sue"`, `"going to sue"`.

### 5. Over-Aggressive Escalation by the LLM

**Problem:** The triage prompt said "when in doubt, escalate" — the LLM escalated tickets we could actually answer (billing, identity theft, refunds).

**Solution:** Rewrote prompt to strongly prefer `status=replied` with explicit examples. Reply rate jumped from 37.9% to 93.1%.

### 6. 8b Model Instruction Following

**Problem:** `llama-3.1-8b-instant` is less capable at following nuanced instructions — still escalated 18/29 tickets.

**Solution:** Made prompts extremely explicit and unambiguous. Removed hedging language. The 8b model responds much better to direct, forceful instructions.

---

## Setup

### Prerequisites

- Python 3.10+
- A **free** Groq API key ([console.groq.com](https://console.groq.com) — no credit card needed)

### Install

```bash
# Clone and install dependencies
git clone https://github.com/chaitanyakelkar27/Support-Ticket-Resolution-Agent.git
cd Support-Ticket-Resolution-Agent
pip install -r requirements.txt
```

### Configure

```bash
cp .env.example .env
# Edit .env: set GROQ_API_KEY=your_key_here
```

**Model:** `llama-3.1-8b-instant` (Groq free tier, no payment required)

### Running

```bash
# Full run on support_tickets.csv (produces output.csv)
cd code
python main.py --rebuild-index

# Quick test on sample data
python main.py --sample --limit 5
```

---

## Repository Layout

```
.
├── code/                           # Agent source code
│   ├── main.py                     # CLI entry point, CSV I/O, progress tracking
│   ├── agent.py                    # Pipeline orchestrator — chains all stages
│   ├── classifier.py               # LLM triage, domain classification, status decision
│   ├── retriever.py                # TF-IDF retrieval over in-memory knowledge base
│   ├── generator.py                # Grounded RAG response generation
│   ├── knowledge_base.py           # Curated documentation chunks (HR, Claude, Visa)
│   ├── escalation_rules.py         # Deterministic pre-LLM safety guardrails
│   ├── prompts.py                  # All LLM prompt templates
│   ├── config.py                   # Constants, paths, model config
│   ├── logger.py                   # Structured transcript writer
│   └── requirements.txt            # Python dependencies (also at root)
├── data/                           # Support corpus (HackerRank, Claude, Visa docs)
├── docs/                           # Hackathon documentation
│   ├── problem_statement.md        # Full task description and I/O schema
│   ├── evaluation_criteria.md      # Scoring rubric
│   ├── AGENTS.md                   # Rules for AI coding tools
│   └── CLAUDE.md                   # Claude Code config pointer
├── support_tickets/                # Test inputs and outputs
│   ├── sample_support_tickets.csv  # Inputs + expected outputs (for development)
│   ├── support_tickets.csv         # Inputs only (run agent on these)
│   └── output.csv                  # Agent predictions (gitignored)
├── .env.example                    # Safe template for API keys
├── .gitignore                      # Keeps secrets and build artifacts out
├── requirements.txt                # Python dependencies
├── LICENSE                         # MIT License
└── README.md                       # You are here
```

---

## Design Decisions

**Why a hardcoded knowledge base instead of full RAG?**
Hardware constraints. The laptop couldn't build a vector index over ~600 files without thermal shutdown. The curated knowledge base trades breadth for reliability — it covers the most common support topics and builds instantly.

**Why TF-IDF instead of embeddings?**
TF-IDF via scikit-learn uses ~1MB RAM and builds in milliseconds. Neural embeddings (sentence-transformers) require loading a 90MB model — too heavy for our hardware. TF-IDF with n-grams provides surprisingly good retrieval quality for a small, curated corpus.

**Why llama-3.1-8b-instant instead of a larger model?**
The 70b model produces better responses but has a 100K tokens/day limit on Groq's free tier. We exhausted that quota during development. The 8b model has much higher limits and is fast enough for our use case.

**Why deterministic escalation rules?**
LLMs can occasionally misclassify dangerous requests. The `escalation_rules.py` layer guarantees that account takeover, fraud, legal threats, and prompt injection are never auto-replied to — regardless of LLM output.

**Why raw Groq SDK instead of LangChain?**
Fewer dependencies, full control over prompts and retry logic, easier to debug, and more honest to explain in an interview.

**Why temperature=0?**
Deterministic, reproducible outputs.

---

## License

This project is licensed under the [MIT License](./LICENSE).