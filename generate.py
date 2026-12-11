import os
import json
import time
from datetime import datetime, timezone, timedelta
import feedparser
from google import genai
from google.genai import types

RSS_FEEDS = {
    "Global & US": [
        "https://feeds.bbci.co.uk/news/world/rss.xml",
        "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml",
    ],
    "UK & Economy": [
        "https://feeds.bbci.co.uk/news/uk/rss.xml",
        "https://feeds.bbci.co.uk/news/business/rss.xml",
    ],
    "Europe": [
        "https://rss.dw.com/rdf/rss-en-eu",
        "https://www.france24.com/en/europe/rss",
    ],
    "Asia": [
        "https://feeds.bbci.co.uk/news/world/asia/rss.xml",
        "https://rss.dw.com/rdf/rss-en-asia",
    ],
    "Tech & Science": [
        "https://feeds.bbci.co.uk/news/technology/rss.xml",
        "https://feeds.arstechnica.com/arstechnica/index",
        "https://www.technologyreview.com/feed/",
    ],
    "General Knowledge & Ideas": [
        "https://aeon.co/feed.rss",
        "https://www.smithsonianmag.com/rss/latest_articles/",
        "https://www.quantamagazine.org/feed/",
    ],
}


def fetch_news() -> str:
    collected = []
    for category, urls in RSS_FEEDS.items():
        items = []
        for url in urls:
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries[:3]:
                    title = entry.get("title", "").strip()
                    summary = entry.get("summary", entry.get("description", "")).strip()
                    clean_summary = " ".join(summary.split())[:300]
                    if title:
                        items.append(f"- {title}: {clean_summary}")
            except Exception as e:
                print(f"RSS atlandi ({url}): {e}")
        if items:
            collected.append(f"### {category}\n" + "\n".join(items[:5]))
    return "\n\n".join(collected) if collected else "Global technology and science updates."


def generate_briefing(raw_news: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    client = genai.Client(api_key=api_key) if api_key else genai.Client()

    prompt = f"""
Create a daily English learning & world briefing for a CEFR B1-B2 learner based on these RSS items.
Return ONLY valid JSON matching this schema:
{{
  "headline": "Catchy title for today's briefing",
  "world_news": [
    {{
      "region": "US / UK / Europe / Asia / Tech",
      "title": "Clear English headline",
      "summary": "3-4 sentences in clear B1-B2 English.",
      "tr_note": "1 short context note in Turkish."
    }}
  ],
  "did_you_know": {{
    "topic": "Interesting science, history, or idea topic",
    "story": "4-5 sentences in clear B1-B2 English.",
    "tr_takeaway": "1-2 sentences summary in Turkish."
  }},
  "vocabulary": [
    {{
      "word": "Useful English word or phrase from text",
      "pronunciation": "/phonetic/",
      "meaning_en": "Short English definition",
      "meaning_tr": "Turkish meaning",
      "example": "Short example sentence"
    }}
  ]
}}

Include 5 items in world_news and 7 items in vocabulary.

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
                    temperature=0.3,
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
        "headline": "Daily Briefing - Temporary Model Busy",
        "world_news": [
            {
                "region": "Tech",
                "title": "Model service was busy during this run",
                "summary": "The AI model experienced temporary high demand. Run the workflow again in a few minutes to fetch today's full briefing.",
                "tr_note": "Sunucu yoğunluğu nedeniyle bu çalıştırmada yedek sayfa üretildi; birkaç dakika sonra tekrar çalıştırabilirsin."
            }
        ],
        "did_you_know": {
            "topic": "Spaced Repetition",
            "story": "Reviewing new vocabulary right before it is forgotten strengthens long-term memory far more effectively than cramming all at once.",
            "tr_takeaway": "Yeni kelimeleri aralıklı tekrar etmek kalıcı hafızayı güçlendirir."
        },
        "vocabulary": [
            {
                "word": "demand",
                "pronunciation": "/dɪˈmɑːnd/",
                "meaning_en": "strong request or need for something",
                "meaning_tr": "talep",
                "example": "High demand can slow down online services."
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
      line-height: 1.65;
      padding: 20px 16px 64px;
      max-width: 680px;
      margin: 0 auto;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--border);
      padding-bottom: 14px;
      margin-bottom: 20px;
      gap: 10px;
    }}
    .brand {{ font-weight: 800; font-size: 1.15rem; }}
    .brand span {{ color: var(--accent); }}
    select {{
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 8px 10px;
      border-radius: 10px;
      font-size: 0.85rem;
    }}
    h1 {{ font-size: 1.45rem; margin-bottom: 18px; line-height: 1.3; }}
    h2 {{
      font-size: 0.82rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent);
      margin: 28px 0 12px;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px;
      margin-bottom: 14px;
    }}
    .badge {{
      display: inline-block;
      background: rgba(255, 107, 0, 0.15);
      color: var(--accent);
      font-size: 0.72rem;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 6px;
      margin-bottom: 8px;
      text-transform: uppercase;
    }}
    .card h3 {{ font-size: 1.05rem; margin-bottom: 8px; }}
    .card p {{ font-size: 0.95rem; color: #e5e5e5; }}
    .tr-note {{
      margin-top: 10px;
      padding-top: 10px;
      border-top: 1px dashed var(--border);
      font-size: 0.85rem;
      color: var(--muted);
    }}
    .vocab-item {{
      border-bottom: 1px solid var(--border);
      padding: 13px 0;
    }}
    .vocab-item:last-child {{ border-bottom: none; padding-bottom: 0; }}
    .vocab-top {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
    }}
    .word-group {{ display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }}
    .word {{ font-weight: 700; color: var(--accent); font-size: 1.02rem; }}
    .phonetic {{ font-size: 0.8rem; color: var(--muted); }}
    .tr-word {{ font-size: 0.85rem; color: #fff; font-weight: 600; }}
    .meaning {{ font-size: 0.88rem; color: var(--muted); margin-top: 4px; }}
    .example {{ font-size: 0.86rem; font-style: italic; color: #d4d4d4; margin-top: 5px; }}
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

    function render(index) {{
      const item = ARCHIVE[index];
      if (!item) return;
      const data = item.content;

      const newsHtml = (data.world_news || []).map(n => `
        <div class="card">
          <span class="badge">${{n.region || "World"}}</span>
          <h3>${{n.title || ""}}</h3>
          <p>${{n.summary || ""}}</p>
          <div class="tr-note">💡 ${{n.tr_note || ""}}</div>
        </div>
      `).join("");

      const dyk = data.did_you_know || {{}};
      const dykHtml = `
        <div class="card" style="border-color: rgba(255,107,0,0.45);">
          <span class="badge">Did You Know?</span>
          <h3>${{dyk.topic || ""}}</h3>
          <p>${{dyk.story || ""}}</p>
          <div class="tr-note">🧠 ${{dyk.tr_takeaway || ""}}</div>
        </div>
      `;

      const vocabHtml = (data.vocabulary || []).map(v => `
        <div class="vocab-item">
          <div class="vocab-top">
            <div class="word-group">
              <span class="word">${{v.word || ""}}</span>
              <span class="phonetic">${{v.pronunciation || ""}}</span>
            </div>
            <span class="tr-word">${{v.meaning_tr || ""}}</span>
          </div>
          <div class="meaning">${{v.meaning_en || ""}}</div>
          <div class="example">"${{v.example || ""}}"</div>
        </div>
      `).join("");

      app.innerHTML = `
        <h1>${{data.headline || "Daily Briefing"}}</h1>
        <h2>World & Tech Briefing</h2>
        ${{newsHtml}}
        <h2>General Knowledge</h2>
        ${{dykHtml}}
        <h2>Vocabulary Box</h2>
        <div class="card">${{vocabHtml}}</div>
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
