import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add parent dir to sys.path so chatbot imports work
sys.path.insert(0, str(Path(__file__).resolve().parent))

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from chatbot_service import (
    ALLOWED_CATEGORIES,
    ALLOWED_COLORS,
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


@dataclass
class TestCaseResult:
    test_id: int
    message: str
    language: str
    is_vague: bool
    latency: float
    raw_output: str
    parsed_output: Optional[Dict[str, Any]]
    schema_valid: bool
    error: Optional[str]
    category_match: bool
    filter_precision: float
    filter_recall: float
    filter_f1: float
    budget_match: bool
    language_match: bool


@dataclass
class ModelMetrics:
    model_name: str
    total_queries: int = 0
    schema_valid_count: int = 0
    category_match_count: int = 0
    vague_match_count: int = 0
    vague_total_count: int = 0
    specific_match_count: int = 0
    specific_total_count: int = 0
    budget_match_count: int = 0
    language_match_count: int = 0
    arabic_match_count: int = 0
    arabic_total_count: int = 0
    english_match_count: int = 0
    english_total_count: int = 0
    mixed_match_count: int = 0
    mixed_total_count: int = 0
    total_filter_precision: float = 0.0
    total_filter_recall: float = 0.0
    total_filter_f1: float = 0.0
    total_latency: float = 0.0
    results: List[TestCaseResult] = field(default_factory=list)

    @property
    def schema_validity_rate(self) -> float:
        return (self.schema_valid_count / self.total_queries * 100) if self.total_queries else 0.0

    @property
    def category_accuracy(self) -> float:
        return (self.category_match_count / self.total_queries * 100) if self.total_queries else 0.0

    @property
    def vague_accuracy(self) -> float:
        return (self.vague_match_count / self.vague_total_count * 100) if self.vague_total_count else 0.0

    @property
    def specific_accuracy(self) -> float:
        return (self.specific_match_count / self.specific_total_count * 100) if self.specific_total_count else 0.0

    @property
    def avg_filter_f1(self) -> float:
        return (self.total_filter_f1 / self.total_queries * 100) if self.total_queries else 0.0

    @property
    def avg_filter_precision(self) -> float:
        return (self.total_filter_precision / self.total_queries * 100) if self.total_queries else 0.0

    @property
    def avg_filter_recall(self) -> float:
        return (self.total_filter_recall / self.total_queries * 100) if self.total_queries else 0.0

    @property
    def budget_accuracy(self) -> float:
        return (self.budget_match_count / self.total_queries * 100) if self.total_queries else 0.0

    @property
    def language_accuracy(self) -> float:
        return (self.language_match_count / self.total_queries * 100) if self.total_queries else 0.0

    @property
    def arabic_accuracy(self) -> float:
        return (self.arabic_match_count / self.arabic_total_count * 100) if self.arabic_total_count else 0.0

    @property
    def english_accuracy(self) -> float:
        return (self.english_match_count / self.english_total_count * 100) if self.english_total_count else 0.0

    @property
    def avg_latency(self) -> float:
        return (self.total_latency / self.total_queries) if self.total_queries else 0.0

    @property
    def composite_score(self) -> float:
        # Weighted overall performance:
        # 20% Schema Validity + 25% Category Acc + 25% Filters F1 + 15% Budget Acc + 15% Language Acc
        return (
            0.20 * self.schema_validity_rate
            + 0.25 * self.category_accuracy
            + 0.25 * self.avg_filter_f1
            + 0.15 * self.budget_accuracy
            + 0.15 * self.language_accuracy
        )


def _normalize_str(val: Optional[str]) -> Optional[str]:
    if val is None:
        return None
    return " ".join(str(val).strip().casefold().split())


def evaluate_filter_match(predicted: Dict[str, Any], expected: Dict[str, Any]) -> tuple[float, float, float]:
    """Calculate Precision, Recall, and F1 across the 5 core filters."""
    filter_keys = ["color", "brand", "size", "gender", "occasion"]
    
    tp = 0
    fp = 0
    fn = 0

    for k in filter_keys:
        exp_val = _normalize_str(expected.get(k))
        pred_val = _normalize_str(predicted.get(k))

        if exp_val is not None:
            if pred_val == exp_val:
                tp += 1
            else:
                fn += 1
                if pred_val is not None:
                    fp += 1
        elif pred_val is not None:
            fp += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if fn == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

    return precision, recall, f1


def evaluate_budget_match(pred_budget: Dict[str, Any], exp_budget: Dict[str, Any]) -> bool:
    def _match_num(a, b):
        if a is None and b is None:
            return True
        if a is None or b is None:
            return False
        try:
            return abs(float(a) - float(b)) < 0.01
        except (ValueError, TypeError):
            return False

    min_match = _match_num(pred_budget.get("min"), exp_budget.get("min"))
    max_match = _match_num(pred_budget.get("max"), exp_budget.get("max"))
    curr_match = _normalize_str(pred_budget.get("currency")) == _normalize_str(exp_budget.get("currency", "EGP"))
    return min_match and max_match and curr_match


def evaluate_model_on_dataset(
    adapter: BaseModelAdapter,
    dataset: List[Dict[str, Any]],
    verbose: bool = False,
) -> ModelMetrics:
    metrics = ModelMetrics(model_name=adapter.name)

    print(f"\nEvaluating model: {adapter.name} on {len(dataset)} test cases...")

    for i, item in enumerate(dataset):
        test_id = item["id"]
        message = item["message"]
        expected = item["expected"]
        exp_lang = expected.get("language", "en")
        is_vague = expected.get("category") is None

        metrics.total_queries += 1
        if is_vague:
            metrics.vague_total_count += 1
        else:
            metrics.specific_total_count += 1

        if exp_lang == "ar":
            metrics.arabic_total_count += 1
        elif exp_lang == "en":
            metrics.english_total_count += 1
        else:
            metrics.mixed_total_count += 1

        try:
            raw_output, latency = adapter.run_query(message, SYSTEM_PROMPT)
            metrics.total_latency += latency
        except Exception as exc:
            if verbose:
                print(f"[{test_id}] Query error: {exc}")
            metrics.results.append(
                TestCaseResult(
                    test_id=test_id,
                    message=message,
                    language=exp_lang,
                    is_vague=is_vague,
                    latency=0.0,
                    raw_output="",
                    parsed_output=None,
                    schema_valid=False,
                    error=str(exc),
                    category_match=False,
                    filter_precision=0.0,
                    filter_recall=0.0,
                    filter_f1=0.0,
                    budget_match=False,
                    language_match=False,
                )
            )
            continue

        # Parse & postprocess
        parsed_dict = None
        schema_valid = False
        error_msg = None

        try:
            raw_json = decode_model_output(raw_output)
            processed = postprocess_model_output(message, raw_json)
            if isinstance(processed, dict):
                req = ShoppingRequest.model_validate(processed)
                parsed_dict = req.model_dump()
                schema_valid = True
                metrics.schema_valid_count += 1
        except Exception as exc:
            error_msg = str(exc)

        # Accuracy checks
        cat_match = False
        budget_match = False
        lang_match = False
        prec, rec, f1 = 0.0, 0.0, 0.0

        if parsed_dict:
            pred_cat = _normalize_str(parsed_dict.get("category"))
            exp_cat = _normalize_str(expected.get("category"))
            cat_match = (pred_cat == exp_cat)
            if cat_match:
                metrics.category_match_count += 1
                if is_vague:
                    metrics.vague_match_count += 1
                else:
                    metrics.specific_match_count += 1

            # Filters evaluation
            pred_filters = parsed_dict.get("filters", {})
            exp_filters = expected.get("filters", {})
            prec, rec, f1 = evaluate_filter_match(pred_filters, exp_filters)
            metrics.total_filter_precision += prec
            metrics.total_filter_recall += rec
            metrics.total_filter_f1 += f1

            # Budget evaluation
            pred_budget = parsed_dict.get("budget", {})
            exp_budget = expected.get("budget", {})
            budget_match = evaluate_budget_match(pred_budget, exp_budget)
            if budget_match:
                metrics.budget_match_count += 1

            # Language evaluation
            pred_lang = parsed_dict.get("language")
            lang_match = (pred_lang == exp_lang)
            if lang_match:
                metrics.language_match_count += 1
                if exp_lang == "ar":
                    metrics.arabic_match_count += 1
                elif exp_lang == "en":
                    metrics.english_match_count += 1
                else:
                    metrics.mixed_match_count += 1

        metrics.results.append(
            TestCaseResult(
                test_id=test_id,
                message=message,
                language=exp_lang,
                is_vague=is_vague,
                latency=latency,
                raw_output=raw_output,
                parsed_output=parsed_dict,
                schema_valid=schema_valid,
                error=error_msg,
                category_match=cat_match,
                filter_precision=prec,
                filter_recall=rec,
                filter_f1=f1,
                budget_match=budget_match,
                language_match=lang_match,
            )
        )

        status_char = "." if schema_valid and cat_match and budget_match else "x"
        sys.stdout.write(status_char)
        sys.stdout.flush()

    sys.stdout.write("\n")
    return metrics


def format_markdown_report(metrics_list: List[ModelMetrics]) -> str:
    md = "# AI Shopping Assistant - Model Benchmark Report\n\n"
    md += f"*Generated on: {time.strftime('%Y-%m-%d %H:%M:%S')}*\n\n"

    # Summary Leaderboard
    md += "## Leaderboard & Comparison\n\n"
    md += "| Model | Overall Score | Schema Valid | Category Acc | Vague Acc | Filters F1 | Budget Acc | Arabic Acc | English Acc | Latency |\n"
    md += "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n"

    # Sort models by composite score descending
    sorted_metrics = sorted(metrics_list, key=lambda m: m.composite_score, reverse=True)

    for m in sorted_metrics:
        md += (
            f"| **{m.model_name}** | **{m.composite_score:.1f}%** | "
            f"{m.schema_validity_rate:.1f}% | {m.category_accuracy:.1f}% | "
            f"{m.vague_accuracy:.1f}% | {m.avg_filter_f1:.1f}% | "
            f"{m.budget_accuracy:.1f}% | {m.arabic_accuracy:.1f}% | "
            f"{m.english_accuracy:.1f}% | {m.avg_latency:.2f}s |\n"
        )

    md += "\n> **Scoring Weights:** Overall Score = 20% Schema Validity + 25% Category Accuracy + 25% Filters F1 + 15% Budget Accuracy + 15% Language Accuracy.\n\n"

    # Detailed per-model breakdown
    for m in sorted_metrics:
        md += f"## Model Details: `{m.model_name}`\n\n"
        md += f"- **Total Samples Evaluated:** {m.total_queries}\n"
        md += f"- **Schema Validity:** {m.schema_valid_count}/{m.total_queries} ({m.schema_validity_rate:.1f}%)\n"
        md += f"- **Category Accuracy:** {m.category_match_count}/{m.total_queries} ({m.category_accuracy:.1f}%)\n"
        md += f"  - Vague Queries Accuracy: {m.vague_match_count}/{m.vague_total_count} ({m.vague_accuracy:.1f}%)\n"
        md += f"  - Specific Queries Accuracy: {m.specific_match_count}/{m.specific_total_count} ({m.specific_accuracy:.1f}%)\n"
        md += f"- **Filters Performance:** Precision={m.avg_filter_precision:.1f}%, Recall={m.avg_filter_recall:.1f}%, F1={m.avg_filter_f1:.1f}%\n"
        md += f"- **Budget Accuracy:** {m.budget_match_count}/{m.total_queries} ({m.budget_accuracy:.1f}%)\n"
        md += f"- **Language Robustness:**\n"
        md += f"  - Arabic: {m.arabic_match_count}/{m.arabic_total_count} ({m.arabic_accuracy:.1f}%)\n"
        md += f"  - English: {m.english_match_count}/{m.english_total_count} ({m.english_accuracy:.1f}%)\n"
        md += f"- **Average Latency:** {m.avg_latency:.2f} seconds/query\n\n"

        # List failures if any
        failures = [r for r in m.results if not (r.schema_valid and r.category_match and r.budget_match)]
        if failures:
            md += "### Sample Divergences / Failed Cases (up to 5 shown):\n\n"
            for fail in failures[:5]:
                md += f"- **[ID {fail.test_id}]** *\"{fail.message}\"*\n"
                if fail.error:
                    md += f"  - Error: `{fail.error}`\n"
                else:
                    md += f"  - Category Match: {fail.category_match}, Filters F1: {fail.filter_f1:.2f}, Budget Match: {fail.budget_match}\n"
            md += "\n"

    return md


def generate_detailed_markdown_file(metrics_list: List[ModelMetrics], dataset: List[Dict[str, Any]], output_path: str):
    md = "# AI Shopping Assistant - Detailed Test Case Results\n\n"
    md += f"*Generated on: {time.strftime('%Y-%m-%d %H:%M:%S')}*\n\n"

    for m in metrics_list:
        md += f"# Model: `{m.model_name}`\n\n"
        md += f"**Overall Score:** {m.composite_score:.1f}% | **Schema Valid:** {m.schema_valid_count}/{m.total_queries} | **Category Acc:** {m.category_accuracy:.1f}%\n\n"
        md += "---\n\n"

        for r in m.results:
            exp = next((d["expected"] for d in dataset if d["id"] == r.test_id), {})
            pred = r.parsed_output or {}
            exp_filters = exp.get("filters", {})
            pred_filters = pred.get("filters", {})
            exp_budget = exp.get("budget", {})
            pred_budget = pred.get("budget", {})

            pass_all = r.schema_valid and r.category_match and r.budget_match
            status_tag = "PASS" if pass_all else "DIVERGED"
            req_type = pred.get("request_type") or ("occasion_based" if r.is_vague else "specific_product")
            query_type = "Occasion-Based Shopping" if req_type == "occasion_based" else "Specific Product"

            md += f"### Test #{r.test_id}: \"{r.message}\"\n\n"
            md += f"- **Status:** `{status_tag}` | **Type:** {query_type} | **Language:** `{r.language}` | **Latency:** {r.latency:.2f}s\n"
            if r.error:
                md += f"- **Error:** `{r.error}`\n"

            if req_type == "occasion_based":
                md += f"- **Occasion:** `{pred.get('occasion') or exp_filters.get('occasion')}`\n"
                owned = pred.get("already_owned_items", [])
                if owned:
                    md += f"- **Already Owned Items (Excluded):** {', '.join(owned)}\n"
                
                cats = pred.get("categories", [])
                if cats:
                    md += "- **Recommended Categories & Reasoning:**\n"
                    for c in cats:
                        c_name = c.get("category", "")
                        c_reason = c.get("reason", "")
                        md += f"  - **{c_name}**: {c_reason}\n"
                
                clarify = pred.get("clarifying_question")
                if clarify:
                    md += f"- **Clarifying Question:** *\"{clarify}\"*\n"
            else:
                md += f"- **Category:** Expected: `{exp.get('category')}` | Predicted: `{pred.get('category')}` | {'Match' if r.category_match else 'Mismatch'}\n"

            md += f"- **Filters (F1: {r.filter_f1*100:.0f}%):**\n"
            for k in ["color", "brand", "size", "gender", "occasion"]:
                ev = exp_filters.get(k)
                pv = pred_filters.get(k)
                f_match = "Match" if _normalize_str(ev) == _normalize_str(pv) else f"Mismatch (Expected: {ev}, Got: {pv})"
                md += f"  - `{k}`: {f_match}\n"
            md += f"- **Budget:** Expected: `{exp_budget}` | Predicted: `{pred_budget}` | {'Match' if r.budget_match else 'Mismatch'}\n\n"
            md += "<details><summary>View Raw JSON</summary>\n\n"
            md += "```json\n" + (json.dumps(pred, indent=2, ensure_ascii=False) if pred else r.raw_output) + "\n```\n\n"
            md += "</details>\n\n---\n\n"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Detailed test results markdown written to: {output_path}")


def generate_detailed_csv_file(metrics_list: List[ModelMetrics], dataset: List[Dict[str, Any]], output_path: str):
    import csv
    
    rows = []
    rows.append([
        "Model", "Test ID", "Message", "Language", "Type", "Status",
        "Category Match", "Expected Category", "Predicted Category",
        "Recommended Categories & Reasoning",
        "Filters F1 (%)",
        "Expected Color", "Predicted Color",
        "Expected Brand", "Predicted Brand",
        "Expected Size", "Predicted Size",
        "Expected Gender", "Predicted Gender",
        "Expected Occasion", "Predicted Occasion",
        "Budget Match", "Expected Budget Max", "Predicted Budget Max",
        "Latency (s)"
    ])
    for m in metrics_list:
        for r in m.results:
            exp = next((d["expected"] for d in dataset if d["id"] == r.test_id), {})
            pred = r.parsed_output or {}
            exp_filters = exp.get("filters", {})
            pred_filters = pred.get("filters", {})
            exp_budget = exp.get("budget", {})
            pred_budget = pred.get("budget", {})
            pass_all = "PASS" if (r.schema_valid and r.category_match and r.budget_match) else "DIVERGED"
            q_type = "Occasion-Based" if (pred.get("request_type") == "occasion_based" or r.is_vague) else "Specific"

            reasons_str = ""
            if pred.get("categories"):
                reasons_str = "; ".join(f"{c.get('category')}: {c.get('reason')}" for c in pred.get("categories", []))

            rows.append([
                m.model_name, r.test_id, r.message, r.language, q_type, pass_all,
                r.category_match, exp.get("category"), pred.get("category"),
                reasons_str,
                f"{r.filter_f1*100:.1f}",
                exp_filters.get("color"), pred_filters.get("color"),
                exp_filters.get("brand"), pred_filters.get("brand"),
                exp_filters.get("size"), pred_filters.get("size"),
                exp_filters.get("gender"), pred_filters.get("gender"),
                exp_filters.get("occasion"), pred_filters.get("occasion"),
                r.budget_match, exp_budget.get("max"), pred_budget.get("max"),
                f"{r.latency:.2f}"
            ])

    try:
        with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        print(f"Detailed test results CSV written to: {output_path}")
    except PermissionError:
        alt_path = output_path.replace(".csv", "_updated.csv")
        try:
            with open(alt_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerows(rows)
            print(f"Notice: '{output_path}' is open in another program (e.g. Excel). Saved CSV to: {alt_path}")
        except Exception as e:
            print(f"Notice: Could not write CSV ({e}), markdown results are safely saved.")


def main():
    parser = argparse.ArgumentParser(description="Evaluate and compare LLMs on Shopping Assistant dataset")
    parser.add_argument(
        "--models",
        type=str,
        default="ollama:qwen3",
        help="Comma-separated list of model specs (e.g. 'ollama:qwen3,mock')",
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default=str(Path(__file__).resolve().parent / "tests" / "test_dataset.json"),
        help="Path to test_dataset.json",
    )
    parser.add_argument("--limit", type=int, default=None, help="Limit number of test samples to run")
    parser.add_argument(
        "--lang",
        type=str,
        default=None,
        choices=["en", "ar", "mixed"],
        help="Filter dataset by language",
    )
    parser.add_argument(
        "--output-md",
        type=str,
        default=str(Path(__file__).resolve().parent / "evaluation_results.md"),
        help="File path to save the markdown evaluation report",
    )
    parser.add_argument("--api-key", type=str, default=None, help="API key for Groq/OpenAI (optional, falls back to env var)")
    parser.add_argument("--verbose", action="store_true", help="Print verbose error traces")
    args = parser.parse_args()

    # Load dataset
    with open(args.dataset, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    if args.lang:
        dataset = [d for d in dataset if d.get("expected", {}).get("language") == args.lang]

    if args.limit:
        dataset = dataset[: args.limit]

    print(f"Loaded {len(dataset)} test samples from {args.dataset}")

    # Build adapters
    adapters: List[BaseModelAdapter] = []
    for spec in args.models.split(","):
        spec = spec.strip()
        if not spec:
            continue
        if spec == "mock":
            adapters.append(MockAdapter())
        elif spec.startswith("ollama:"):
            model_name = spec.split(":", 1)[1]
            adapters.append(OllamaAdapter(model_name=model_name))
        elif spec.startswith("groq:"):
            model_name = spec.split(":", 1)[1]
            adapters.append(GroqAdapter(model_name=model_name, api_key=args.api_key))
        elif spec.startswith("openai:"):
            model_name = spec.split(":", 1)[1]
            adapters.append(
                OpenAICompatibleAdapter(
                    name=f"openai/{model_name}",
                    model_name=model_name,
                    base_url="https://api.openai.com/v1",
                    api_key=args.api_key or os.getenv("OPENAI_API_KEY", ""),
                )
            )
        else:
            # Default to Ollama with specified model name
            adapters.append(OllamaAdapter(model_name=spec))

    if not adapters:
        print("No valid models specified.")
        return

    metrics_list: List[ModelMetrics] = []
    for adapter in adapters:
        metrics = evaluate_model_on_dataset(adapter, dataset, verbose=args.verbose)
        metrics_list.append(metrics)

    # Generate and print report
    report_md = format_markdown_report(metrics_list)
    print("\n" + "=" * 80)
    print(report_md)
    print("=" * 80)

    # Save summary report to file
    with open(args.output_md, "w", encoding="utf-8") as f:
        f.write(report_md)
    print(f"\nSummary report saved to: {args.output_md}")

    # Save detailed per-query file (markdown and CSV)
    parent_dir = Path(args.output_md).parent
    detailed_md_path = parent_dir / "detailed_test_results.md"
    generate_detailed_markdown_file(metrics_list, dataset, str(detailed_md_path))

    detailed_csv_path = parent_dir / "detailed_test_results.csv"
    generate_detailed_csv_file(metrics_list, dataset, str(detailed_csv_path))

    # Generate interactive HTML dashboard
    try:
        from generate_dashboard import generate_html
        dashboard_data = []
        for m in metrics_list:
            model_results = []
            for r in m.results:
                # Find matching test case expected
                exp = next((d["expected"] for d in dataset if d["id"] == r.test_id), {})
                model_results.append({
                    "test_id": r.test_id,
                    "message": r.message,
                    "language": r.language,
                    "is_vague": r.is_vague,
                    "latency": r.latency,
                    "raw_output": r.raw_output,
                    "parsed_output": r.parsed_output,
                    "schema_valid": r.schema_valid,
                    "error": r.error,
                    "category_match": r.category_match,
                    "filter_precision": r.filter_precision,
                    "filter_recall": r.filter_recall,
                    "filter_f1": r.filter_f1,
                    "budget_match": r.budget_match,
                    "language_match": r.language_match,
                    "expected": exp,
                })
            dashboard_data.append({
                "model_name": m.model_name,
                "results": model_results,
            })
        html_path = Path(args.output_md).parent / "evaluation_dashboard.html"
        generate_html(dashboard_data, str(html_path))
        print(f"Visual HTML dashboard saved to: {html_path}")
    except Exception as e:
        print(f"Notice: Could not generate HTML dashboard ({e})")


if __name__ == "__main__":
    main()
