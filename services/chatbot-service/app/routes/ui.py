from fastapi import APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse

router = APIRouter(tags=["ui"])

UI_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Savi — AI Shopping Assistant</title>
  <style>
    :root {
      --bg: #0f172a;
      --surface: #1e293b;
      --surface-2: #273449;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --accent-2: #6366f1;
      --success: #22c55e;
      --warn: #f59e0b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
    }
    .container { max-width: 1180px; margin: 0 auto; padding: 28px 20px 60px; }
    header {
      display: flex; align-items: center; justify-content: space-between;
      flex-wrap: wrap; gap: 12px; margin-bottom: 24px;
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .logo {
      width: 42px; height: 42px; border-radius: 12px;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      display: grid; place-items: center; font-weight: 800; font-size: 20px;
    }
    h1 { margin: 0; font-size: 22px; }
    .subtitle { margin: 2px 0 0; color: var(--muted); font-size: 13px; }
    .status-pill {
      padding: 6px 12px; border-radius: 999px; font-size: 12px;
      background: var(--surface); border: 1px solid var(--border); color: var(--muted);
    }
    .status-pill strong { color: var(--success); }

    .search-box {
      display: flex; gap: 10px; background: var(--surface);
      padding: 10px; border-radius: 16px; border: 1px solid var(--border);
      box-shadow: 0 10px 30px rgba(0,0,0,0.25);
    }
    .search-box input {
      flex: 1; background: transparent; border: none; outline: none;
      color: var(--text); font-size: 16px; padding: 10px 12px;
    }
    .search-box button {
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      color: #fff; border: none; border-radius: 12px; padding: 12px 24px;
      font-weight: 600; font-size: 15px; cursor: pointer;
    }
    .search-box button:disabled { opacity: 0.6; cursor: wait; }

    .samples {
      display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 24px;
    }
    .chip {
      background: var(--surface); color: var(--muted); border: 1px solid var(--border);
      padding: 6px 12px; border-radius: 999px; font-size: 13px; cursor: pointer;
      transition: all 0.15s ease;
    }
    .chip:hover { border-color: var(--accent); color: var(--text); }

    .meta-bar {
      display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 20px;
      background: var(--surface); border: 1px solid var(--border);
      padding: 12px 14px; border-radius: 12px; font-size: 13px;
    }
    .badge {
      background: var(--surface-2); padding: 4px 10px; border-radius: 8px;
      color: var(--text); border: 1px solid var(--border);
    }
    .badge.accent { border-color: var(--accent); color: var(--accent); }
    .badge.ok { border-color: var(--success); color: var(--success); }

    .clarify {
      background: rgba(245, 158, 11, 0.12); border: 1px solid var(--warn);
      border-radius: 14px; padding: 20px; font-size: 16px; line-height: 1.5;
    }
    .error-box {
      background: rgba(239, 68, 68, 0.12); border: 1px solid #ef4444;
      border-radius: 14px; padding: 16px; color: #fecaca;
    }

    .section-title {
      display: flex; align-items: baseline; justify-content: space-between;
      flex-wrap: wrap; gap: 8px; margin: 24px 0 12px;
    }
    .section-title h2 { margin: 0; font-size: 18px; }
    .section-reason { color: var(--muted); font-size: 13px; margin: 4px 0 0; }

    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
      gap: 16px;
    }
    .card {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 14px; overflow: hidden; display: flex; flex-direction: column;
      transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .card:hover { transform: translateY(-2px); border-color: var(--accent); }
    .img-wrap {
      position: relative; width: 100%; aspect-ratio: 3 / 4;
      background: #fff; display: flex; align-items: center; justify-content: center;
      overflow: hidden;
    }
    .img-wrap img {
      width: 100%; height: 100%; object-fit: cover;
    }
    .score-tag {
      position: absolute; top: 10px; right: 10px;
      background: rgba(15, 23, 42, 0.85); color: var(--accent);
      font-size: 11px; font-weight: 700; padding: 4px 8px; border-radius: 8px;
      backdrop-filter: blur(4px);
    }
    .card-body { padding: 12px 14px 14px; display: flex; flex-direction: column; gap: 6px; flex: 1; }
    .brand-row { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--muted); }
    .title { font-size: 14px; font-weight: 600; line-height: 1.35; color: var(--text); }
    .price { margin-top: auto; padding-top: 6px; font-size: 16px; font-weight: 700; color: var(--success); }
    .tags { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 4px; }
    .tag {
      font-size: 11px; padding: 2px 7px; border-radius: 6px;
      background: var(--surface-2); color: var(--muted);
    }
    .empty { text-align: center; padding: 40px 20px; color: var(--muted); }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="brand">
        <div class="logo">S</div>
        <div>
          <h1>Savi — AI Shopping Assistant</h1>
          <p class="subtitle">Real dataset retrieval (3,000 products · BGE-M3 + Qdrant)</p>
        </div>
      </div>
      <div id="health" class="status-pill">Checking services...</div>
    </header>

    <form class="search-box" id="chat-form">
      <input id="query-input" type="text" dir="auto"
        placeholder="Ask in English, Arabic, or Egyptian Arabic... e.g. عايز كوتشي أسود رياضي" required />
      <button id="submit-btn" type="submit">Search</button>
    </form>

    <div class="samples">
      <button class="chip" data-q="navy blue formal shirt for men">Navy blue formal shirt</button>
      <button class="chip" data-q="عايز كوتشي أسود رياضي">عايز كوتشي أسود رياضي</button>
      <button class="chip" data-q="black leather handbag للجامعة">Black handbag للجامعة</button>
      <button class="chip" data-q="Nike under 2000">Nike under 2000 (No category)</button>
      <button class="chip" data-q="I'm preparing for a graduation party with budget 4000 EGP">Graduation occasion bundle</button>
      <button class="chip" data-q="can you help me shop?">Vague (Clarifying question)</button>
    </div>

    <div id="output"></div>
  </div>

  <script>
    const form = document.getElementById("chat-form");
    const input = document.getElementById("query-input");
    const btn = document.getElementById("submit-btn");
    const output = document.getElementById("output");
    const healthEl = document.getElementById("health");

    async function loadHealth() {
      try {
        const res = await fetch("/health");
        const data = await res.json();
        healthEl.innerHTML = `LLM: <strong>${data.llm_provider}/${data.llm_model}</strong> · Retrieval: <strong>${data.retrieval_connected ? "Connected" : "Off"}</strong>`;
      } catch {
        healthEl.textContent = "Service offline";
      }
    }

    function escapeHtml(str) {
      return String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function renderCard(p) {
      const imgUrl = p.image_url ? p.image_url.replace(/^http:\\/\\//i, "https://") : "";
      const fallbackUrl = p.image_url || "";
      const colors = (p.colors || []).slice(0, 2).map(c => `<span class="tag">${escapeHtml(c)}</span>`).join("");
      const subcat = p.subcategory || p.category || "";
      const priceText = p.price != null ? `${p.price.toFixed(0)} ${escapeHtml(p.currency || "INR")}` : "Price N/A";
      const scorePct = p.score != null ? `${(p.score * 100).toFixed(1)}%` : "";

      return `
        <div class="card">
          <div class="img-wrap">
            ${imgUrl
              ? `<img src="${escapeHtml(imgUrl)}" alt="${escapeHtml(p.title)}" loading="lazy"
                   onerror="if(this.dataset.retry!=='1' && '${escapeHtml(fallbackUrl)}'){this.dataset.retry='1';this.src='${escapeHtml(fallbackUrl)}';}else{this.style.display='none';this.parentElement.innerHTML='<span style=color:#64748b;font-size:12px>No image</span>';}" />`
              : `<span style="color:#64748b;font-size:12px">No image</span>`}
            ${scorePct ? `<span class="score-tag">${scorePct}</span>` : ""}
          </div>
          <div class="card-body">
            <div class="brand-row">
              <span>${escapeHtml(p.brand || "Unknown")}</span>
              <span>#${p.product_id}</span>
            </div>
            <div class="title">${escapeHtml(p.title)}</div>
            <div class="tags">
              ${subcat ? `<span class="tag">${escapeHtml(subcat)}</span>` : ""}
              ${p.gender ? `<span class="tag">${escapeHtml(p.gender)}</span>` : ""}
              ${colors}
            </div>
            <div class="price">${priceText}</div>
          </div>
        </div>
      `;
    }

    function renderResponse(data) {
      const req = data.parsed_request;
      const meta = data.meta;
      const badges = [
        `<span class="badge accent">Type: ${escapeHtml(req.request_type)}</span>`,
        req.category ? `<span class="badge">Category: ${escapeHtml(req.category)}</span>` : `<span class="badge">Category: Any</span>`,
        req.filters?.color ? `<span class="badge">Color: ${escapeHtml(req.filters.color)}</span>` : "",
        req.filters?.brand ? `<span class="badge">Brand: ${escapeHtml(req.filters.brand)}</span>` : "",
        req.filters?.gender ? `<span class="badge">Gender: ${escapeHtml(req.filters.gender)}</span>` : "",
        req.budget?.max != null ? `<span class="badge">Max Budget: ${req.budget.max} ${escapeHtml(req.budget.currency)}</span>` : "",
        meta.filter_mode ? `<span class="badge ok">Filter Mode: ${escapeHtml(meta.filter_mode)}</span>` : "",
        `<span class="badge">Lang: ${escapeHtml(req.language)}</span>`,
      ].filter(Boolean).join("");

      let html = `<div class="meta-bar">${badges}</div>`;

      if (data.status === "clarification_needed" && data.clarifying_question) {
        html += `<div class="clarify" dir="auto"><strong>Savi asks:</strong> ${escapeHtml(data.clarifying_question)}</div>`;
        output.innerHTML = html;
        return;
      }

      if (data.category_plans && data.category_plans.length > 0) {
        const totalBadge = data.estimated_total != null
          ? `<span class="badge ok">Est. Bundle Total: ${data.estimated_total}</span>`
          : "";
        html += `<div class="section-title"><h2>Occasion Shopping Bundle (${escapeHtml(req.occasion || "Curated")})</h2>${totalBadge}</div>`;
        for (const plan of data.category_plans) {
          html += `
            <div class="section-title">
              <div>
                <h2>${escapeHtml(plan.category)}</h2>
                <p class="section-reason" dir="auto">${escapeHtml(plan.reason)}</p>
              </div>
              ${plan.filter_mode ? `<span class="badge">${escapeHtml(plan.filter_mode)}</span>` : ""}
            </div>
            <div class="grid">${plan.products.map(renderCard).join("") || '<div class="empty">No products found for this category.</div>'}</div>
          `;
        }
      } else if (data.products && data.products.length > 0) {
        html += `<div class="section-title"><h2>Retrieved Products (${data.products.length})</h2></div>`;
        html += `<div class="grid">${data.products.map(renderCard).join("")}</div>`;
      } else {
        html += `<div class="empty">No matching products found.</div>`;
      }

      output.innerHTML = html;
    }

    async function runSearch(query) {
      btn.disabled = true;
      btn.textContent = "Searching...";
      output.innerHTML = `<div class="empty">Searching 3,000 products with BGE-M3 + Qdrant...</div>`;
      try {
        const res = await fetch("/api/v1/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: query, session_id: "web-ui" }),
        });
        const data = await res.json();
        if (!res.ok) {
          output.innerHTML = `<div class="error-box">Error (${res.status}): ${escapeHtml(data.detail || JSON.stringify(data))}</div>`;
          return;
        }
        renderResponse(data);
      } catch (err) {
        output.innerHTML = `<div class="error-box">Network error: ${escapeHtml(err.message)}</div>`;
      } finally {
        btn.disabled = false;
        btn.textContent = "Search";
      }
    }

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const q = input.value.trim();
      if (q) runSearch(q);
    });

    document.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        input.value = chip.dataset.q;
        runSearch(chip.dataset.q);
      });
    });

    loadHealth();
  </script>
</body>
</html>
"""


@router.get("/", include_in_schema=False)
async def root_redirect() -> RedirectResponse:
    return RedirectResponse(url="/ui")


@router.get("/ui", response_class=HTMLResponse, summary="Visual Savi Shopping Assistant UI")
async def shopping_ui() -> HTMLResponse:
    return HTMLResponse(content=UI_HTML)
