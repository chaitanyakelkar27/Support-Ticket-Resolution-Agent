# code/

Source for the Support Ticket Triage Agent. See the [top-level README](../README.md) for what it does, setup, results and known limits.

```bash
python main.py --sample --limit 3          # smoke test
python main.py                             # full run → ../support_tickets/output.csv
python -m unittest discover -s tests -v    # unit tests, no API key needed
```

Pipeline: `escalation_rules` → `classifier` → `retriever` (over `corpus_loader` chunks) → `generator`, orchestrated by `agent.py` and driven by `main.py`.

Configuration lives in `config.py` and in `code/.env` (`GROQ_API_KEY`, `GROQ_MODEL`, optional `PACING_SECONDS`). `code/.env` overrides variables already set in your shell.
