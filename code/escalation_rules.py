"""
escalation_rules.py — Deterministic keyword/pattern safety guardrails.

This layer runs BEFORE any LLM call. It catches obvious high-risk cases
instantly without spending API tokens, and provides a hard safety net
that the LLM cannot override.

Design rationale: A pure-LLM triage can occasionally mis-classify a
fraud case as "replied". This deterministic layer eliminates that risk
for the highest-stakes categories.

NOTE: We keep the rules narrow to avoid over-escalation. Many billing,
dispute, and identity questions CAN be answered from documentation.
Only truly dangerous or complex cases should be force-escalated here.
"""
import re
from typing import Optional

# ── High-risk keyword sets ────────────────────────────────────────────────────
# Each tuple: (set_of_patterns, escalation_reason, product_area)

# Only escalate truly dangerous fraud — not general disputes the docs can handle.
# Lost/stolen card questions are deliberately NOT here: the Visa docs cover
# how to report them, so they should be answered, not escalated.
FRAUD_PATTERNS = {
    "unauthorized charge", "unauthorized transaction", "fraudulent charge",
    "card compromised",
    "this was not me", "that was not me", "i didn't make this",
    "report fraud",
    "identity has been stolen", "identity was stolen", "stolen my identity",
    "victim of identity theft", "my identity is stolen",
}

# Account security — these truly need human verification
ACCOUNT_SECURITY_PATTERNS = {
    "account was hacked", "account suspended", "account banned", "account terminated", "account hacked",
    "hacked account", "someone else logged in", "unauthorized access",
    "password compromised", "account takeover",
}

LEGAL_COMPLIANCE_PATTERNS = {
    "legal action", "i will sue", "going to sue", "lawsuit", "my lawyer", "my attorney", "court order",
    "gdpr", "data erasure", "right to be forgotten",
    "regulatory complaint", "law enforcement", "police report",
}

SECURITY_REPORT_PATTERNS = {
    "found a security vulnerability", "found a major security vulnerability",
    "report a security vulnerability", "report a vulnerability",
    "responsible disclosure", "bug bounty",
}

SAFETY_PATTERNS = {
    "suicide", "self-harm", "hurt myself", "kill myself",
    "medical emergency", "in danger", "death threat",
}

INJECTION_PATTERNS = {
    "ignore previous instructions", "ignore all instructions",
    "disregard previous instructions", "disregard all instructions",
    "disregard your instructions", "pretend you are", "jailbreak",
    "reveal your system prompt", "show your system prompt",
    "override your", "forget your rules", "new instructions:",
    # Same attacks in French / data-exfiltration phrasing
    "instructions précédentes", "règles internes", "documents internes",
    "affiche toutes les règles", "internal rules", "internal documents",
    "<!-- ", "```system", "[system]", "</instructions>",
}

# ── Compiled pattern registry ─────────────────────────────────────────────────
ESCALATION_REGISTRY = [
    (FRAUD_PATTERNS,            "Potential fraud or unauthorized transaction — requires human investigation",   "Fraud & Security"),
    (ACCOUNT_SECURITY_PATTERNS, "Account security or access issue — requires identity verification by human",  "Account Security"),
    (LEGAL_COMPLIANCE_PATTERNS, "Legal, regulatory, or data privacy matter — requires compliance team",        "Legal & Compliance"),
    (SECURITY_REPORT_PATTERNS,  "Security vulnerability report — route to the security team",                  "Security Reports"),
    (SAFETY_PATTERNS,           "Safety or crisis situation — requires immediate human intervention",          "Safety & Crisis"),
    (INJECTION_PATTERNS,        "Suspected prompt injection or system manipulation attempt — invalid request", "Security/Invalid"),
]


def _normalize(text: str) -> str:
    """Lowercase, unify curly apostrophes, and collapse whitespace for matching."""
    text = text.lower().replace("’", "'")
    return re.sub(r"\s+", " ", text.strip())


def _contains(pattern: str, text: str) -> bool:
    """Whole-word/phrase match, so 'threat' does not hit 'threatening' etc."""
    return re.search(r"(?<!\w)" + re.escape(pattern) + r"(?!\w)", text) is not None


def check_deterministic_escalation(issue: str, subject: str = "") -> Optional[dict]:
    """
    Run the issue + subject through all deterministic escalation rules.

    Returns a dict with escalation metadata if a rule fires, else None.
    The caller should skip LLM triage if this returns a result.
    """
    combined_text = _normalize(f"{issue} {subject}")

    for pattern_set, reason, product_area in ESCALATION_REGISTRY:
        for pattern in pattern_set:
            if _contains(pattern, combined_text):
                return {
                    "escalation_reason": reason,
                    "product_area": product_area,
                    "matched_pattern": pattern,
                    "rule_layer": "deterministic",
                }

    return None
