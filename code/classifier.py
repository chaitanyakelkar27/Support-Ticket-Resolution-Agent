"""
classifier.py — LLM Call #1: Triage & Classification.

Takes raw ticket fields, runs the triage prompt, and returns a
structured TriageResult dataclass. Falls back gracefully on parse errors.
"""
import json
import logging
from dataclasses import dataclass, field
from typing import Optional

from groq import Groq

from config import (
    GROQ_MODEL, MAX_TOKENS_TRIAGE, LLM_TEMPERATURE,
    VALID_DOMAINS, VALID_STATUS, VALID_REQUEST_TYPES,
    DOMAIN_UNKNOWN,
)
from json_utils import parse_json_object
from llm_utils import call_with_retry, FatalLLMError
from prompts import TRIAGE_SYSTEM_PROMPT, TRIAGE_USER_PROMPT

logger = logging.getLogger(__name__)


@dataclass
class TriageResult:
    """Structured output from the triage/classification stage."""
    domain: str = DOMAIN_UNKNOWN
    product_area: str = "General Support"
    request_type: str = "product_issue"
    status: str = "escalated"          # default safe: escalate if uncertain
    escalation_reason: str = ""
    triage_reasoning: str = ""
    raw_response: str = ""
    error: Optional[str] = None

    def is_valid(self) -> bool:
        return (
            self.status in VALID_STATUS
            and self.request_type in VALID_REQUEST_TYPES
        )


class Classifier:
    """
    Wraps the Groq API for triage/classification calls.
    
    The classifier is intentionally stateless — create one instance
    and call .classify() for each ticket row.
    """

    def __init__(self, client: Groq):
        self.client = client

    def classify(
        self,
        issue: str,
        subject: str = "",
        company: str = "None",
    ) -> TriageResult:
        """
        Run the triage prompt and return a TriageResult.
        
        Args:
            issue:   Main ticket body.
            subject: Subject line (may be blank or noisy).
            company: Declared company from CSV ('HackerRank', 'Claude', 'Visa', 'None').
        
        Returns:
            TriageResult with all fields populated.
        """
        user_message = TRIAGE_USER_PROMPT.format(
            issue=issue or "(no issue text provided)",
            subject=subject or "(no subject)",
            company=company or "None",
        )

        try:
            response = call_with_retry(
                lambda: self.client.chat.completions.create(
                    model=GROQ_MODEL,
                    messages=[
                        {"role": "system", "content": TRIAGE_SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                    ],
                    temperature=LLM_TEMPERATURE,
                    max_tokens=MAX_TOKENS_TRIAGE,
                ),
                what="Triage call",
            )
            raw_text = response.choices[0].message.content.strip()
            logger.debug(f"Triage raw response: {raw_text[:300]}")

            return self._parse_response(raw_text)

        except FatalLLMError:
            raise
        except Exception as e:
            logger.error(f"Groq API error in classifier: {e}")
            return TriageResult(
                status="escalated",
                escalation_reason="API error during triage — defaulting to escalation",
                error=str(e),
            )

    def _parse_response(self, raw_text: str) -> TriageResult:
        """
        Parse the LLM's JSON response into a TriageResult.
        Handles common JSON formatting issues (markdown fences, etc.).
        """
        try:
            data = parse_json_object(raw_text)
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"JSON parse failed: {e}. Raw: {raw_text[:200]}")
            return TriageResult(
                status="escalated",
                escalation_reason="Could not parse triage response — defaulting to escalation",
                raw_response=raw_text,
                error=f"{type(e).__name__}: {e}",
            )

        # Validate and coerce enum fields
        status = data.get("status", "escalated")
        if status not in VALID_STATUS:
            logger.warning(f"Invalid status '{status}', defaulting to 'escalated'")
            status = "escalated"

        request_type = data.get("request_type", "product_issue")
        if request_type not in VALID_REQUEST_TYPES:
            request_type = "product_issue"

        domain = data.get("domain", DOMAIN_UNKNOWN)
        if domain not in VALID_DOMAINS:
            domain = DOMAIN_UNKNOWN

        return TriageResult(
            domain=domain,
            product_area=str(data.get("product_area") or "General Support"),
            request_type=request_type,
            status=status,
            escalation_reason=str(data.get("escalation_reason") or ""),
            triage_reasoning=str(data.get("triage_reasoning") or ""),
            raw_response=raw_text,
        )
