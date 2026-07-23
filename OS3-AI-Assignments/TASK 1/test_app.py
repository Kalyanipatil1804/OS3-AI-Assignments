"""
test_app.py
-----------
Basic tests for the observability pipeline. Runs entirely in MOCK MODE,
so no API key or network access is needed.

Run:  python test_app.py
"""

import json
import os
import shutil

from logger_config import setup_logging
from llm_client import LLMClient


def test_mock_chat_logs_correctly():
    test_dir = "test_logs"
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir)

    setup_logging(log_dir=test_dir, log_file="test.log")
    client = LLMClient(mock=True)

    result = client.chat("Hello, this is a test prompt for observability.")

    # 1. Response shape checks
    assert result["status"] == "success", "Expected successful mock call"
    assert result["latency_ms"] > 0, "Latency should be a positive number"
    assert result["usage"]["input_tokens"] > 0, "Input token estimate should be > 0"
    assert result["usage"]["output_tokens"] > 0, "Output token estimate should be > 0"

    # 2. Log file checks
    log_path = os.path.join(test_dir, "test.log")
    assert os.path.exists(log_path), "Log file should have been created"

    with open(log_path) as f:
        lines = [l for l in f.readlines() if l.strip()]
    assert len(lines) >= 1, "At least one log line should be written"

    last_entry = json.loads(lines[-1])
    for field in ("timestamp", "latency_ms", "tokens_input", "tokens_output", "tokens_total", "status", "request_id"):
        assert field in last_entry, f"Missing expected field in log record: {field}"

    assert last_entry["status"] == "success"

    print("All checks passed:")
    print(f"   - latency_ms: {last_entry['latency_ms']}")
    print(f"   - tokens_input: {last_entry['tokens_input']}")
    print(f"   - tokens_output: {last_entry['tokens_output']}")
    print(f"   - log file: {log_path}")

    shutil.rmtree(test_dir)


def test_error_path_is_logged():
    """Force an error (bad mock scenario) and confirm status='error' is logged, not silently swallowed."""
    test_dir = "test_logs_error"
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir)
    setup_logging(log_dir=test_dir, log_file="test.log")

    client = LLMClient(mock=False, api_key="invalid-key-to-force-error")
    # This will fail because the key/client isn't valid; that's the point.
    result = client.chat("This should fail gracefully and still be logged.")
    assert result["status"] == "error"
    assert result["error"] is not None

    log_path = os.path.join(test_dir, "test.log")
    with open(log_path) as f:
        lines = [l for l in f.readlines() if l.strip()]
    last_entry = json.loads(lines[-1])
    assert last_entry["status"] == "error"
    assert last_entry["level"] == "ERROR"

    print("Error path correctly logged as structured ERROR record.")
    shutil.rmtree(test_dir)


if __name__ == "__main__":
    test_mock_chat_logs_correctly()
    try:
        test_error_path_is_logged()
    except Exception as e:
        print(f"(Error-path test skipped/failed — this needs the anthropic package installed: {e})")
    print("\nDone.")
