"""LLM Adapter abstraction for InsightEngine agentic workflow.

Provides clean separation between LangGraph agent nodes and generative LLM providers.
Supports:
1. BaseLLMAdapter (abstract interface)
2. GeminiLLMAdapter (production adapter using google-genai)
3. MockLLMAdapter (deterministic, fast, zero-quota adapter for unit/integration tests)
4. get_llm_adapter (factory function)
"""

from __future__ import annotations

import abc
import json
import re
from typing import Any, Dict, Optional, Type

from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import logger


class BaseLLMAdapter(abc.ABC):
    """Abstract LLM adapter interface."""

    @abc.abstractmethod
    def invoke(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> Any:
        """Synchronous execution of an LLM prompt."""
        ...

    @abc.abstractmethod
    async def ainvoke(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> Any:
        """Asynchronous execution of an LLM prompt."""
        ...


class GeminiLLMAdapter(BaseLLMAdapter):
    """Google Gemini LLM adapter using google-genai SDK."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.api_key = api_key or settings.gemini_api_key or settings.llm_api_key
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is not configured. Add it to backend/.env before using live AI agents."
            )
        self.model = model or getattr(settings, "gemini_model", "gemini-2.5-flash")

        from google import genai

        self.client = genai.Client(api_key=self.api_key)

    def _sanitize_error(self, error: Exception) -> str:
        """Sanitize error message to prevent accidental key exposure."""
        msg = str(error)
        if self.api_key:
            msg = msg.replace(self.api_key, "[REDACTED_API_KEY]")
        return msg

    def _build_config(
        self,
        system_prompt: Optional[str] = None,
        response_schema: Optional[Type[BaseModel]] = None,
    ):
        from google.genai import types

        kwargs: Dict[str, Any] = {"temperature": 0.2}
        if system_prompt:
            kwargs["system_instruction"] = system_prompt
        if response_schema is not None:
            kwargs["response_mime_type"] = "application/json"
            kwargs["response_schema"] = response_schema
        return types.GenerateContentConfig(**kwargs)

    def invoke(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> Any:
        try:
            config = self._build_config(system_prompt, response_schema)
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
            text = response.text or ""
            if response_schema is not None:
                return response_schema.model_validate_json(text)
            return text
        except Exception as e:
            sanitized = self._sanitize_error(e)
            logger.error(f"Gemini LLM invocation failed: {sanitized}")
            raise RuntimeError(f"Gemini generation failed: {sanitized}") from None

    async def ainvoke(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> Any:
        try:
            config = self._build_config(system_prompt, response_schema)
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
            text = response.text or ""
            if response_schema is not None:
                return response_schema.model_validate_json(text)
            return text
        except Exception as e:
            sanitized = self._sanitize_error(e)
            logger.error(f"Gemini async LLM invocation failed: {sanitized}")
            raise RuntimeError(f"Gemini generation failed: {sanitized}") from None


class MockLLMAdapter(BaseLLMAdapter):
    """Deterministic Mock LLM adapter for automated tests and offline runs.
    
    Guarantees zero live Gemini API calls, zero quota consumption, and predictable outputs.
    """

    def __init__(self, custom_responses: Optional[Dict[str, Any]] = None):
        self.custom_responses = custom_responses or {}

    def _generate_mock_response(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> Any:
        # Check custom override first
        for pattern, resp in self.custom_responses.items():
            if pattern.lower() in prompt.lower():
                if response_schema and isinstance(resp, dict):
                    return response_schema.model_validate(resp)
                return resp

        # Check response_schema type first if provided
        schema_name = getattr(response_schema, "__name__", "").lower() if response_schema else ""

        prompt_lower = (prompt + " " + (system_prompt or "")).lower()

        if "reconciliation" in schema_name or "reconciliation" in prompt_lower:
            data = {
                "executive_summary": "Reconciliation across available Walmart FY24 Form 10-K evidence reveals strong consolidated performance with clear external evidence gaps.",
                "agreements": [
                    "All available evidence confirms strong everyday-low-price positioning with solid omnichannel growth.",
                    "Operating income growth outpaced net sales growth due to supply chain productivity.",
                ],
                "conflicts": [
                    "Preserving margin floors conflicts with aggressive everyday-low-price matching without volume guarantees."
                ],
                "evidence_gaps": [
                    "No external macroeconomic or census retail market datasets currently loaded in Knowledge Base.",
                    "No verified public customer review dataset currently ingested.",
                    "No independent competitor promotional pricing feeds currently loaded.",
                ],
                "assumptions": [
                    "Walmart continues historical capital allocation toward supply chain automation.",
                    "Macroeconomic consumer spending remains resilient across grocery categories.",
                ],
                "limitations": [
                    "Analysis is strictly bounded by Walmart's FY2024 Form 10-K SEC disclosure.",
                    "External market, customer sentiment, and competitor pricing are unverified due to empty domain tables.",
                ],
                "unresolved_questions": [
                    "How will general merchandise deflation affect second-half gross margin stability?",
                ],
            }
        elif "ceo" in schema_name or "planning" in prompt_lower:
            data = {
                "sub_questions": [
                    "What are Walmart's primary FY24 growth vectors and margin levers?",
                    "How do omnichannel fulfillment investments impact operating expenses?",
                    "What are the strategic risk boundaries in competitive discount retail?",
                ],
                "recommended_specialists": ["market", "customer", "competitor", "finance"],
                "focus_areas": [
                    "SEC 10-K FY2024 revenue & segment operating income",
                    "Target and peer pricing disclosures",
                    "Customer value proposition & price elasticity",
                ],
                "expected_scope": "Evaluation of Walmart FY24 consolidated performance against corporate objectives.",
            }
        elif "financial" in schema_name or "finance" in prompt_lower:
            data = {
                "total_revenue_billion": 648.1,
                "net_sales_billion": 642.6,
                "operating_income_billion": 27.0,
                "gross_profit_rate_pct": 24.4,
                "walmart_us_net_sales_billion": 441.8,
                "walmart_international_net_sales_billion": 114.6,
                "sams_club_net_sales_billion": 86.2,
                "reported_figures": [
                    {
                        "metric": "Total Revenue",
                        "value": 648.1,
                        "unit": "USD Billion",
                        "citation": "[Walmart Annual Report FY2024 (WMT-SEC-10K-FY2024), p. 54 — REAL_PUBLIC_DATA]",
                    },
                    {
                        "metric": "Operating Income",
                        "value": 27.0,
                        "unit": "USD Billion",
                        "citation": "[Walmart Annual Report FY2024 (WMT-SEC-10K-FY2024), p. 54 — REAL_PUBLIC_DATA]",
                    },
                ],
                "findings": [
                    "Walmart generated $648.1B in total revenue in FY2024, representing 6.0% YoY reported growth.",
                    "Operating income increased to $27.0B, reflecting omnichannel scale and supply chain automation efficiency.",
                ],
            }
        else:
            data = {
                "executive_summary": "Deterministic mock analysis completed.",
                "findings": ["Evidence evaluated according to deterministic mock rules."],
                "citations": ["[Walmart Annual Report FY2024 (WMT-SEC-10K-FY2024), p. 12 — REAL_PUBLIC_DATA]"],
                "assumptions": ["Mock assumption for test execution."],
                "limitations": ["Generated in test mode."],
            }

        if response_schema is not None:
            return response_schema.model_validate(data)
        return json.dumps(data)

    def invoke(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> Any:
        return self._generate_mock_response(prompt, system_prompt, response_schema)

    async def ainvoke(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        response_schema: Optional[Type[BaseModel]] = None,
    ) -> Any:
        return self._generate_mock_response(prompt, system_prompt, response_schema)


def get_llm_adapter(provider: Optional[str] = None, allow_mock: bool = False) -> BaseLLMAdapter:
    """Factory creating appropriate LLM adapter based on environment and availability."""
    import sys
    is_testing = "pytest" in sys.modules or settings.app_env.lower() in ("test", "testing")
    if provider == "mock" or (provider is None and (allow_mock or is_testing)):
        return MockLLMAdapter()

    api_key = settings.gemini_api_key or settings.llm_api_key
    if not api_key:
        return MockLLMAdapter()

    return GeminiLLMAdapter(api_key=api_key)
