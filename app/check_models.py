"""Check which Gemini models your API key can call, and which return an answer.

Run from the project root after putting GEMINI_API_KEY in .env:
    .venv\\Scripts\\python.exe -m app.check_models

It lists the text models your key can see, sends each one a one-word test
prompt, and prints the result. A "quota" error usually means the model has no
free-tier allowance for your key. Each test costs a little quota, so keep the
--limit small.
"""

import argparse
import os

import httpx
from dotenv import load_dotenv

BASE = "https://generativelanguage.googleapis.com/v1beta"


def list_text_models(client: httpx.Client, key: str) -> list[str]:
    """Return names like 'gemini-2.5-flash' that support generateContent."""
    resp = client.get(f"{BASE}/models", headers={"x-goog-api-key": key})
    resp.raise_for_status()
    names = []
    for m in resp.json().get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            names.append(m["name"].removeprefix("models/"))
    return sorted(names)


def try_model(client: httpx.Client, key: str, model: str) -> str:
    """Send a one-word prompt. Return a short status line."""
    body = {
        "contents": [{"parts": [{"text": "Reply with the word OK."}]}],
        "generationConfig": {"maxOutputTokens": 5},
    }
    resp = client.post(
        f"{BASE}/models/{model}:generateContent",
        headers={"x-goog-api-key": key},
        json=body,
    )
    if resp.status_code == 200:
        return "OK"
    # Keep only the provider's error message so the output stays readable.
    try:
        message = resp.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = resp.text
    message = " ".join(message.split())[:110]
    return f"HTTP {resp.status_code}: {message}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=10,
                        help="maximum number of models to test (default 10)")
    parser.add_argument("--filter", default="gemini",
                        help="only test model names containing this text (default: gemini)")
    args = parser.parse_args()

    load_dotenv()
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key or key == "your-key-here":
        raise SystemExit("GEMINI_API_KEY is missing or still the placeholder. Put your key in .env first.")

    with httpx.Client(timeout=30) as client:
        try:
            models = list_text_models(client, key)
        except httpx.HTTPStatusError as exc:
            raise SystemExit(f"Could not list models: HTTP {exc.response.status_code}. Check the key.")

        chosen = [m for m in models if args.filter in m][: args.limit]
        print(f"Your key can see {len(models)} text models. Testing {len(chosen)}:\n")
        for model in chosen:
            print(f"{model:40} {try_model(client, key, model)}")


if __name__ == "__main__":
    main()
