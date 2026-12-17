"""List loopback models and optionally verify a synthetic completion."""

import argparse
import time

from fedrag import endpoint


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--chat", action="store_true")
    args = parser.parse_args()
    try:
        with endpoint.client() as api:
            ids = endpoint.models_available(api)
            print("Available model IDs", ids)
            model = endpoint.model_id()
            if not model or model not in ids:
                raise ValueError("Set LM_STUDIO_MODEL to an exact listed model ID.")
            if args.chat:
                start = time.monotonic()
                result = endpoint.request(
                    api,
                    "POST",
                    "chat/completions",
                    json={
                        "model": model,
                        "temperature": 0,
                        "max_tokens": 48,
                        "messages": [
                            {"role": "system", "content": "/no_think"},
                            {
                                "role": "user",
                                "content": "Respond with exactly: FEDRAG_LM_OK",
                            },
                        ],
                    },
                )
                choice = result["choices"][0]
                if choice.get("finish_reason") != "stop":
                    raise ValueError("Unexpected finish reason for synthetic completion.")
                answer = choice["message"]["content"].strip()
                if result["model"] != model or answer != "FEDRAG_LM_OK":
                    raise ValueError("Unexpected model or completion content.")
                print(
                    f"{model} returned FEDRAG_LM_OK in {time.monotonic() - start:.2f}s"
                )
    except (RuntimeError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
