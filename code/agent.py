"""
agent.py — The central orchestrator.

Chains: Deterministic Safety → LLM Triage → Retrieval → LLM Generation → Output

Design principles:
  1. Safety-first: deterministic rules fire before any LLM call
  2. Fail-safe: any error at any stage defaults to escalation
  3. Separation of concerns: each stage is independently testable
  4. Transparent: every decision is logged with full reasoning
"""
import logging
from typing import Dict, Any, Optional

from groq import Groq

from config import (
    DOMAIN_UNKNOWN, TOP_K_RETRIEVAL, VALID_DOMAINS,
)
from classifier import Classifier, TriageResult
from generator import Generator, GenerationResult
from retriever import CorpusRetriever
from escalation_rules import check_deterministic_escalation
from logger import TranscriptLogger
from prompts import ESCALATION_RESPONSE_TEMPLATE

logger = logging.getLogger(__name__)


class SupportTriageAgent:
    """
    Main agent orchestrator.
    
    Lifecycle:
        agent = SupportTriageAgent()
        agent.initialize()                    # builds the TF-IDF index
        result = agent.process_ticket(...)    # process one ticket
        agent.finalize(total, replied, escalated, errors)  # write summary
    """

    def __init__(self, groq_client: Groq, transcript_logger: TranscriptLogger):
        self.client = groq_client
        self.transcript_logger = transcript_logger
        self.retriever: Optional[CorpusRetriever] = None
        self.classifier = Classifier(groq_client)
        self.generator = Generator(groq_client)

    def initialize(self) -> None:
        """Initialize the retriever and build the in-memory TF-IDF index."""
        logger.info("Initializing Support Triage Agent...")
        self.retriever = CorpusRetriever()
        self.retriever.build_index()
        logger.info("Agent initialized and ready.")

    def process_ticket(
        self,
        row_index: int,
        issue: str,
        subject: str,
        company: str,
    ) -> Dict[str, Any]:
        """
        Process a single support ticket through the full pipeline.
        
        Returns a dict matching the output CSV schema:
          {status, product_area, response, justification, request_type}
        """
        # Sanitize inputs
        issue = str(issue).strip() if issue and str(issue) != "nan" else ""
        subject = str(subject).strip() if subject and str(subject) != "nan" else ""
        company = str(company).strip() if company and str(company) != "nan" else "None"

        logger.info(f"[Ticket #{row_index:04d}] company={company} | subject={subject[:60]}")

        retrieved_chunks = []
        deterministic_hit = None
        triage_result = TriageResult()
        generation_result = GenerationResult()
        llm_calls = 0
        cause = ""   # why the ticket was escalated (empty if replied)

        # ──────────────────────────────────────────────────────────────
        # Stage 1: Deterministic Safety Guardrails
        # ──────────────────────────────────────────────────────────────
        deterministic_hit = check_deterministic_escalation(issue, subject)

        if deterministic_hit:
            logger.info(
                f"[#{row_index:04d}] DETERMINISTIC ESCALATION: {deterministic_hit['matched_pattern']}"
            )
            # No LLM call needed: the rule supplies status, area and reason.
            triage_result = TriageResult(
                domain=company if company in VALID_DOMAINS else DOMAIN_UNKNOWN,
                product_area=deterministic_hit["product_area"],
                request_type=(
                    "invalid"
                    if deterministic_hit["product_area"] == "Security/Invalid"
                    else "product_issue"
                ),
                status="escalated",
                escalation_reason=deterministic_hit["escalation_reason"],
                triage_reasoning=f"Deterministic rule matched: {deterministic_hit['matched_pattern']}",
            )

            generation_result = self.generator.build_escalation_result(
                deterministic_hit["escalation_reason"]
            )
            cause = "safety_rule"

        else:
            # ──────────────────────────────────────────────────────────
            # Stage 2: LLM Triage & Classification
            # ──────────────────────────────────────────────────────────
            triage_result = self.classifier.classify(issue, subject, company)
            llm_calls += 1
            logger.info(
                f"[#{row_index:04d}] Triage → status={triage_result.status} "
                f"domain={triage_result.domain} area={triage_result.product_area} "
                f"type={triage_result.request_type}"
            )

            if triage_result.status == "escalated":
                # ──────────────────────────────────────────────────────
                # Stage 3a: LLM decided to escalate — skip retrieval
                # ──────────────────────────────────────────────────────
                generation_result = self.generator.build_escalation_result(
                    triage_result.escalation_reason or "Escalated by triage agent"
                )
                cause = "api_error" if triage_result.error else "triage"

            elif triage_result.request_type == "invalid":
                # ──────────────────────────────────────────────────────
                # Stage 3c: Pleasantry / off-topic — short reply, no docs
                # ──────────────────────────────────────────────────────
                generation_result = self.generator.generate_invalid_reply(issue)
                llm_calls += 1
                if generation_result.is_insufficient:
                    triage_result.status = "escalated"
                    triage_result.escalation_reason = "Could not generate a reply"
                    cause = "api_error"

            else:
                # ──────────────────────────────────────────────────────
                # Stage 3b: Retrieve relevant documentation
                # ──────────────────────────────────────────────────────
                domain_for_retrieval = (
                    triage_result.domain
                    if triage_result.domain != DOMAIN_UNKNOWN
                    else None
                )
                # Build a rich query from issue + product area for better retrieval
                retrieval_query = f"{subject} {issue}"[:2000]

                retrieved_chunks = self.retriever.retrieve(
                    query=retrieval_query,
                    domain=domain_for_retrieval,
                    top_k=TOP_K_RETRIEVAL,
                )
                context_text = self.retriever.format_context(retrieved_chunks)

                # ──────────────────────────────────────────────────────
                # Stage 4: Grounded RAG Generation
                # ──────────────────────────────────────────────────────
                if retrieved_chunks:
                    generation_result = self.generator.generate(
                        issue=issue,
                        product_area=triage_result.product_area,
                        domain=triage_result.domain,
                        context_chunks_formatted=context_text,
                    )
                    llm_calls += 1
                    # Use the corpus folder of the best match as product_area
                    if not generation_result.is_insufficient:
                        area = retrieved_chunks[0].get("product_area")
                        if area:
                            triage_result.product_area = area
                else:
                    # Nothing relevant retrieved: don't let the LLM guess.
                    generation_result = GenerationResult(
                        response=ESCALATION_RESPONSE_TEMPLATE,
                        justification="No sufficiently relevant documentation retrieved",
                        is_insufficient=True,
                    )
                    cause = "no_docs"

                # If generation couldn't find sufficient context → escalate
                if generation_result.is_insufficient:
                    logger.info(
                        f"[#{row_index:04d}] Insufficient context → upgrading to escalated"
                    )
                    triage_result.status = "escalated"
                    triage_result.escalation_reason = (
                        "Retrieved documentation insufficient to answer safely"
                    )
                    if not cause:
                        cause = "api_error" if generation_result.error else "insufficient_context"

        # ──────────────────────────────────────────────────────────────
        # Stage 5: Assemble final output row
        # ──────────────────────────────────────────────────────────────
        final_status = triage_result.status
        final_response = generation_result.response or ESCALATION_RESPONSE_TEMPLATE
        final_justification = (
            generation_result.justification
            or triage_result.escalation_reason
            or triage_result.triage_reasoning
            or "Processed by triage agent"
        )

        # ──────────────────────────────────────────────────────────────
        # Stage 6: Write to transcript log
        # ──────────────────────────────────────────────────────────────
        self.transcript_logger.log_ticket(
            row_index=row_index,
            issue=issue,
            subject=subject,
            company=company,
            triage_result=triage_result,
            retrieved_chunks=retrieved_chunks,
            generation_result=generation_result,
            final_status=final_status,
            final_response=final_response,
            final_justification=final_justification,
            deterministic_escalation=deterministic_hit,
        )

        return {
            "status": final_status,
            "product_area": triage_result.product_area,
            "response": final_response,
            "justification": final_justification,
            "request_type": triage_result.request_type,
            # Not CSV columns; used by main (pacing) and eval.py (metrics)
            "llm_calls": llm_calls,
            "escalation_cause": cause if final_status == "escalated" else "",
            "retrieved_text": [c["text"] for c in retrieved_chunks],
        }

    def finalize(self, total: int, replied: int, escalated: int, errors: int) -> None:
        """Write session summary to the transcript."""
        self.transcript_logger.log_summary(total, replied, escalated, errors)
