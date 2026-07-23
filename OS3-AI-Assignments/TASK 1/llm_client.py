"""
llm_client.py
-------------
A thin wrapper around the Anthropic API that adds observability:
  - Latency measurement (wall-clock time per call)
  - Token usage tracking (real usage from the API when available,
    approximate heuristic fallback otherwise)
  - Structured logging of every request/response via logger_config.py

Runs in MOCK MODE automatically if no API key is found, so you can
test the whole logging pipeline without needing an API key or network.
"""

import time
import uuid
import os
import logging

logger = logging.getLogger("llm_observability")

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None  # allows mock mode to work even if package isn't installed yet


def approx_tokens(text: str) -> int:
    """
    Rough token estimate when the API doesn't give us exact usage.
    Heuristic: ~4 characters per token (a common rule of thumb for English text).
    """
    return max(1, round(len(text) / 4))


class LLMClient:
    def __init__(self, api_key: str = None, model: str = "claude-sonnet-4-5-20250929", mock: bool = False):
        self.model = model
        self.mock = mock or not (api_key and Anthropic is not None)
        if not self.mock:
            self.client = Anthropic(api_key=api_key)

    def chat(self, prompt: str, max_tokens: int = 500) -> dict:
        request_id = str(uuid.uuid4())[:8]
        start = time.perf_counter()
        status = "success"
        error_msg = None
        response_text = ""
        input_tokens = None
        output_tokens = None

        try:
            if self.mock:
                time.sleep(0.25)  # simulate network latency
                response_text = f"[MOCK RESPONSE] You said: {prompt[:60]}"
                input_tokens = approx_tokens(prompt)
                output_tokens = approx_tokens(response_text)
            else:
                resp = self.client.messages.create(
                    model=self.model,
                    max_tokens=max_tokens,
                    messages=[{"role": "user", "content": prompt}],
                )
                response_text = "".join(
                    block.text for block in resp.content if hasattr(block, "text")
                )
                # Real, exact usage numbers reported by the API
                input_tokens = resp.usage.input_tokens
                output_tokens = resp.usage.output_tokens
        except Exception as e:
            status = "error"
            error_msg = str(e)

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        total_tokens = (input_tokens or 0) + (output_tokens or 0)

        log_record = {
            "request_id": request_id,
            "model": self.model,
            "mode": "mock" if self.mock else "live",
            "prompt_preview": prompt[:120],
            "prompt_length_chars": len(prompt),
            "response_preview": response_text[:120],
            "response_length_chars": len(response_text),
            "latency_ms": latency_ms,
            "tokens_input": input_tokens,
            "tokens_output": output_tokens,
            "tokens_total": total_tokens,
            "status": status,
            "error": error_msg,
        }

        if status == "success":
            logger.info("llm_call", extra={"data": log_record})
        else:
            logger.error("llm_call_failed", extra={"data": log_record})

        return {
            "request_id": request_id,
            "response": response_text,
            "latency_ms": latency_ms,
            "usage": {"input_tokens": input_tokens, "output_tokens": output_tokens, "total_tokens": total_tokens},
            "status": status,
            "error": error_msg,
        }
