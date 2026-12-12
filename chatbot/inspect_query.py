import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Ensure UTF-8 output on Windows terminals when printing Arabic
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from chatbot_service import (
    SYSTEM_PROMPT,
    decode_model_output,
    postprocess_model_output,
)
from model_adapters import (
    BaseModelAdapter,
    GroqAdapter,
    MockAdapter,
    OllamaAdapter,
    OpenAICompatibleAdapter,
)
from schemas import ShoppingRequest


def get_adapter(spec: str, api_key: str | None = None) -> BaseModelAdapter:
    spec = spec.strip()
    if spec == "mock":
        return MockAdapter()
    elif spec.startswith("ollama:"):
        return OllamaAdapter(model_name=spec.split(":", 1)[1])
    elif spec.startswith("groq:"):
        return GroqAdapter(model_name=spec.split(":", 1)[1], api_key=api_key)
    elif spec.startswith("openai:"):
        model_name = spec.split(":", 1)[1]
        return OpenAICompatibleAdapter(
            name=f"openai/{model_name}",
            model_name=model_name,
            base_url="https://api.openai.com/v1",
            api_key=api_key or os.getenv("OPENAI_API_KEY", ""),
        )
    return OllamaAdapter(model_name=spec)


def print_comparison(
    message: str,
    expected: Dict[str, Any] | None,
    predicted: Dict[str, Any] | None,
    raw_output: str,
    latency: float,
    model_name: str,
):
    print("\n" + "=" * 80)
    print(f"QUERY: \"{message}\"")
    print(f"MODEL: {model_name} (latency: {latency:.2f}s)")
    print("-" * 80)

    if expected:
        print("EXPECTED:")
        print(json.dumps(expected, indent=2, ensure_ascii=False))
        print("-" * 40)

    print("PREDICTED (PARSED & NORMALIZED):")
    if predicted:
        print(json.dumps(predicted, indent=2, ensure_ascii=False))
    else:
        print("FAILED TO PARSE VALID ShoppingRequest")

    if expected and predicted:
        print("-" * 40)
        print("FIELD-BY-FIELD MATCH:")
        exp_cat = str(expected.get("category")).strip().casefold() if expected.get("category") else None
        pred_cat = str(predicted.get("category")).strip().casefold() if predicted.get("category") else None
        cat_status = "MATCH" if exp_cat == pred_cat else f"MISMATCH (Expected: {expected.get('category')}, Got: {predicted.get('category')})"
        print(f"  • Category: {cat_status}")

        exp_filters = expected.get("filters", {})
        pred_filters = predicted.get("filters", {})
        for k in ["color", "brand", "size", "gender", "occasion"]:
            ev = exp_filters.get(k)
            pv = pred_filters.get(k)
            f_status = "MATCH" if (str(ev).casefold() if ev else None) == (str(pv).casefold() if pv else None) else f"MISMATCH (Exp: {ev}, Got: {pv})"
            print(f"  • Filter [{k}]: {f_status}")

        exp_b = expected.get("budget", {})
        pred_b = predicted.get("budget", {})
        b_status = "MATCH" if (exp_b.get("min") == pred_b.get("min") and exp_b.get("max") == pred_b.get("max")) else f"MISMATCH (Exp: {exp_b}, Got: {pred_b})"
        print(f"  • Budget:   {b_status}")
        print(f"  • Language: {'MATCH' if expected.get('language') == predicted.get('language') else 'MISMATCH'}")

    print("-" * 40)
    print("RAW MODEL OUTPUT:")
    print(raw_output)
    print("=" * 80 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Inspect individual model outputs on test dataset queries or custom input")
    parser.add_argument("--id", type=int, default=None, help="Dataset test case ID to inspect (1 to 80)")
    parser.add_argument("--query", type=str, default=None, help="Custom shopping query to test directly")
    parser.add_argument(
        "--models",
        type=str,
        default="ollama:qwen3",
        help="Comma-separated model specs (e.g. 'ollama:qwen3,mock')",
    )
    parser.add_argument("--api-key", type=str, default=None, help="API key for Groq/OpenAI (optional)")
    args = parser.parse_args()

    dataset_path = Path(__file__).resolve().parent / "tests" / "test_dataset.json"
    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    test_case = None
    if args.id is not None:
        matches = [d for d in dataset if d["id"] == args.id]
        if not matches:
            print(f"Error: Test case ID {args.id} not found in dataset (IDs: 1 to {len(dataset)})")
            return
        test_case = matches[0]
        message = test_case["message"]
        expected = test_case["expected"]
    elif args.query:
        message = args.query
        expected = None
    else:
        # Prompt user interactively
        print("\nEnter a test case ID (1-80) or type a shopping query in English or Arabic:")
        user_input = input("> ").strip()
        if user_input.isdigit():
            target_id = int(user_input)
            matches = [d for d in dataset if d["id"] == target_id]
            if matches:
                test_case = matches[0]
                message = test_case["message"]
                expected = test_case["expected"]
            else:
                message = user_input
                expected = None
        else:
            message = user_input
            expected = None

    adapters = [get_adapter(s, api_key=args.api_key) for s in args.models.split(",") if s.strip()]

    for adapter in adapters:
        try:
            raw_output, latency = adapter.run_query(message, SYSTEM_PROMPT)
            parsed_dict = None
            try:
                raw_json = decode_model_output(raw_output)
                processed = postprocess_model_output(message, raw_json)
                if isinstance(processed, dict):
                    req = ShoppingRequest.model_validate(processed)
                    parsed_dict = req.model_dump()
            except Exception as e:
                parsed_dict = None

            print_comparison(message, expected, parsed_dict, raw_output, latency, adapter.name)
        except Exception as exc:
            print(f"\n[ERROR running {adapter.name}]: {exc}\n")


if __name__ == "__main__":
    main()
