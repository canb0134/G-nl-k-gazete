import os
import json
import time
from datetime import datetime, timezone, timedelta
import feedparser
from google import genai
from google.genai import types

# Her kaynak için yayın adını (gazete/dergi) ve RSS URL'sini birlikte tutuyoruz
RSS_SOURCES = [
    # Global & US
    {"section": "World News", "region": "US & Global", "source": "BBC News", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"},
    {"section": "World News", "region": "US & Canada", "source": "BBC News", "url": "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml"},
    # UK & Economy
    {"section": "World News", "region": "UK & Business", "source": "BBC News", "url": "https://feeds.bbci.co.uk/news/uk/rss.xml"},
    {"section": "World News", "region": "Economy", "source": "BBC Business", "url": "https://feeds.bbci.co.uk/news/business/rss.xml"},
    # Europe
    {"section": "World News", "region": "Europe", "source": "DW", "url": "https://rss.dw.com/rdf/rss-en-eu"},
    {"section": "World News", "region": "Europe", "source": "France 24", "url": "https://www.france24.com/en/europe/rss"},
    # Asia
    {"section": "World News", "region": "Asia", "source": "BBC Asia", "url": "https://feeds.bbci.co.uk/news/world/asia/rss.xml"},
    {"section": "World News", "region": "Asia", "source": "DW Asia", "url": "https://rss.dw.com/rdf/rss-en-asia"},
    # Tech & Science
    {"section": "Tech & Science", "region": "Tech", "source": "BBC Tech", "url": "https://feeds.bbci.co.uk/news/technology/rss.xml"},
    {"section": "Tech & Science", "region": "Tech & Engineering", "source": "Ars Technica", "url": "https://feeds.arstechnica.com/arstechnica/index"},
    {"section": "Tech & Science", "region": "Emerging Tech", "source": "MIT Technology Review", "url": "https://www.technologyreview.com/feed/"},
    # General Knowledge & Ideas (History, Psychology, Philosophy, Science)
    {"section": "General Knowledge", "region": "Ideas & Psychology", "source": "Aeon", "url": "https://aeon.co/feed.rss"},
    {"section": "General Knowledge", "region": "History & Culture", "source": "Smithsonian Magazine", "url": "https://www.smithsonianmag.com/rss/latest_articles/"},
    {"section": "General Knowledge", "region": "Deep Science", "source": "Quanta Magazine", "url": "https://www.quantamagazine.org/feed/"},
]


def fetch_news() -> str:
    blocks = []
    for item in RSS_SOURCES:
        url = item["url"]
        source_name = item["source"]
        section = item["section"]
        region = item["region"]
        try:
            feed = feedparser.parse(url)
            entries_text = []
            for entry in feed.entries[:3]:
                title = entry.get("title", "").strip()
                summary = entry.get("summary", entry.get("description", "")).strip()
                clean_summary = " ".join(summary.split())[:420]
                if title:
                    entries_text.append(f"  * Title: {title} | Summary: {clean_summary}")
            if entries_text:
                blocks.append(
                    f"[{section} | {region} | Source: {source_name}]\n" + "\n".join(entries_text)
                )
        except Exception as e:
            print(f"RSS atlandi ({source_name} - {url}): {e}")
    return "\n\n".join(blocks) if blocks else "Global news, technology, and general knowledge updates."


def generate_briefing(raw_news: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    client = genai.Client(api_key=api_key) if api_key else genai.Client()

    prompt = f"""
You are creating a high-value daily morning briefing for a Turkish university student at CEFR B1-B2 level who wants:
1. Detailed, well-explained news summaries (5-6 sentences per story: what happened, background context, and why it matters).
2. Explicit source attribution (which newspaper/publication each item comes from, e.g., BBC News, DW, France 24, Ars Technica, MIT Technology Review, Aeon, Smithsonian Magazine, Quanta Magazine).
3. Strong focus on Tech/Science and General Knowledge (history, psychology, philosophy, culture, science).
4. Natural English expressions/chunks (phrasal verbs, collocations, everyday idioms) instead of isolated single words—every expression MUST actually appear in your summaries or deep-dive story.

Return ONLY valid JSON with this exact schema:
{{
  "headline": "Sharp, engaging title for today's briefing",
  "read_time": "4 min read",
  "world_news": [
    {{
      "region": "US / UK / Europe / Asia",
      "source": "Exact publication name from the RSS data",
      "title": "Clear English headline",
      "summary": "5-6 detailed sentences in clear B1-B2 English covering the event, context, and impact.",
      "tr_note": "1-2 short sentences in Turkish explaining background context or nuance."
    }}
  ],
  "tech_and_science": [
    {{
      "region": "Tech / Science",
      "source": "Exact publication name from the RSS data",
      "title": "Clear English headline",
      "summary": "5-6 detailed sentences in clear B1-B2 English explaining how it works and why it matters.",
      "tr_note": "1-2 short sentences in Turkish."
    }}
  ],
  "general_knowledge": {{
    "source": "Exact publication name (e.g., Aeon, Smithsonian Magazine, Quanta Magazine)",
    "category": "History / Psychology / Philosophy / Science",
    "topic": "Compelling title of the deep-dive idea or discovery",
    "story": "6-7 rich, clear B1-B2 English sentences explaining the concept, story, and insight.",
    "tr_takeaway": "2 clear sentences in Turkish summarizing the core takeaway."
  }},
  "expressions": [
    {{
      "phrase": "Natural phrasal verb, collocation, or everyday expression (2-5 words) actually used in the text above",
      "type": "Phrasal Verb / Collocation / Idiom",
      "meaning_en": "Clear B1-B2 English explanation",
      "meaning_tr": "Natural Turkish meaning",
      "in_context": "Short sentence showing natural usage"
    }}
  ]
}}

Rules:
- Include 4 items in world_news, 2 items in tech_and_science, 1 rich general_knowledge item, and 7 expressions.
- Make sure every item includes its accurate 'source' publication name.
- Prioritize natural multi-word expressions (phrasal verbs, collocations, set phrases) over single words.

RSS DATA:
{raw_news}
"""

    for attempt in range(1, 7):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.35,
                ),
            )
            text = (response.text or "").strip()
            if text.startswith("```"):
                text = text.strip("`")
                if text.startswith("json"):
                    text = text[4:].strip()
            data = json.loads(text)
            if isinstance(data, dict) and data.get("headline"):
                return data
        except Exception as e:
            wait = min(attempt * 5, 25)
            print(f"Deneme {attempt}/6 basarisiz: {e} -> {wait}s bekleniyor...")
            time.sleep(wait)

    return {
        "headline": "Daily Briefing — Model Busy, Retry Soon",
        "read_time": "2 min read",
        "world_news": [
            {
                "region": "Global",
                "source": "System Notice",
                "title": "Temporary high demand on the language model",
                "summary": "The briefing generator hit temporary high demand before completing all sections. You can trigger the workflow again shortly to pull fresh stories across world news, science, and culture. In the meantime, the archive remains available from the top date selector.",
                "tr_note": "Model tarafında anlık yoğunluk yaşandı; birkaç dakika sonra yeniden çalıştırdığında güncel bülten eklenecek."
            }
        ],
        "tech_and_science": [],
        "general_knowledge": {
            "source": "Learning Note",
            "category": "Psychology",
            "topic": "Chunking in Language Acquisition",
            "story": "Learners remember multi-word chunks more easily than isolated words because the brain stores familiar combinations as single units. Spotting phrases like 'step up efforts' or 'shed light on' helps you build fluency faster.",
            "tr_takeaway": "Kelimeleri tek tek ezberlemek yerine kalıp halinde görmek akıcılığı hızlandırır."
        },
        "expressions": [
            {
                "phrase": "shed light on",
                "type": "Collocation",
                "meaning_en": "to make something easier to understand by providing new information",
                "meaning_tr": "bir konuya ışık tutmak, aydınlatmak",
                "in_context": "New findings shed light on how early cities adapted to climate shifts."
            }
        ]
    }


def render_html(archive: list) -> str:
    archive_json = json.dumps(archive, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="theme-color" content="#0d0d0d" />
  <title>Daily Global & English Briefing</title>
  <style>
    :root {{
      --bg: #0d0d0d;
      --card: #171717;
      --border: #262626;
      --text: #f5f5f5;
      --muted: #a3a3a3;
      --accent: #ff6b00;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.68;
      padding: 18px 16px 68px;
      max-width: 700px;
      margin: 0 auto;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--border);
      padding-bottom: 14px;
      margin-bottom: 18px;
      gap: 10px;
    }}
    .brand {{ font-weight: 800; font-size: 1.15rem; letter-spacing: -0.02em; }}
    .brand span {{ color: var(--accent); }}
    select {{
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 8px 10px;
      border-radius: 10px;
      font-size: 0.85rem;
    }}
    .meta-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;
      font-size: 0.78rem;
      color: var(--muted);
    }}
    .read-pill {{
      background: #222222;
      border: 1px solid var(--border);
      color: var(--text);
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.75rem;
    }}
    h1 {{ font-size: 1.45rem; margin-bottom: 16px; line-height: 1.28; }}
    h2 {{
      font-size: 0.8rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent);
      margin: 26px 0 12px;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px;
      margin-bottom: 14px;
    }}
    .tags {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      margin-bottom: 10px;
    }}
    .badge {{
      display: inline-block;
      background: rgba(255, 107, 0, 0.16);
      color: var(--accent);
      font-size: 0.72rem;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 6px;
      text-transform: uppercase;
    }}
    .source-tag {{
      font-size: 0.75rem;
      color: var(--muted);
      background: #202020;
      border: 1px solid var(--border);
      padding: 2px 8px;
      border-radius: 6px;
    }}
    .card h3 {{ font-size: 1.06rem; margin-bottom: 8px; line-height: 1.35; }}
    .card p {{ font-size: 0.95rem; color: #e8e8e8; }}
    .tr-note {{
      margin-top: 11px;
      padding-top: 10px;
      border-top: 1px dashed var(--border);
      font-size: 0.85rem;
      color: var(--muted);
    }}
    .expr-item {{
      border-bottom: 1px solid var(--border);
      padding: 14px 0;
    }}
    .expr-item:last-child {{ border-bottom: none; padding-bottom: 0; }}
    .expr-top {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .phrase {{ font-weight: 700; color: var(--accent); font-size: 1.02rem; }}
    .expr-type {{
      font-size: 0.72rem;
      color: var(--muted);
      background: #222;
      padding: 2px 7px;
      border-radius: 6px;
    }}
    .tr-meaning {{ font-size: 0.88rem; color: #fff; font-weight: 600; margin-top: 4px; }}
    .meaning-en {{ font-size: 0.87rem; color: var(--muted); margin-top: 3px; }}
    .example {{ font-size: 0.86rem; font-style: italic; color: #d4d4d4; margin-top: 6px; }}
  </style>
</head>
<body>
  <header>
    <div class="brand">DAILY<span>BRIEF</span></div>
    <select id="dateSelect"></select>
  </header>
  <main id="app"></main>
  <script>
    const ARCHIVE = {archive_json};
    const select = document.getElementById("dateSelect");
    const app = document.getElementById("app");

    ARCHIVE.forEach((entry, idx) => {{
      const opt = document.createElement("option");
      opt.value = idx;
      opt.textContent = entry.date;
      select.appendChild(opt);
    }});

    function renderArticleCards(list) {{
      return (list || []).map(item => `
        <div class="card">
          <div class="tags">
            <span class="badge">${{item.region || "Brief"}}</span>
            <span class="source-tag">Source: ${{item.source || "RSS"}}</span>
          </div>
          <h3>${{item.title || ""}}</h3>
          <p>${{item.summary || ""}}</p>
          <div class="tr-note">💡 ${{item.tr_note || ""}}</div>
        </div>
      `).join("");
    }}

    function render(index) {{
      const entry = ARCHIVE[index];
      if (!entry) return;
      const data = entry.content || {{}};

      const worldHtml = renderArticleCards(data.world_news);
      const techHtml = renderArticleCards(data.tech_and_science);

      const gk = data.general_knowledge || {{}};
      const gkHtml = gk.topic ? `
        <div class="card" style="border-color: rgba(255,107,0,0.45);">
          <div class="tags">
            <span class="badge">${{gk.category || "General Knowledge"}}</span>
            <span class="source-tag">Source: ${{gk.source || "Curated"}}</span>
          </div>
          <h3>${{gk.topic}}</h3>
          <p>${{gk.story || ""}}</p>
          <div class="tr-note">🧠 ${{gk.tr_takeaway || ""}}</div>
        </div>
      ` : "";

      const exprHtml = (data.expressions || []).map(ex => `
        <div class="expr-item">
          <div class="expr-top">
            <span class="phrase">${{ex.phrase || ""}}</span>
            <span class="expr-type">${{ex.type || "Expression"}}</span>
          </div>
          <div class="tr-meaning">${{ex.meaning_tr || ""}}</div>
          <div class="meaning-en">${{ex.meaning_en || ""}}</div>
          <div class="example">"${{ex.in_context || ""}}"</div>
        </div>
      `).join("");

      app.innerHTML = `
        <div class="meta-row">
          <span>${{entry.date}}</span>
          <span class="read-pill">⏱ ${{data.read_time || "4 min read"}}</span>
        </div>
        <h1>${{data.headline || "Daily Briefing"}}</h1>

        <h2>World & Regional News</h2>
        ${{worldHtml}}

        <h2>Science, Tech & Ideas</h2>
        ${{techHtml}}
        ${{gkHtml}}

        <h2>Phrases & Collocations in Context</h2>
        <div class="card">${{exprHtml}}</div>
      `;
    }}

    select.addEventListener("change", (e) => render(Number(e.target.value)));
    render(0);
  </script>
</body>
</html>"""


def main():
    tr_tz = timezone(timedelta(hours=3))
    today_str = datetime.now(tr_tz).strftime("%Y-%m-%d")

    raw_news = fetch_news()
    briefing = generate_briefing(raw_news)

    archive_file = "archive.json"
    if os.path.exists(archive_file):
        with open(archive_file, "r", encoding="utf-8") as f:
            archive = json.load(f)
    else:
        archive = []

    archive = [item for item in archive if item.get("date") != today_str]
    archive.insert(0, {"date": today_str, "content": briefing})
    archive = archive[:60]

    with open(archive_file, "w", encoding="utf-8") as f:
        json.dump(archive, f, ensure_ascii=False, indent=2)

    html_output = render_html(archive)
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html_output)

    print(f"Bulten olusturuldu: {today_str}")


if __name__ == "__main__":
    main()
