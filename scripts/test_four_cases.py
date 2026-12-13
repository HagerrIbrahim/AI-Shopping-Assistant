"""
Test all 4 non-category / category shopping query cases against Chatbot Service (port 8001).

Usage:
    # Make sure chatbot-service (8001) and retrieval-service (8002) are running,
    # with RETRIEVAL_SERVICE_URL=http://127.0.0.1:8002 in your .env:
    python scripts/test_four_cases.py

    # Or point to a custom URL:
    python scripts/test_four_cases.py --chatbot-url http://127.0.0.1:8001
"""

from __future__ import annotations

import argparse
import sys

import httpx

CASES = [
    (
        "Case 1: Occasion-Based (no explicit category -> inferred bundle)",
        "I'm preparing for a graduation party with budget 3000 EGP",
    ),
    (
        "Case 2: Implicit / Egyptian Slang (كوتشي -> Sports Shoes + Black + budget)",
        "عايز كوتشي أسود أقل من 1500 جنيه",
    ),
    (
        "Case 3: Too Vague / Ambiguous (asks clarifying question, skips retrieval)",
        "can you help me shop?",
    ),
    (
        "Case 4: Open / Brand-Only Query (category=None -> full-catalog semantic + brand/price)",
        "Nike under 2000",
    ),
]


def main() -> None:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Test all 4 Savi chatbot+retrieval cases.")
    parser.add_argument("--chatbot-url", default="http://127.0.0.1:8001")
    args = parser.parse_args()

    base_url = args.chatbot_url.rstrip("/")

    with httpx.Client(timeout=60.0) as client:
        health = client.get(f"{base_url}/health")
        health.raise_for_status()
        print("=== Chatbot Health ===")
        print(health.json())

        for title, message in CASES:
            print(f"\n============================================================")
            print(title)
            print(f"Message: {message}")
            print("============================================================")
            resp = client.post(
                f"{base_url}/api/v1/chat",
                json={"message": message, "session_id": "four-cases-demo"},
            )
            resp.raise_for_status()
            data = resp.json()
            parsed = data["parsed_request"]
            meta = data["meta"]

            print(
                f"Status: {data['status']} | Type: {parsed['request_type']} | "
                f"Category: {parsed['category']} | Retrieval: {meta['retrieval_enabled']} | "
                f"Filter mode: {meta['filter_mode']}"
            )
            print(f"Filters: {parsed['filters']} | Budget: {parsed['budget']}")

            if data["clarifying_question"]:
                print(f"Clarifying Question: {data['clarifying_question']}")

            if data["category_plans"]:
                print(
                    f"Occasion Bundle ({len(data['category_plans'])} categories) | "
                    f"Est. Total: {data['estimated_total']} | Within Budget: {data['within_budget']}"
                )
                for plan in data["category_plans"]:
                    print(f"  - [{plan['category']}] ({plan['filter_mode']}) {plan['reason']}")
                    for p in plan["products"][:2]:
                        print(f"      * [{p['score']:.3f}] {p['title']} | {p['brand']} | {p['price']} {p['currency']}")

            if data["products"]:
                print(f"Retrieved Products ({len(data['products'])}):")
                for rank, p in enumerate(data["products"], start=1):
                    print(f"  {rank}. [{p['score']:.3f}] {p['title']} | subcat={p['subcategory']} | {p['brand']} | {p['price']} {p['currency']}")


if __name__ == "__main__":
    main()
