"""
generator.py — LLM Call #2: Grounded RAG Response Generation.

Takes a triage result + retrieved context chunks and generates:
  - A customer-facing response grounded strictly in the corpus
  - A justification tracing the answer back to the source

If the context is insufficient, returns "insufficient_context" 
which triggers automatic escalation in the agent.
"""
import json
import logging
from dataclasses import dataclass
from typing import Dict, Any, List, Optional

from groq import Groq

from config import GROQ_MODEL, MAX_TOKENS_GENERATION, LLM_TEMPERATURE
from json_utils import parse_json_object
from llm_utils import call_with_retry, FatalLLMError
from prompts import INVALID_REPLY_SYSTEM_PROMPT, GENERATION_SYSTEM_PROMPT, GENERATION_USER_PROMPT, ESCALATION_RESPONSE_TEMPLATE

logger = logging.getLogger(__name__)

INSUFFICIENT_CONTEXT_SIGNAL = "insufficient_context"


@dataclass
class GenerationResult:
    """Structured output from the RAG generation stage."""
    response: str = ""
    justification: str = ""
    is_insufficient: bool = False
    raw_response: str = ""
    error: Optional[str] = None


class Generator:
    """
    Wraps the Groq API for grounded RAG generation calls.
    Stateless — one instance, many .generate() calls.
    """

    def __init__(self, client: Groq):
        self.client = client

    def generate(
        self,
        issue: str,
        product_area: str,
        domain: str,
        context_chunks_formatted: str,
    ) -> GenerationResult:
        """
        Generate a grounded response from the retrieved context.
        
        Args:
            issue:                    Original support ticket text.
            product_area:             Classified product area from triage.
            domain:                   Classified domain from triage.
            context_chunks_formatted: Pre-formatted retrieved context string.
        
        Returns:
            GenerationResult with response and justification.
        """
        user_message = GENERATION_USER_PROMPT.format(
            issue=issue or "(no issue text)",
            product_area=product_area,
            domain=domain,
            context_chunks=context_chunks_formatted,
        )

        try:
            response = call_with_retry(
                lambda: self.client.chat.completions.create(
                    model=GROQ_MODEL,
                    messages=[
                        {"role": "system", "content": GENERATION_SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                    ],
                    temperature=LLM_TEMPERATURE,
                    max_tokens=MAX_TOKENS_GENERATION,
                ),
                what="Generation call",
            )
            raw_text = response.choices[0].message.content.strip()
            logger.debug(f"Generation raw response: {raw_text[:300]}")

            return self._parse_response(raw_text)

        except FatalLLMError:
            raise
        except Exception as e:
            logger.error(f"Groq API error in generator: {e}")
            return GenerationResult(
                response=ESCALATION_RESPONSE_TEMPLATE,
                justification="API error during generation — response defaulted to escalation message",
                is_insufficient=True,
                error=str(e),
            )

    def generate_invalid_reply(self, issue: str) -> GenerationResult:
        """Short reply for pleasantries / off-topic messages (no retrieval)."""
        try:
            response = call_with_retry(
                lambda: self.client.chat.completions.create(
                    model=GROQ_MODEL,
                    messages=[
                        {"role": "system", "content": INVALID_REPLY_SYSTEM_PROMPT},
                        {"role": "user", "content": issue or "(empty message)"},
                    ],
                    temperature=LLM_TEMPERATURE,
                    max_tokens=MAX_TOKENS_GENERATION,
                ),
                what="Invalid-reply call",
            )
            return self._parse_response(response.choices[0].message.content.strip())
        except FatalLLMError:
            raise
        except Exception as e:
            logger.error(f"Groq API error in invalid-reply: {e}")
            return GenerationResult(
                response=ESCALATION_RESPONSE_TEMPLATE,
                justification="API error while replying to non-support message",
                is_insufficient=True,
                error=str(e),
            )

    def _parse_response(self, raw_text: str) -> GenerationResult:
        """Parse JSON response from the generation LLM."""
        try:
            data = parse_json_object(raw_text)
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Generation JSON parse failed: {e}")
            # Treat parse failure as insufficient context
            return GenerationResult(
                response=ESCALATION_RESPONSE_TEMPLATE,
                justification="Response parsing failed — escalating as a precaution",
                is_insufficient=True,
                raw_response=raw_text,
                error=str(e),
            )

        response_text = str(data.get("response") or "")
        justification = str(data.get("justification") or "")
        is_insufficient = (
            response_text.strip().lower() == INSUFFICIENT_CONTEXT_SIGNAL
            or not response_text.strip()
        )

        return GenerationResult(
            response=response_text if not is_insufficient else ESCALATION_RESPONSE_TEMPLATE,
            justification=justification,
            is_insufficient=is_insufficient,
            raw_response=raw_text,
        )

    def build_escalation_result(self, reason: str) -> GenerationResult:
        """Create a standard escalation response without an LLM call."""
        return GenerationResult(
            response=ESCALATION_RESPONSE_TEMPLATE,
            justification=reason,
            is_insufficient=False,  # intentional escalation, not a failure
        )
