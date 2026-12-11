import os
import json
import time
from datetime import datetime, timezone, timedelta
import feedparser
from google import genai
from google.genai import types

RSS_SOURCES = [
    # 1. Güncel ve Siyaset Haberleri
    {"category": "politics", "origin": "Türkiye", "source": "Hürriyet", "url": "https://www.hurriyet.com.tr/rss/gundem"},
    {"category": "politics", "origin": "Türkiye", "source": "Sözcü", "url": "https://www.sozcu.com.tr/feeds-rss-category-gundem"},
    {"category": "politics", "origin": "ABD", "source": "Politico", "url": "https://rss.politico.com/politics-news.xml"},
    {"category": "politics", "origin": "Avrupa", "source": "Politico Europe", "url": "https://www.politico.eu/feed/"},
    {"category": "politics", "origin": "Küresel", "source": "BBC News", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"},
    {"category": "politics", "origin": "Rusya", "source": "The Moscow Times", "url": "https://www.themoscowtimes.com/rss/news"},
    {"category": "politics", "origin": "Çin & Asya", "source": "South China Morning Post (SCMP)", "url": "https://www.scmp.com/rss/91/feed"},

    # 2. Köşe Yazıları ve Yorumlar
    {"category": "opinion", "origin": "Türkiye", "source": "Sözcü", "url": "https://www.sozcu.com.tr/feeds-rss-category-yazar"},
    {"category": "opinion", "origin": "ABD", "source": "The New York Times", "url": "https://rss.nytimes.com/services/xml/rss/nyt/Opinion.xml"},
    {"category": "opinion", "origin": "Birleşik Krallık", "source": "The Guardian", "url": "https://www.theguardian.com/uk/commentisfree/rss"},
    {"category": "opinion", "origin": "Birleşik Krallık", "source": "The Times", "url": "https://www.thetimes.com/feeds/rss/comment"},

    # 3. Ekonomi ve Finans
    {"category": "economy", "origin": "Türkiye", "source": "Hürriyet", "url": "https://www.hurriyet.com.tr/rss/ekonomi"},
    {"category": "economy", "origin": "Türkiye", "source": "Sözcü", "url": "https://www.sozcu.com.tr/feeds-rss-category-ekonomi"},
    {"category": "economy", "origin": "Çin", "source": "Caixin Global", "url": "https://www.caixinglobal.com/rss/news.xml"},
    {"category": "economy", "origin": "Asya-Pasifik", "source": "The Straits Times", "url": "https://www.straitstimes.com/news/business/rss.xml"},
    {"category": "economy", "origin": "Avrupa", "source": "Politico Europe", "url": "https://www.politico.eu/section/economy/feed/"},
    {"category": "economy", "origin": "Küresel", "source": "BBC News", "url": "https://feeds.bbci.co.uk/news/business/rss.xml"},

    # 4. Spor
    {"category": "sports", "origin": "Türkiye", "source": "Hürriyet", "url": "https://www.hurriyet.com.tr/rss/spor"},
    {"category": "sports", "origin": "Türkiye", "source": "Sözcü", "url": "https://www.sozcu.com.tr/feeds-rss-category-spor"},
    {"category": "sports", "origin": "Küresel", "source": "BBC News", "url": "https://feeds.bbci.co.uk/sport/rss.xml"},
    {"category": "sports", "origin": "Birleşik Krallık", "source": "The Guardian", "url": "https://www.theguardian.com/uk/sport/rss"},

    # 5. Kültür, Sanat ve Yaşam
    {"category": "culture", "origin": "Türkiye", "source": "Hürriyet", "url": "https://www.hurriyet.com.tr/rss/magazin"},
    {"category": "culture", "origin": "Türkiye", "source": "Sözcü", "url": "https://www.sozcu.com.tr/feeds-rss-category-kultur-sanat"},
    {"category": "culture", "origin": "Türkiye", "source": "Sözcü", "url": "https://www.sozcu.com.tr/feeds-rss-category-yasam"},
    {"category": "culture", "origin": "Birleşik Krallık", "source": "The Guardian", "url": "https://www.theguardian.com/uk/culture/rss"},
    {"category": "culture", "origin": "ABD", "source": "The New York Times", "url": "https://rss.nytimes.com/services/xml/rss/nyt/Arts.xml"},
    {"category": "culture", "origin": "Asya-Pasifik", "source": "The Straits Times", "url": "https://www.straitstimes.com/news/life/rss.xml"},
    {"category": "culture", "origin": "Çin & Asya", "source": "South China Morning Post (SCMP)", "url": "https://www.scmp.com/rss/322262/feed"},
]


def fetch_news() -> str:
    blocks = []
    headers = {"User-Agent": "Mozilla/5.0 (compatible; DailyBriefBot/1.0)"}
    for item in RSS_SOURCES:
        url = item["url"]
        source_name = item["source"]
        category = item["category"]
        origin = item["origin"]
        try:
            feed = feedparser.parse(url, request_headers=headers)
            entries_text = []
            for entry in feed.entries[:3]:
                title = entry.get("title", "").strip()
                summary = entry.get("summary", entry.get("description", "")).strip()
                clean_summary = " ".join(summary.split())[:420]
                if title:
                    entries_text.append(f"  * Title: {title} | Summary: {clean_summary}")
            if entries_text:
                blocks.append(
                    f"[Category: {category} | Region: {origin} | Newspaper: {source_name}]\n"
                    + "\n".join(entries_text)
                )
        except Exception as e:
            print(f"RSS atlandi ({source_name} - {url}): {e}")
    return "\n\n".join(blocks) if blocks else "Turkish and global daily newspaper updates."


def generate_briefing(raw_news: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    client = genai.Client(api_key=api_key) if api_key else genai.Client()

    prompt = f"""
You are a senior newspaper editor curating a comprehensive daily morning edition combining Turkish newspapers (Hürriyet, Sözcü) and international newspapers (The New York Times, Politico, Politico Europe, The Guardian, The Times, BBC News, The Moscow Times, South China Morning Post (SCMP), Caixin Global, The Straits Times) for a Turkish university student (CEFR B1-B2 English).

Organize the raw RSS feeds strictly into the 5 newspaper categories below. Every category MUST include a balanced mix of Turkish items (written in clear, detailed Turkish) and international items (written in detailed B1-B2 English with a short Turkish context note).

Return ONLY valid JSON matching this exact schema:
{{
  "headline": "Günün Manşeti / Today's Front Page Headline",
  "read_time": "5 min read",
  "sections": {{
    "politics": [
      {{
        "origin": "Türkiye / ABD / Avrupa / Küresel / Rusya / Çin & Asya",
        "source": "Exact newspaper name (e.g., Hürriyet, Sözcü, Politico, Politico Europe, BBC News, The Moscow Times, South China Morning Post (SCMP))",
        "lang": "tr or en",
        "title": "Headline in the item's language",
        "summary": "4-5 detailed sentences explaining the news, background, and significance.",
        "tr_note": "If lang is 'en', 1-2 short sentences in Turkish giving context. If lang is 'tr', leave empty string ''."
      }}
    ],
    "opinion": [
      {{
        "origin": "Türkiye / ABD / Birleşik Krallık",
        "source": "Exact newspaper name (Sözcü, The New York Times, The Guardian, The Times)",
        "lang": "tr or en",
        "title": "Column or essay title",
        "summary": "4-5 detailed sentences summarizing the author's main argument and analysis.",
        "tr_note": "If lang is 'en', 1-2 short sentences in Turkish. If lang is 'tr', ''."
      }}
    ],
    "economy": [
      {{
        "origin": "Türkiye / Çin / Asya-Pasifik / Avrupa / Küresel",
        "source": "Exact newspaper name (Hürriyet, Sözcü, Caixin Global, The Straits Times, Politico Europe, BBC News)",
        "lang": "tr or en",
        "title": "Economy & finance headline",
        "summary": "4-5 detailed sentences covering market data, business news, or economic impact.",
        "tr_note": "If lang is 'en', 1-2 short sentences in Turkish. If lang is 'tr', ''."
      }}
    ],
    "sports": [
      {{
        "origin": "Türkiye / Küresel / Birleşik Krallık",
        "source": "Exact newspaper name (Hürriyet, Sözcü, BBC News, The Guardian)",
        "lang": "tr or en",
        "title": "Sports headline",
        "summary": "4-5 detailed sentences covering match results, transfer news, or athlete updates.",
        "tr_note": "If lang is 'en', 1-2 short sentences in Turkish. If lang is 'tr', ''."
      }}
    ],
    "culture": [
      {{
        "origin": "Türkiye / Birleşik Krallık / ABD / Asya-Pasifik / Çin & Asya",
        "source": "Exact newspaper name (Hürriyet, Sözcü, The Guardian, The New York Times, The Straits Times, South China Morning Post (SCMP))",
        "lang": "tr or en",
        "title": "Culture, arts, or lifestyle headline",
        "summary": "4-5 detailed sentences covering cinema, music, arts, health, or lifestyle.",
        "tr_note": "If lang is 'en', 1-2 short sentences in Turkish. If lang is 'tr', ''."
      }}
    ]
  }},
  "expressions": [
    {{
      "phrase": "Natural phrasal verb, collocation, or everyday expression used in the English items above",
      "type": "Phrasal Verb / Collocation / Idiom",
      "meaning_en": "Clear B1-B2 English definition",
      "meaning_tr": "Natural Turkish equivalent",
      "in_context": "Natural example sentence"
    }}
  ]
}}

Rules:
- Put 4-5 items in 'politics' (covering Türkiye, US/Europe, Russia, and China/Asia).
- Put 3 items in 'opinion' (combining Sözcü columnists with NYT, The Guardian, or The Times).
- Put 3-4 items in 'economy' (combining Türkiye with Caixin Global, The Straits Times, Politico Europe, or BBC News).
- Put 3 items in 'sports' (combining Hürriyet/Sözcü with BBC News or The Guardian).
- Put 3-4 items in 'culture' (combining Hürriyet/Sözcü with The Guardian, NYT, The Straits Times, or SCMP).
- Include 7 useful English expressions (phrasal verbs, collocations, idioms) extracted from the English items.
- Always state the exact newspaper name in 'source'.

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
            if isinstance(data, dict) and data.get("sections"):
                return data
        except Exception as e:
            wait = min(attempt * 5, 25)
            print(f"Deneme {attempt}/6 basarisiz: {e} -> {wait}s bekleniyor...")
            time.sleep(wait)

    return {
        "headline": "Günlük Gazete — Sunucu Yoğunluğu (Yedek Baskı)",
        "read_time": "2 min read",
        "sections": {
            "politics": [
                {
                    "origin": "Sistem",
                    "source": "Günlük Gazete",
                    "lang": "tr",
                    "title": "Model tarafında anlık yoğunluk yaşandı",
                    "summary": "Yapay zeka servisi bu çalıştırmada geçici yoğunluk nedeniyle yanıt veremedi. Birkaç dakika sonra GitHub Actions üzerinden tekrar çalıştırdığında seçtiğin 11 gazetenin güncel baskısı hazırlanacaktır.",
                    "tr_note": ""
                }
            ],
            "opinion": [],
            "economy": [],
            "sports": [],
            "culture": []
        },
        "expressions": [
            {
                "phrase": "shed light on",
                "type": "Collocation",
                "meaning_en": "to clarify or explain something",
                "meaning_tr": "aydınlatmak, ışık tutmak",
                "in_context": "Analysts shed light on the recent market shift."
            }
        ]
    }


def render_html(archive: list) -> str:
    archive_json = json.dumps(archive, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="theme-color" content="#0d0d0d" />
  <title>Günlük Gazete — TR & Dünya</title>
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
    html {{ scroll-behavior: smooth; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.68;
      padding: 16px 16px 72px;
      max-width: 720px;
      margin: 0 auto;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--border);
      padding-bottom: 12px;
      margin-bottom: 12px;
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
    .nav-bar {{
      display: flex;
      gap: 8px;
      overflow-x: auto;
      padding: 6px 0 14px;
      margin-bottom: 14px;
      border-bottom: 1px solid var(--border);
      scrollbar-width: none;
    }}
    .nav-bar::-webkit-scrollbar {{ display: none; }}
    .nav-pill {{
      white-space: nowrap;
      text-decoration: none;
      background: var(--card);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 6px 11px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
    }}
    .nav-pill:hover {{ border-color: var(--accent); color: var(--accent); }}
    .meta-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;
      font-size: 0.78rem;
      color: var(--muted);
    }}
    .read-pill {{
      background: #222;
      border: 1px solid var(--border);
      color: var(--text);
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.75rem;
    }}
    h1 {{ font-size: 1.45rem; margin-bottom: 14px; line-height: 1.3; }}
    .category-header {{
      margin: 30px 0 12px;
      padding-bottom: 8px;
      border-bottom: 1px solid var(--border);
      scroll-margin-top: 16px;
    }}
    .category-header h2 {{
      font-size: 0.92rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--accent);
    }}
    .category-sub {{
      font-size: 0.78rem;
      color: var(--muted);
      margin-top: 2px;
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
      gap: 7px;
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
      font-size: 0.76rem;
      color: #ffffff;
      background: #242424;
      border: 1px solid #333333;
      padding: 2px 9px;
      border-radius: 6px;
      font-weight: 700;
    }}
    .lang-tag {{
      font-size: 0.7rem;
      color: var(--muted);
      border: 1px solid var(--border);
      padding: 2px 6px;
      border-radius: 6px;
    }}
    .card h3 {{ font-size: 1.05rem; margin-bottom: 8px; line-height: 1.36; }}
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
    <div class="brand">GÜNLÜK<span>GAZETE</span></div>
    <select id="dateSelect"></select>
  </header>

  <nav class="nav-bar">
    <a class="nav-pill" href="#sec-politics">1. Güncel & Siyaset</a>
    <a class="nav-pill" href="#sec-opinion">2. Köşe Yazıları</a>
    <a class="nav-pill" href="#sec-economy">3. Ekonomi & Finans</a>
    <a class="nav-pill" href="#sec-sports">4. Spor</a>
    <a class="nav-pill" href="#sec-culture">5. Kültür, Sanat & Yaşam</a>
    <a class="nav-pill" href="#sec-phrases">İngilizce Kalıplar</a>
  </nav>

  <main id="app"></main>

  <script>
    const ARCHIVE = {archive_json};
    const select = document.getElementById("dateSelect");
    const app = document.getElementById("app");

    ARCHIVE.forEach((entry, idx) => {{
      const opt = document.createElement("option");
      opt.value = idx;
      opt.textContent = entry.date + (idx === 0 ? " (Bugün)" : "");
      select.appendChild(opt);
    }});

    function renderCards(items) {{
      if (!items || !items.length) {{
        return '<div class="card"><p style="color:var(--muted);">Bu kategori için bugün içerik bulunamadı.</p></div>';
      }}
      return items.map(item => `
        <div class="card">
          <div class="tags">
            <span class="badge">${{item.origin || "Gündem"}}</span>
            <span class="source-tag">📰 ${{item.source || "Gazete"}}</span>
            <span class="lang-tag">${{(item.lang || "tr").toUpperCase()}}</span>
          </div>
          <h3>${{item.title || ""}}</h3>
          <p>${{item.summary || ""}}</p>
          ${{item.tr_note ? `<div class="tr-note">💡 ${{item.tr_note}}</div>` : ""}}
        </div>
      `).join("");
    }}

    function render(index) {{
      const entry = ARCHIVE[index];
      if (!entry) return;
      const data = entry.content || {{}};
      const sec = data.sections || {{}};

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
          <span>${{entry.date}} • Son 7 Gün Arşivi</span>
          <span class="read-pill">⏱ ${{data.read_time || "5 min read"}}</span>
        </div>
        <h1>${{data.headline || "Günlük Gazete"}}</h1>

        <div class="category-header" id="sec-politics">
          <h2>1. Güncel ve Siyaset Haberleri</h2>
          <div class="category-sub">Hürriyet • Sözcü • Politico & Politico Europe • BBC News • The Moscow Times • SCMP</div>
        </div>
        ${{renderCards(sec.politics)}}

        <div class="category-header" id="sec-opinion">
          <h2>2. Köşe Yazıları ve Yorumlar</h2>
          <div class="category-sub">Sözcü • The New York Times • The Guardian • The Times</div>
        </div>
        ${{renderCards(sec.opinion)}}

        <div class="category-header" id="sec-economy">
          <h2>3. Ekonomi ve Finans</h2>
          <div class="category-sub">Hürriyet • Sözcü • Caixin Global • The Straits Times • Politico Europe • BBC News</div>
        </div>
        ${{renderCards(sec.economy)}}

        <div class="category-header" id="sec-sports">
          <h2>4. Spor</h2>
          <div class="category-sub">Hürriyet • Sözcü • BBC News • The Guardian</div>
        </div>
        ${{renderCards(sec.sports)}}

        <div class="category-header" id="sec-culture">
          <h2>5. Kültür, Sanat ve Yaşam</h2>
          <div class="category-sub">Hürriyet • Sözcü • The Guardian • The New York Times • The Straits Times • SCMP</div>
        </div>
        ${{renderCards(sec.culture)}}

        <div class="category-header" id="sec-phrases">
          <h2>Phrases & Collocations (İngilizce Kalıplar)</h2>
          <div class="category-sub">Bugünkü İngilizce haber ve köşe yazılarından seçilen doğal ifadeler</div>
        </div>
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

    # Bugünü güncelle ve yalnızca son 7 günü sakla
    archive = [item for item in archive if item.get("date") != today_str]
    archive.insert(0, {"date": today_str, "content": briefing})
    archive = archive[:7]

    with open(archive_file, "w", encoding="utf-8") as f:
        json.dump(archive, f, ensure_ascii=False, indent=2)

    html_output = render_html(archive)
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html_output)

    print(f"Gunluk gazete olusturuldu (Son 7 gun arsivi): {today_str}")


if __name__ == "__main__":
    main()
