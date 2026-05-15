# HackerRank Orchestrate 2026 - Support Triage Agent

## Important Note on Commit Timeline

This repository contains commits made after the official HackerRank Orchestrate 2026 result declaration.

- Competition result declaration time reference: **May 15, 2026, 12:00 PM IST**
- Commits made after this timestamp are for documentation quality, cleanup, and explanation clarity
- Core solution logic and evaluation outcome were already achieved during the hackathon run

## Project Context

This project was built for **HackerRank Orchestrate 2026**. The challenge was to build an AI agent that can resolve real support tickets safely and accurately using the provided support datasets.

## Overview

A lightweight, thermal-safe support ticket triage agent that resolves real customer tickets for **HackerRank**, **Claude (Anthropic)**, and **Visa**. Uses a curated in-memory knowledge base with TF-IDF retrieval and Groq's LLM for grounded response generation.

**Final Results: 27/29 tickets replied (93.1%), 2 escalated, 0 errors.**

## Solution Summary

The solution is a safety-first, multi-stage support workflow designed to maximize accurate auto-replies while minimizing risky automation.

1. **Deterministic safety guardrails first**: high-risk requests (prompt injection, legal/safety crisis patterns, account takeover patterns) are escalated immediately before any LLM call.
2. **LLM triage for structure**: the first LLM call classifies domain, product area, request type, and whether to proceed with reply flow.
3. **Lightweight retrieval for grounding**: TF-IDF retrieval over curated chunks selects the most relevant documentation for the ticket.
4. **Grounded response generation**: the second LLM call generates a customer-facing response strictly based on retrieved context.
5. **Fail-safe escalation path**: if context is insufficient or parsing fails, the ticket is escalated to human support by design.

This architecture intentionally favors reliability, transparency, and deterministic fallback behavior over heavy infrastructure.

## Recruiter Snapshot

Built for **HackerRank Orchestrate 2026**, this project is an AI support automation system that triages and resolves customer tickets across three domains (HackerRank, Claude, Visa).

- Designed a safety-first ticket resolution pipeline with deterministic escalation for high-risk requests
- Implemented lightweight retrieval and grounded response generation to reduce hallucinations
- Delivered **27/29 replied tickets (93.1%)**, **2 escalated**, and **0 processing errors**
- Optimized for low-resource hardware by replacing heavy embeddings with curated TF-IDF retrieval

## Technical Deep Dive (Interview Version)

### Problem Statement

Given a mixed-domain support ticket dataset, build an automated agent that can:

1. classify ticket intent and domain,
2. provide accurate, grounded responses when possible, and
3. safely escalate risky or unanswerable cases.

### Architecture

The system uses a staged control-flow pipeline:

1. **Deterministic pre-LLM safety gate**: immediate escalation on matched high-risk patterns.
2. **LLM triage**: structured JSON output for domain, product area, request type, status, and reasoning.
3. **Retrieval layer**: TF-IDF ranking over curated documentation chunks with optional domain score bonus.
4. **Grounded LLM generation**: response + justification based strictly on retrieved context.
5. **Fail-safe output policy**: escalate on parsing failure, harmful intent, or insufficient context.

### Reliability and Safety Strategy

- **Defense in depth**: deterministic rules prevent dangerous auto-replies even if LLM behavior drifts.
- **Deterministic generation setup**: temperature set to 0 for reproducibility.
- **Structured outputs**: JSON parsing and validation for triage and generation steps.
- **Safe defaults**: any exception path resolves to escalation instead of speculative reply.

### Resource-Constrained Engineering Decisions

- Replaced full-scale embedding-based indexing with a curated in-memory corpus due to thermal and memory constraints.
- Used scikit-learn TF-IDF for fast startup and stable runtime on low-spec hardware.
- Switched to a rate-limit-friendly model tier and introduced request pacing.

### Evaluation Outcome

- Ticket outcome: **27 replied / 2 escalated / 0 errors**
- Reply rate: **93.1%**
- Escalations were safety-driven (prompt injection and harmful-action class cases)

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

## Difficulties Faced & How We Tackled Them

### 1. Laptop Thermal Shutdown (the biggest problem)
**Problem:** The original architecture used FAISS + sentence-transformers to vectorize ~600 markdown files from the `data/` directory. On a low-spec laptop, this process consumed all CPU/RAM and caused the machine to overheat and shut down before the index could finish building. We tried multiple times — limiting to 100 files, reducing batch sizes, capping threads — nothing worked.

**Solution:** Completely abandoned the file-based RAG approach. Instead, we manually curated ~30 high-quality documentation chunks into a hardcoded `knowledge_base.py` file covering the most common support topics across all three domains. The retriever was rewritten to use scikit-learn's TF-IDF (sparse matrix, ~1MB RAM) over these 30 chunks — builds in under 1 second with zero file I/O.

**Trade-off:** We lost coverage of niche documentation topics, but gained 100% reliability and instant startup. The curated chunks cover billing, account management, technical troubleshooting, identity theft, card disputes, Claude errors, and education/LTI setup — which maps well to the actual ticket distribution.

### 2. Groq API Rate Limits (429 Too Many Requests)
**Problem:** The free Groq tier has very tight rate limits:
- `llama-3.3-70b-versatile`: 12,000 tokens/min, **100,000 tokens/day**
- `llama-3.1-8b-instant`: 6,000 tokens/min, much higher daily limit

We burned through the 70b model's entire daily quota (99,490/100,000 tokens) in the first two runs, leaving it completely unusable for subsequent attempts.

**Solution:** Switched to `llama-3.1-8b-instant` and added a 5-second delay between tickets to space out API calls. The 8b model has much higher daily limits and faster per-minute resets, making it sustainable for processing all 29 tickets.

### 3. Critical .env Loading Bug
**Problem:** `config.py` called `os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")` at **module import time**, before `main.py` called `load_dotenv()`. This meant the `.env` file was completely ignored — even when we set `GROQ_MODEL=llama-3.1-8b-instant` in `.env`, the code always used the 70b default and kept hitting rate limits.

**Solution:** Added `load_dotenv()` at the top of `config.py` so environment variables are loaded before any `os.environ.get()` calls execute.

### 4. False Positive Escalation on "issue" → "sue"
**Problem:** The deterministic escalation rules included the pattern `"sue"` to catch legal threats. But `"sue"` is a substring of `"issue"`, so tickets like "Issues in Project" and "Issue while taking the test" were incorrectly escalated as legal matters.

**Solution:** Changed to more specific multi-word patterns: `"i will sue"`, `"going to sue"` instead of bare `"sue"`.

### 5. Over-Aggressive Escalation by the LLM
**Problem:** The original triage prompt told the LLM to "be conservative: when in doubt, escalate" and to escalate billing, security, and legal topics. This was counterproductive because our knowledge base had clear documentation for billing disputes, identity theft, refunds, and account issues. The LLM was escalating tickets we could actually answer.

**Solution:** Rewrote the triage prompt to strongly prefer `status=replied`. Made rules explicit: "ALMOST ALL tickets should get status=replied — you MUST set status=replied unless the ticket is truly dangerous or invalid." This pushed reply rate from 37.9% to 93.1%.

### 6. 8b Model Instruction Following
**Problem:** The `llama-3.1-8b-instant` model is less capable at following complex, nuanced instructions compared to the 70b model. Early runs with the 8b model still escalated 18/29 tickets despite the prompt changes.

**Solution:** Made prompts extremely explicit and unambiguous. Removed all hedging language. Listed specific examples ("billing questions, disputes, refunds, identity theft, fraud reports → status=replied"). The 8b model responds much better to direct, forceful instructions than to nuanced guidelines.

## Setup

### Prerequisites
- Python 3.10+
- A **FREE** Groq API key (no credit card needed)

### Install

```bash
cd code/
pip install -r requirements.txt
```

### Configure

```bash
cp ../.env.example .env
# Edit .env: set GROQ_API_KEY=your_key_here
```

**Model:** `llama-3.1-8b-instant` (Groq free tier, no payment required)

## Running

```bash
# Full run on support_tickets.csv (produces output.csv)
python main.py --rebuild-index

# Quick test on sample data
python main.py --sample --limit 5
```

## Output Files

| File | Location | Description |
|------|----------|-------------|
| `output.csv` | `support_tickets/output.csv` | Agent predictions: status, product_area, response, justification, request_type |
| `log.txt` | `~/hackerrank_orchestrate/log.txt` | Full session transcript for review |

## Module Reference

| Module | Role |
|--------|------|
| `main.py` | CLI entry point, CSV I/O, progress tracking, rate limit delay |
| `agent.py` | Pipeline orchestrator — chains all stages |
| `classifier.py` | LLM Call #1: triage, domain classification, status decision |
| `retriever.py` | TF-IDF retrieval over in-memory knowledge base |
| `generator.py` | LLM Call #2: grounded RAG response generation |
| `knowledge_base.py` | Curated documentation chunks (HackerRank, Claude, Visa) |
| `escalation_rules.py` | Deterministic pre-LLM safety guardrails |
| `prompts.py` | All LLM prompt templates |
| `config.py` | Constants, paths, model config |
| `logger.py` | Structured transcript writer |

## Design Decisions

**Why a hardcoded knowledge base instead of full RAG?**
Hardware constraints. The laptop couldn't build a vector index over ~600 files without thermal shutdown. The curated knowledge base trades breadth for reliability — it covers the most common support topics and builds instantly.

**Why TF-IDF instead of embeddings?**
TF-IDF via scikit-learn uses ~1MB RAM and builds in milliseconds. Neural embeddings (sentence-transformers) require loading a 90MB model and running inference — too heavy for our hardware. TF-IDF with n-grams provides surprisingly good retrieval quality for a small, curated corpus.

**Why llama-3.1-8b-instant instead of a larger model?**
The 70b model produces better responses but has a 100K tokens/day limit on Groq's free tier. We exhausted that quota during development. The 8b model has much higher limits and is fast enough for our use case.

**Why deterministic escalation rules?**
LLMs can occasionally misclassify dangerous requests. The `escalation_rules.py` layer guarantees that account takeover, fraud, legal threats, and prompt injection are never auto-replied to — regardless of LLM output.

**Why raw Groq SDK instead of LangChain?**
Fewer dependencies, full control over prompts and retry logic, easier to debug, and more honest to explain in an interview.

**Why temperature=0?**
Deterministic, reproducible outputs.
