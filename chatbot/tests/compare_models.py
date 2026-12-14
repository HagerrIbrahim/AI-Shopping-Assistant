"""Compare local Ollama (qwen2.5) vs Groq API (qwen/qwen3.8-27b) on test_dataset.json."""

import argparse
import csv
import json
import math
import os
import random
import re
import statistics
import sys
import time
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
CHATBOT_DIR = TESTS_DIR.parent
sys.path.insert(0, str(CHATBOT_DIR))

import chatbot_service as cs  # noqa: E402

DATASET_PATH = TESTS_DIR / "test_dataset.json"
CACHE_PATH = TESTS_DIR / "compare_cache.json"

OCCASION_SYNONYMS = {
    "gym": "sports / training",
    "workout": "sports / training",
    "training": "sports / training",
    "sports": "sports / training",
    "office": "work",
    "business": "work",
    "hiking trip": "hiking",
    "graduation": "graduation party",
    "dinner": "party",
    "dinner party": "party",
    "travelling": "travel",
    "traveling": "travel",
    "trip": "travel",
    "casual outings": "everyday",
    "daily use": "everyday",
}


def norm_text(val: object) -> str | None:
    cleaned = cs._clean_text(val)
    return cleaned.casefold() if cleaned else None


def norm_occasion(val: object) -> str | None:
    t = norm_text(val)
    return OCCASION_SYNONYMS.get(t, t) if t else None


def lang_group(msg: str) -> str:
    if cs._FRANCO.search(msg) and not cs._ARABIC_LETTER.search(msg):
        return "franco"
    return cs._detect_language(msg)


def call_groq_strict(message: str) -> tuple[str, float, bool]:
    """Call Groq with strict OUTPUT_SCHEMA and reasoning_effort='none'. Handles 429.

    Returns (content, latency, retried_after_schema_failure).
    """
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise cs.GroqAPIError("GROQ_API_KEY is not set.")

    payload = {
        "model": cs.GROQ_MODEL_NAME,
        "messages": cs._build_messages(message, cs.SYSTEM_PROMPT),
        "temperature": 0,
        "max_tokens": cs.GROQ_MAX_TOKENS,
        "reasoning_effort": "none",
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "shopping_request",
                "strict": True,
                "schema": cs.OUTPUT_SCHEMA,
            },
        },
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    schema_retried = False
    rate_limits = 0
    while True:
        t0 = time.perf_counter()
        resp = cs._SESSION.post(cs.GROQ_URL, json=payload, headers=headers, timeout=cs.REQUEST_TIMEOUT)
        dt = time.perf_counter() - t0
        if resp.status_code == 429:
            if rate_limits >= 6:
                raise cs.GroqAPIError("Groq rate limit persisted after retries.")
            wait = float(resp.headers.get("Retry-After") or (2 ** rate_limits))
            rate_limits += 1
            time.sleep(min(wait, 60.0))
            continue
        # Same single retry as the app.
        if resp.status_code == 400 and "json_validate_failed" in resp.text and not schema_retried:
            print("Schema failure, retrying once:", message)
            schema_retried = True
            continue
        if not resp.ok:
            raise cs.GroqAPIError(f"{resp.status_code}: {resp.text}")
        choice = resp.json()["choices"][0]
        if choice.get("finish_reason") == "length":
            raise cs.ModelJSONError("Groq output cut off.")
        return choice["message"]["content"], dt, schema_retried


def call_ollama(message: str) -> tuple[str, float, bool]:
    t0 = time.perf_counter()
    raw = cs.get_model_output(message, model_name=cs.MODEL_NAME, provider="ollama")
    return raw, time.perf_counter() - t0, False


def warmup_ollama() -> None:
    try:
        cs.get_model_output("black t-shirt", model_name=cs.MODEL_NAME, provider="ollama")
    except Exception:
        pass


def load_cache() -> dict:
    if CACHE_PATH.exists():
        return json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def budget_tuple(b: object) -> tuple[float | None, float | None, str]:
    if not isinstance(b, dict):
        return (None, None, "EGP")
    def num(x):
        try:
            return float(x) if x is not None else None
        except (TypeError, ValueError):
            return None
    cur = cs._clean_text(b.get("currency")) or "EGP"
    return (num(b.get("min")), num(b.get("max")), cur.upper())


def owned_cats(items: object) -> set[str]:
    cats = set()
    for it in items if isinstance(items, list) else []:
        s = cs._clean_text(it)
        if not s:
            continue
        found = cs._categories_for(s)
        cats.update(found if found else {s.casefold()})
    return cats


def word_overlap(a: object, b: object) -> float:
    sa, sb = norm_text(a), norm_text(b)
    if not sa and not sb:
        return None  # nothing to score
    if not sa or not sb:
        return 0.0
    ta = set(re.findall(r"\w+", sa))
    tb = set(re.findall(r"\w+", sb))
    return len(ta & tb) / len(ta | tb) if (ta | tb) else 1.0


def score_prediction(case: dict, pred: object, stage: str, model: str) -> tuple[dict, list[list]]:
    exp = case["expected"]
    msg = case["message"]
    cid = case["id"]
    lg = lang_group(msg)
    rt = exp["request_type"]
    errs = []

    def log_err(field: str, e_val: object, g_val: object) -> None:
        errs.append([model, stage, cid, lg, rt, field, str(e_val), str(g_val), msg])

    exp_cats = {r["category"].casefold() for r in exp.get("categories", []) if r.get("category")}

    if not isinstance(pred, dict):
        log_err("parse", "valid JSON dict", type(pred).__name__)
        return {
            "failed": 1, "req_type": 0, "category": 0, "budget": 0,
            "cat_prec": 0.0 if exp_cats else None,
            "cat_rec": 0.0 if exp_cats else None, "owned_match": 0, "owned_re_rec": 0,
            "color": 0, "brand": 0, "size": 0, "gender": 0,
            "color_inv": 0, "brand_inv": 0, "size_inv": 0, "gender_inv": 0,
            "occasion": 0, "clarify": 0, "search_overlap": 0.0 if exp.get("search_query") else None,
        }, errs

    m: dict = {"failed": 0}
    m["req_type"] = int(norm_text(pred.get("request_type")) == exp["request_type"])
    if not m["req_type"]:
        log_err("request_type", exp["request_type"], pred.get("request_type"))

    m["category"] = int(norm_text(pred.get("category")) == norm_text(exp.get("category")))
    if not m["category"]:
        log_err("category", exp.get("category"), pred.get("category"))

    m["budget"] = int(budget_tuple(pred.get("budget")) == budget_tuple(exp.get("budget")))
    if not m["budget"]:
        log_err("budget", exp.get("budget"), pred.get("budget"))

    got_cats_raw = pred.get("categories") if isinstance(pred.get("categories"), list) else []
    got_cats = {
        str(r.get("category")).strip().casefold()
        for r in got_cats_raw if isinstance(r, dict) and cs._clean_text(r.get("category"))
    }
    if not exp_cats and not got_cats:
        m["cat_prec"], m["cat_rec"] = None, None  # nothing to score
    elif not got_cats or not exp_cats:
        m["cat_prec"], m["cat_rec"] = 0.0, 0.0
        log_err("categories", sorted(exp_cats), sorted(got_cats))
    else:
        tp = len(exp_cats & got_cats)
        m["cat_prec"] = tp / len(got_cats)
        m["cat_rec"] = tp / len(exp_cats)
        if tp < len(exp_cats):
            log_err("categories", sorted(exp_cats), sorted(got_cats))

    exp_own = owned_cats(exp.get("already_owned_items"))
    got_own = owned_cats(pred.get("already_owned_items"))
    m["owned_match"] = int(exp_own == got_own)
    exp_own_catalog = {c for it in exp.get("already_owned_items", []) for c in cs._categories_for(it)}
    m["owned_re_rec"] = int(bool({c.casefold() for c in exp_own_catalog} & got_cats))
    if not m["owned_match"]:
        log_err("already_owned_items", sorted(exp_own), sorted(got_own))

    exp_f = exp.get("filters", {})
    got_f = pred.get("filters") if isinstance(pred.get("filters"), dict) else {}
    for attr in ("color", "brand", "size", "gender"):
        ev, gv = norm_text(exp_f.get(attr)), norm_text(got_f.get(attr))
        m[attr] = int(ev == gv)
        m[f"{attr}_inv"] = int(ev is None and gv is not None)
        if not m[attr]:
            log_err(f"filters.{attr}", exp_f.get(attr), got_f.get(attr))

    eo = norm_occasion(exp.get("occasion") or exp_f.get("occasion"))
    go = norm_occasion(pred.get("occasion") or got_f.get("occasion"))
    m["occasion"] = int(eo == go)
    if not m["occasion"]:
        log_err("occasion", eo, go)

    eq = bool(cs._clean_text(exp.get("clarifying_question")))
    gq = bool(cs._clean_text(pred.get("clarifying_question")))
    m["clarify"] = int(eq == gq)
    if not m["clarify"]:
        log_err("clarifying_question", eq, gq)

    m["search_overlap"] = word_overlap(exp.get("search_query"), pred.get("search_query"))
    return m, errs


def pct(vals: list[float | int | None]) -> str:
    vals = [v for v in vals if v is not None]
    return f"{100 * sum(vals) / len(vals):.1f}%" if vals else "-"


def agg_row(rows: list[dict], latencies: list[float]) -> dict:
    n = len(rows)
    p50 = f"{statistics.median(latencies):.2f}s" if latencies else "-"
    p95_val = sorted(latencies)[min(len(latencies) - 1, math.ceil(0.95 * len(latencies)) - 1)] if latencies else None
    p95 = f"{p95_val:.2f}s" if p95_val is not None else "-"
    return {
        "n": n,
        "fail": sum(r["failed"] for r in rows),
        "req_type": pct([r["req_type"] for r in rows]),
        "category": pct([r["category"] for r in rows]),
        "budget": pct([r["budget"] for r in rows]),
        "cat_P": pct([r["cat_prec"] for r in rows]),
        "cat_R": pct([r["cat_rec"] for r in rows]),
        "owned": pct([r["owned_match"] for r in rows]),
        "owned_rerec": sum(r["owned_re_rec"] for r in rows),
        "color": pct([r["color"] for r in rows]),
        "brand": pct([r["brand"] for r in rows]),
        "size": pct([r["size"] for r in rows]),
        "gender": pct([r["gender"] for r in rows]),
        "invented": sum(r[f"{a}_inv"] for r in rows for a in ("color", "brand", "size", "gender")),
        "occasion": pct([r["occasion"] for r in rows]),
        "clarify": pct([r["clarify"] for r in rows]),
        "query_ov": pct([r["search_overlap"] for r in rows]),
        "p50": p50,
        "p95": p95,
    }


def md_table(title: str, grouped: list[tuple[str, dict]]) -> str:
    cols = ["group", "n", "fail", "req_type", "category", "budget", "cat_P", "cat_R",
            "owned", "owned_rerec", "color", "brand", "size", "gender", "invented",
            "occasion", "clarify", "query_ov", "p50", "p95"]
    lines = [f"### {title}", "", "| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for name, d in grouped:
        lines.append("| " + " | ".join([name] + [str(d[c]) for c in cols[1:]]) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="all")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    if args.split == "dev":
        cases = [c for c in cases if c["id"] % 4 != 0]
    elif args.split == "holdout":
        cases = [c for c in cases if c["id"] % 4 == 0]
    if args.limit > 0:
        cases = cases[:args.limit]

    cache = load_cache()
    models = [("ollama", cs.MODEL_NAME, call_ollama), ("groq", cs.GROQ_MODEL_NAME, call_groq_strict)]

    warmup_ollama()

    for mkey, mname, fn in models:
        print(f"Running {mkey} ({mname}) on {len(cases)} cases...")
        for c in cases:
            ck = f"{mkey}:{c['id']}"
            if ck in cache and not cache[ck]["error"]:
                continue  # failed cases are sent again
            try:
                raw_text, lat, retried = fn(c["message"])
                cache[ck] = {"raw": raw_text, "latency": lat, "error": None, "retried": retried}
            except Exception as exc:
                cache[ck] = {"raw": None, "latency": None, "error": str(exc)}
            save_cache(cache)

    all_errors = []
    blind_pool = []
    md_parts = [f"# Model Comparison (`--split {args.split}`, N={len(cases)})\n"]

    for mkey, mname, _ in models:
        for stage in ("raw", "post"):
            records = []
            for c in cases:
                entry = cache[f"{mkey}:{c['id']}"]
                lat = entry["latency"]
                if entry["error"] or entry["raw"] is None:
                    pred = None
                else:
                    try:
                        decoded = cs.decode_model_output(entry["raw"])
                        pred = decoded if stage == "raw" else cs.postprocess_model_output(c["message"], decoded)
                    except Exception:
                        pred = None
                scores, errs = score_prediction(c, pred, stage, mkey)
                all_errors.extend(errs)
                records.append((c, scores, lat))

                if stage == "post" and isinstance(pred, dict):
                    for r in pred.get("categories", []):
                        if isinstance(r, dict) and cs._clean_text(r.get("reason")):
                            blind_pool.append((mkey, c["id"], c["message"], r.get("category"), r["reason"]))

            overall = [("overall", agg_row([s for _, s, _ in records], [l for _, _, l in records if l is not None]))]
            by_lang = []
            for lg in ("en", "ar", "mixed", "franco"):
                sub = [(s, l) for c, s, l in records if lang_group(c["message"]) == lg]
                if sub:
                    by_lang.append((lg, agg_row([s for s, _ in sub], [l for _, l in sub if l is not None])))
            by_rt = []
            for rt in ("specific_product", "occasion_based"):
                sub = [(s, l) for c, s, l in records if c["expected"]["request_type"] == rt]
                if sub:
                    by_rt.append((rt, agg_row([s for s, _ in sub], [l for _, l in sub if l is not None])))

            md_parts.append(md_table(f"{mkey} ({mname}) — {stage}", overall + by_lang + by_rt))

    retried = [c["id"] for c in cases if cache[f"groq:{c['id']}"].get("retried")]
    md_parts.append(
        "## Reliability\n"
        f"- Groq cases that needed a schema retry: {len(retried)} {retried}\n\n"
        "## Architecture, Cost & Privacy Notes\n"
        "- **Local (`qwen2.5:7b-instruct`, Ollama)**: no per-token API cost; messages stay on this machine; "
        "speed depends on local hardware.\n"
        "- **Cloud (`qwen/qwen3.8-27b`, Groq)**: messages go to a third-party API; per-token cost and "
        "rate limits (HTTP 429).\n"
    )

    summary_path = TESTS_DIR / f"summary_{args.split}.md"
    errors_path = TESTS_DIR / f"errors_{args.split}.csv"
    blind_path = TESTS_DIR / f"reasons_blind_{args.split}.csv"
    key_path = TESTS_DIR / f"reasons_blind_key_{args.split}.csv"
    summary_path.write_text("\n".join(md_parts), encoding="utf-8")

    with errors_path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["model", "stage", "case_id", "language_group", "request_type", "field", "expected", "got", "message"])
        w.writerows(all_errors)

    rng = random.Random(42)
    rng.shuffle(blind_pool)
    sampled = blind_pool[:30]
    if blind_path.exists():  # never overwrite your hand scores
        print(f"Kept existing {blind_path.name}; delete it and its key to make a new sample.")
        print(f"Saved {summary_path.name}, {errors_path.name}")
        return
    with blind_path.open("w", newline="", encoding="utf-8-sig") as fb, \
         key_path.open("w", newline="", encoding="utf-8-sig") as fk:
        wb, wk = csv.writer(fb), csv.writer(fk)
        wb.writerow(["sample_id", "case_id", "message", "category", "reason", "score_1_to_5"])
        wk.writerow(["sample_id", "model", "case_id", "category"])
        for idx, (mkey, cid, msg, cat, reason) in enumerate(sampled, 1):
            wb.writerow([idx, cid, msg, cat, reason, ""])
            wk.writerow([idx, mkey, cid, cat])

    print(f"Saved {summary_path.name}, {errors_path.name}, {blind_path.name}, {key_path.name}")


if __name__ == "__main__":
    main()