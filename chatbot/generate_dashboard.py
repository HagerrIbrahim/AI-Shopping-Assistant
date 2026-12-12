import json
import os
import sys
from pathlib import Path

# Ensure UTF-8 output
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def generate_html(report_data: list, output_html_path: str):
    """
    report_data is a list of dicts for each model containing:
    {
       "model_name": str,
       "summary": dict,
       "results": list of TestCaseResult dicts
    }
    """
    html_template = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Shopping Assistant - Model Results Dashboard</title>
    <style>
        :root {
            --bg: #0f172a;
            --card-bg: #1e293b;
            --border: #334155;
            --text: #f8fafc;
            --text-muted: #94a3b8;
            --accent: #38bdf8;
            --success: #22c55e;
            --danger: #ef4444;
            --warning: #f59e0b;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: var(--bg);
            color: var(--text);
            margin: 0;
            padding: 24px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        h1 { margin-bottom: 8px; color: var(--accent); }
        .subtitle { color: var(--text-muted); margin-bottom: 24px; }
        .tabs {
            display: flex;
            gap: 12px;
            margin-bottom: 20px;
            border-bottom: 1px solid var(--border);
            padding-bottom: 12px;
        }
        .tab-btn {
            background: var(--card-bg);
            border: 1px solid var(--border);
            color: var(--text);
            padding: 8px 16px;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 500;
        }
        .tab-btn.active {
            background: var(--accent);
            color: #0f172a;
            border-color: var(--accent);
            font-weight: bold;
        }
        .controls {
            display: flex;
            gap: 12px;
            margin-bottom: 24px;
            flex-wrap: wrap;
        }
        .search-box {
            flex: 1;
            min-width: 250px;
            padding: 10px 16px;
            background: var(--card-bg);
            border: 1px solid var(--border);
            color: var(--text);
            border-radius: 8px;
            outline: none;
        }
        .filter-btn {
            background: var(--card-bg);
            border: 1px solid var(--border);
            color: var(--text-muted);
            padding: 8px 14px;
            border-radius: 8px;
            cursor: pointer;
        }
        .filter-btn.active {
            color: var(--text);
            border-color: var(--accent);
            background: #1e3a5f;
        }
        .query-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 16px;
            transition: border-color 0.2s;
        }
        .query-card:hover {
            border-color: var(--accent);
        }
        .card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
        }
        .badge {
            font-size: 11px;
            font-weight: 600;
            padding: 4px 8px;
            border-radius: 6px;
            text-transform: uppercase;
        }
        .badge-pass { background: rgba(34, 197, 94, 0.2); color: var(--success); }
        .badge-fail { background: rgba(239, 68, 68, 0.2); color: var(--danger); }
        .badge-lang { background: rgba(56, 189, 248, 0.2); color: var(--accent); }
        .badge-vague { background: rgba(245, 158, 11, 0.2); color: var(--warning); }
        .query-text {
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 12px;
            line-height: 1.5;
        }
        .rtl { direction: rtl; text-align: right; }
        .diff-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
            margin-top: 12px;
        }
        @media (max-width: 768px) {
            .diff-grid { grid-template-columns: 1fr; }
        }
        .diff-col {
            background: #0f172a;
            padding: 12px;
            border-radius: 8px;
            border: 1px solid var(--border);
            overflow-x: auto;
        }
        .diff-title {
            font-size: 12px;
            font-weight: 600;
            color: var(--text-muted);
            margin-bottom: 8px;
            text-transform: uppercase;
        }
        pre {
            margin: 0;
            font-family: "Consolas", monospace;
            font-size: 13px;
            line-height: 1.4;
            color: #e2e8f0;
        }
        .field-badges {
            display: flex;
            gap: 8px;
            margin-top: 10px;
            flex-wrap: wrap;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>AI Shopping Assistant: Model Results Dashboard</h1>
        <div class="subtitle">Inspect individual shopping requests and model extractions across Arabic, English, and Vague queries.</div>

        <div class="controls">
            <input type="text" id="search" class="search-box" placeholder="Search query or keyword..." oninput="filterCards()">
            <button class="filter-btn active" onclick="setFilter('all', this)">All</button>
            <button class="filter-btn" onclick="setFilter('pass', this)">Passed</button>
            <button class="filter-btn" onclick="setFilter('fail', this)">Divergent / Failed</button>
            <button class="filter-btn" onclick="setFilter('ar', this)">Arabic (ar)</button>
            <button class="filter-btn" onclick="setFilter('mixed', this)">Mixed</button>
            <button class="filter-btn" onclick="setFilter('vague', this)">Vague Queries</button>
        </div>

        <div id="cards-container"></div>
    </div>

    <script>
        const reportData = DATA_PLACEHOLDER;
        let currentFilter = 'all';

        function isRTL(text) {
            return /[\u0600-\u06FF]/.test(text);
        }

        function render() {
            const container = document.getElementById('cards-container');
            container.innerHTML = '';
            const search = document.getElementById('search').value.toLowerCase();

            // Render first model's results for now
            const modelResults = reportData[0].results;

            modelResults.forEach(item => {
                const passes = item.category_match && item.budget_match && item.schema_valid;
                const statusType = passes ? 'pass' : 'fail';
                const isVague = item.is_vague;
                const lang = item.language;

                // Filtering
                if (currentFilter === 'pass' && !passes) return;
                if (currentFilter === 'fail' && passes) return;
                if (currentFilter === 'ar' && lang !== 'ar') return;
                if (currentFilter === 'mixed' && lang !== 'mixed') return;
                if (currentFilter === 'vague' && !isVague) return;

                if (search && !item.message.toLowerCase().includes(search)) return;

                const card = document.createElement('div');
                card.className = 'query-card';

                const rtlClass = isRTL(item.message) ? 'rtl' : '';

                card.innerHTML = `
                    <div class="card-header">
                        <div>
                            <strong>#${item.test_id}</strong>
                            <span class="badge ${passes ? 'badge-pass' : 'badge-fail'}">${passes ? 'MATCH' : 'DIVERGED'}</span>
                            <span class="badge badge-lang">${lang}</span>
                            ${isVague ? '<span class="badge badge-vague">VAGUE</span>' : ''}
                        </div>
                        <div style="font-size: 12px; color: var(--text-muted);">${item.latency.toFixed(2)}s</div>
                    </div>
                    <div class="query-text ${rtlClass}">"${item.message}"</div>
                    <div class="field-badges">
                        <span class="badge ${item.category_match ? 'badge-pass' : 'badge-fail'}">Category: ${item.category_match ? 'OK' : 'MISMATCH'}</span>
                        <span class="badge ${item.budget_match ? 'badge-pass' : 'badge-fail'}">Budget: ${item.budget_match ? 'OK' : 'MISMATCH'}</span>
                        <span class="badge ${item.filter_f1 >= 0.8 ? 'badge-pass' : (item.filter_f1 > 0 ? 'badge-vague' : 'badge-fail')}">Filters F1: ${(item.filter_f1 * 100).toFixed(0)}%</span>
                    </div>
                    <div class="diff-grid">
                        <div class="diff-col">
                            <div class="diff-title">Expected</div>
                            <pre>${JSON.stringify(item.expected, null, 2)}</pre>
                        </div>
                        <div class="diff-col">
                            <div class="diff-title">Model Output (${reportData[0].model_name})</div>
                            <pre>${item.parsed_output ? JSON.stringify(item.parsed_output, null, 2) : (item.error || 'Failed to parse JSON')}</pre>
                        </div>
                    </div>
                `;
                container.appendChild(card);
            });
        }

        function setFilter(filter, btn) {
            currentFilter = filter;
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            render();
        }

        function filterCards() {
            render();
        }

        render();
    </script>
</body>
</html>
"""
    json_data = json.dumps(report_data, ensure_ascii=False)
    final_html = html_template.replace("DATA_PLACEHOLDER", json_data)
    with open(output_html_path, "w", encoding="utf-8") as f:
        f.write(final_html)
    print(f"Generated HTML Dashboard: {output_html_path}")


if __name__ == "__main__":
    # Test with dummy data
    dataset_path = Path(__file__).resolve().parent / "tests" / "test_dataset.json"
    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    dummy_results = []
    for d in dataset:
        dummy_results.append({
            "test_id": d["id"],
            "message": d["message"],
            "language": d["expected"].get("language", "en"),
            "is_vague": d["expected"].get("category") is None,
            "latency": 0.05,
            "raw_output": "{}",
            "parsed_output": d["expected"],
            "schema_valid": True,
            "error": None,
            "category_match": True,
            "filter_precision": 1.0,
            "filter_recall": 1.0,
            "filter_f1": 1.0,
            "budget_match": True,
            "language_match": True,
            "expected": d["expected"],
        })

    sample_report = [{
        "model_name": "qwen2.5:72b",
        "results": dummy_results
    }]

    out_path = Path(__file__).resolve().parent / "evaluation_dashboard.html"
    generate_html(sample_report, str(out_path))
