"""
app.py
------
Simple command-line chat app that uses LLMClient (with built-in
observability) so you can see structured logs being generated in real time.

Run:  python app.py
Exit: type 'exit' or 'quit'
"""

import os
from dotenv import load_dotenv

from logger_config import setup_logging
from llm_client import LLMClient

load_dotenv()  # loads ANTHROPIC_API_KEY from a .env file if present


def main():
    setup_logging()  # writes JSON logs to logs/app.log
    api_key = os.getenv("ANTHROPIC_API_KEY")
    client = LLMClient(api_key=api_key)

    mode = "MOCK MODE (no API key found — safe to test without cost)" if client.mock else "LIVE MODE (calling real Anthropic API)"
    print("=" * 60)
    print("LLM Observability Demo")
    print(mode)
    print("Logs are being written to logs/app.log (JSON) and this console.")
    print("Type 'exit' to quit.")
    print("=" * 60)

    while True:
        prompt = input("\nYou: ").strip()
        if prompt.lower() in ("exit", "quit"):
            print("Goodbye!")
            break
        if not prompt:
            continue

        result = client.chat(prompt)
        print(f"Claude: {result['response']}")
        print(
            f"  [latency={result['latency_ms']}ms | "
            f"tokens_in={result['usage']['input_tokens']} | "
            f"tokens_out={result['usage']['output_tokens']} | "
            f"status={result['status']}]"
        )


if __name__ == "__main__":
    main()
