# 🔍 SEO Analyzer Pro

**Comprehensive SEO analysis tool — Free, Open Source, Bilingual (Arabic / English)**

Supports WordPress, custom-coded sites, and any website regardless of size.

---

## ✨ Features

| Feature | Details |
|---------|---------|
| 🕷️ Smart Crawler | Reads sitemap.xml first, then follows links — crawls ALL pages |
| 🖼️ Image Analysis | Alt text checker + Googlebot accessibility test per image |
| 📝 Content Analysis | Keywords, word count, title lengths, keyword treemap |
| ⚙️ Technical SEO | robots.txt, sitemap, canonical, OG, schema, viewport, hreflang |
| 🏆 Competitor Compare | Paste competitor URLs → automatic comparison |
| 📥 Export | CSV, Excel, and Text Report |
| 🌐 Bilingual | Full Arabic (RTL) and English support |
| 🆓 100% Free | No API keys required |

---

## 🚀 Quick Start (Local)

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/seo-analyzer.git
cd seo-analyzer

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
streamlit run app.py
```

Open http://localhost:8501 in your browser.

---

## ☁️ Deploy on Streamlit Cloud (Free)

1. Push this folder to a **GitHub repository**
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Click **New app**
4. Select your repo → `app.py` → **Deploy**

That's it! Your tool is live with a public URL.

---

## 📁 Project Structure

```
seo-analyzer/
├── app.py                  ← Main dashboard
├── requirements.txt
├── .streamlit/
│   └── config.toml         ← Dark theme config
└── modules/
    ├── __init__.py
    ├── crawler.py           ← Smart web crawler
    ├── seo_analyzer.py      ← Per-page SEO analysis
    └── translations.py      ← Arabic / English strings
```

---

## 📊 SEO Score Breakdown

| Check | Points |
|-------|--------|
| Title tag (50-60 chars) | 20 pts |
| Meta description (120-160 chars) | 15 pts |
| H1 tag | 10 pts |
| Content length (300+ words) | 10 pts |
| Image alt texts | 10 pts |
| Canonical tag | 5 pts |
| Open Graph tags | 5 pts |
| Schema markup | 5 pts |
| Viewport meta | 5 pts |
| noindex penalty | -25 pts |

---

## 🤝 Contributing

PRs welcome! Open an issue for bugs or feature requests.

---

**Made with ❤️ — Free for everyone**
