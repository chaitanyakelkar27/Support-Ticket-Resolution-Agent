# Support Ticket Triage Agent

> A support-ticket triage agent for **HackerRank**, **Claude (Anthropic)** and **Visa**. It decides whether a ticket can be answered from the official help-center docs, answers it with a grounded reply if so, and escalates to a human otherwise. Deterministic safety rules run before any LLM call.

Originally built in the 24-hour **HackerRank Orchestrate 2026** hackathon (results declared May 15, 2026). The commits after that date are post-hackathon improvements, listed [below](#post-hackathon-improvements).

---

## How it works

```
Ticket (issue, subject, company)
    │
    ▼
[1] Deterministic safety rules      escalation_rules.py
    │  fraud, account takeover, legal threats, safety/crisis, prompt injection
    │  whole-word matching, runs before any LLM call → escalate, no API cost
    ▼
[2] LLM triage                      classifier.py
    │  domain, request_type, status (+ reason)
    │  status=escalated → stop;  request_type=invalid → short polite reply, no docs
    ▼
[3] Retrieval                       retriever.py + corpus_loader.py
    │  TF-IDF over ~6,600 chunks of the real help-center markdown in data/
    │  stemming, domain boost, relevance threshold, ≤2 chunks per article
    │  nothing relevant → escalate (the LLM is never asked to guess)
    ▼
[4] Grounded generation             generator.py
    │  answer only from the retrieved docs, or return `insufficient_context`
    │  insufficient → escalate
    ▼
[5] Output row                      agent.py → support_tickets/output.csv
         status, product_area, response, justification, request_type
```

**Fail-safe policy:** any parse failure, missing documentation, or ambiguous ticket becomes an escalation, never a speculative reply. Bad credentials or an exhausted API quota are different: they stop the run with a clear message instead of quietly escalating every ticket.

`product_area` for answered tickets is the folder of the best-matching article (for example `screen`, `community`, `privacy`, `travel_support`).

---

## Setup

Requirements: Python 3.10+ and a free Groq API key from [console.groq.com](https://console.groq.com).

```bash
pip install -r requirements.txt
cp .env.example code/.env      # then set GROQ_API_KEY in code/.env
```

The code reads **`code/.env`** and it overrides variables already set in your shell. Settings:

| Variable | Default | Meaning |
|---|---|---|
| `GROQ_API_KEY` | — | required |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | any chat model your key can use |
| `PACING_SECONDS` | `0` | optional pause after each ticket that used the API |

Groq retires models from time to time. If a run stops with a 404 `model_not_found`, change `GROQ_MODEL`.

## Running

```bash
cd code
python main.py                         # support_tickets/support_tickets.csv → support_tickets/output.csv
python main.py --sample                # the 10 labelled development tickets
python main.py --sample --limit 3      # quick smoke test
python main.py --input my.csv --output out.csv --verbose
```

Logs go to `~/hackerrank_orchestrate/`: `log.txt` has the per-ticket reasoning transcript and `run.log` has the program log. Both are outside the repository.

## Tests

```bash
cd code
python -m unittest discover -s tests -v    # no network or API key needed
```

## Evaluation

`code/eval.py` reports quality, safety and cost metrics. It writes no logs and does not touch `output.csv`.

```bash
python eval.py --sample              # labelled sample: accuracy, escalation precision/recall, confusion, area misses
python eval.py                       # real tickets: outcome mix, escalation causes, grounding, tokens and time per ticket
python eval.py --sample --repeat 2   # adds run-to-run stability (doubles API use)
python eval.py --retrieval           # retrieval hit@1 / hit@5 / MRR over random articles, no API calls
python eval.py --safety              # safety-rule misses and false positives, no API calls
```

The **grounding** check flags any URL, phone number or money amount in a reply that does not appear in the retrieved docs, which catches invented contact details.

29 tests cover the safety rules, JSON parsing, product-area labelling, retrieval, the retry/quota policy and the agent flow (with the LLM mocked).

---

## Status and known limits

- On the 10 labelled sample tickets, `status` and `request_type` match the expected answers on 10 of 10, and `product_area` on 5 of 10. The sample was used to tune prompts and rules, so treat these as optimistic.
- The 29 real tickets have no answer key, so there is no accuracy figure for them. A run reads roughly half answered and half escalated, and most escalations are tickets that need a human (refunds, payment problems, outages, vague requests).
- Retrieval is keyword-based (TF-IDF). It misses when a ticket and the docs use different words for the same thing. A small synonym list narrows that gap, and an LLM query-rewrite step would close more of it at the cost of one extra call per ticket.
- **Groq's free tier allows 200,000 tokens per day per model.** A full run of the 29 tickets uses a large share of that, so repeated runs in one day will hit the limit. The agent then stops and tells you, instead of writing wrong output.

## Post-hackathon improvements

| Area | Hackathon version | Now |
|---|---|---|
| Knowledge | ~30 hand-written chunks | all ~770 help-center articles in `data/` |
| Retrieval | TF-IDF, any positive score | stemming, relevance threshold, per-article cap, synonyms |
| Safety rules | substring matching (`"threat"`, `"system prompt"` fired on normal tickets) | whole-word, narrower patterns |
| Weak evidence | LLM could answer from unrelated docs | no relevant docs → escalate |
| LLM output | fragile fence-splitting | tolerant JSON extraction, null-safe |
| API errors | silent escalation | retry with the server's wait time; auth and quota errors stop the run |
| Off-topic / thanks | escalated | short reply |
| Pacing | fixed 5 s sleep per ticket | no fixed sleep; backoff on 429 |
| Logs | program log and transcript mixed in one file | separate files |
| Tests | none | 29 unit tests |

## Hackathon history

The first version had to run on a low-spec laptop. FAISS plus sentence-transformers over ~600 files overheated it, so the retriever was replaced with scikit-learn TF-IDF over a small hand-curated knowledge base. Groq's free-tier limits forced a smaller model and request pacing. That version replied to 27 of 29 tickets (93%), partly by answering tickets it should have escalated, such as identity theft. The current version is deliberately more conservative, so its reply rate is lower.

## Repository layout

```
code/
  main.py              CLI entry point, CSV I/O
  agent.py             pipeline orchestrator
  escalation_rules.py  deterministic safety rules
  classifier.py        LLM triage
  corpus_loader.py     reads and chunks data/*.md, derives product_area
  retriever.py         TF-IDF index and search
  generator.py         grounded answer / off-topic reply
  llm_utils.py         retry, quota and auth policy for Groq calls
  json_utils.py        tolerant JSON extraction
  prompts.py           all prompt text
  config.py            paths, model, thresholds
  logger.py            transcript and program logging
  knowledge_base.py    small fallback knowledge base (used only if data/ is missing)
  tests/               unit tests
data/                  HackerRank, Claude and Visa help-center articles
support_tickets/       input CSVs; output.csv is generated and gitignored
docs/                  original hackathon task description and rubric
```

## License

[MIT](./LICENSE)
