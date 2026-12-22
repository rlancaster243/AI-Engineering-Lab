"""Adapter wrapping GeminiSearchClient for the research assistant harness."""
from __future__ import annotations

from typing import Any

from gemini_search_client import MODEL, GeminiSearchClient, scrub, scrub_obj


class GeminiWebSearchAdapter:
    """Thin fail-safe adapter exposing a uniform search() interface."""

    name = "gemini_web_search"

    def __init__(self, client: GeminiSearchClient) -> None:
        self.client = client

    def search(self, question_id: str, question_text: str, try_num: int = 1) -> dict[str, Any]:
        try:
            result = self.client.search(question_id, question_text, try_num=try_num)
            if not isinstance(result, dict):
                return self._error_result(question_id, question_text, try_num, "invalid client response")
            return scrub_obj(result)
        except Exception as exc:
            return self._error_result(question_id, question_text, try_num, exc)

    def _error_result(self, question_id: str, question_text: str, try_num: int, exc: Any) -> dict[str, Any]:
        return scrub_obj(
            {
                "id": question_id,
                "question": question_text,
                "try": try_num,
                "adapter": self.name,
                "requested_model": MODEL,
                "response_model": "",
                "ok": False,
                "answer": "",
                "search_queries": [],
                "sources": [],
                "source_titles": [],
                "estimated_usd": 0.0,
                "status": None,
                "ledger_damaged": False,
                "stopped_reason": "adapter_error",
                "error": scrub(exc),
            }
        )
