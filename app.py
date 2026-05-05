"""
SEO Analyzer Pro — Streamlit Dashboard
Bilingual (Arabic / English) | Free tools only | WordPress + Custom sites
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import io
import requests
from bs4 import BeautifulSoup

from crawler import WebCrawler
from seo_analyzer import SEOAnalyzer
from translations import T

# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SEO Analyzer Pro",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  /* Score badge */
  .score-badge {
    display: inline-block;
    padding: 6px 18px;
    border-radius: 20px;
    font-size: 1.4rem;
    font-weight: 700;
    color: #fff;
  }
  .score-high  { background: #27ae60; }
  .score-mid   { background: #f39c12; }
  .score-low   { background: #e74c3c; }

  /* Metric cards */
  div[data-testid="stMetric"] {
    background: #1e1e2e;
    border-radius: 12px;
    padding: 12px 16px;
    border-left: 4px solid #667eea;
  }

  /* Sidebar */
  [data-testid="stSidebar"] { background: #12121f; }
  [data-testid="stSidebar"] * { color: #e0e0e0; }

  /* Tables */
  .dataframe thead tr th { background: #1e1e2e !important; }

  /* RTL support */
  .rtl { direction: rtl; text-align: right; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def score_html(score):
    cls = "score-high" if score >= 70 else ("score-mid" if score >= 40 else "score-low")
    return f'<span class="score-badge {cls}">{score:.0f} / 100</span>'

def score_color(score):
    if score >= 70: return "#27ae60"
    if score >= 40: return "#f39c12"
    return "#e74c3c"

def analyze_site(url, max_pages, check_images, check_googlebot, t):
    crawler = WebCrawler(url, max_pages=max_pages, delay=0.3)
    analyzer = SEOAnalyzer()
    pages = []

    progress = st.progress(0)
    status = st.empty()

    for i, page_data in enumerate(crawler.crawl()):
        frac = min((i + 1) / max(max_pages, 1), 1.0)
        progress.progress(frac)
        status.markdown(f"**{t('analyzing_page')} {i+1}:** `{page_data['url'][:70]}`")
        result = analyzer.analyze(page_data, check_images, check_googlebot)
        pages.append(result)

    progress.progress(1.0)
    status.markdown(f"✅ {t('done')} — {len(pages)} pages analyzed")
    return pages, crawler


def quick_analyze(url, t):
    """Single-page lightweight analysis for competitor tab."""
    try:
        r = requests.get(url, timeout=12,
                         headers={'User-Agent': 'Mozilla/5.0 SEO-Analyzer'})
        soup = BeautifulSoup(r.content, 'html.parser')
        analyzer = SEOAnalyzer()
        page_data = {'url': url, 'html': r.text, 'soup': soup,
                     'status_code': r.status_code, 'has_robots_txt': False,
                     'has_sitemap': False, 'sitemap_count': 0}
        return analyzer.analyze(page_data, check_images=False, check_googlebot=False)
    except Exception as e:
        return {'url': url, 'seo_score': 0, 'error': str(e)}


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────

def render_sidebar():
    with st.sidebar:
        st.markdown("## 🔍 SEO Analyzer Pro")
        lang = st.selectbox("🌐 Language / اللغة", ["العربية", "English"])
        t = T(lang)
        st.markdown("---")
        st.markdown(f"### {t('settings')}")
        max_pages       = st.slider(t('max_pages'), 5, 500, 50, 5)
        check_images    = st.checkbox(t('check_images'), value=True)
        check_googlebot = st.checkbox(t('check_googlebot'), value=True)
        st.markdown("---")
        competitor_raw  = st.text_area(t('competitors'),
                                       placeholder="https://competitor1.com\nhttps://competitor2.com",
                                       height=100)
        competitors = [u.strip() for u in competitor_raw.splitlines() if u.strip()]
        st.markdown("---")
        st.caption("Free & Open Source 🆓")
    return t, max_pages, check_images, check_googlebot, competitors


# ─────────────────────────────────────────────────────────────────────────────
# Tab: Overview
# ─────────────────────────────────────────────────────────────────────────────

def tab_overview(pages, t, rtl):
    df = pd.DataFrame(pages)
    avg_score = df['seo_score'].mean() if 'seo_score' in df else 0

    # Top KPIs
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric(t('total_pages'),    len(pages))
    k2.metric(t('avg_score'),      f"{avg_score:.0f}/100")
    k3.metric(t('critical_issues'), sum(p.get('critical_issues', 0) for p in pages))
    k4.metric(t('missing_alt'),    sum(p.get('images_missing_alt', 0) for p in pages))
    cms = "WordPress ✅" if any(p.get('is_wordpress') for p in pages) else t('custom_site')
    k5.metric(t('cms_type'), cms)

    st.markdown("---")

    col1, col2 = st.columns(2)

    # Score distribution
    with col1:
        if 'seo_score' in df.columns:
            fig = px.histogram(
                df, x='seo_score', nbins=10,
                title=t('score_distribution'),
                color_discrete_sequence=['#667eea'],
                labels={'seo_score': t('seo_score'), 'count': t('pages_count')}
            )
            fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                              font_color='#e0e0e0')
            st.plotly_chart(fig, use_container_width=True)

    # Issues bar chart
    with col2:
        issues = {
            t('missing_title'):  sum(1 for p in pages if not p.get('has_title')),
            t('missing_meta'):   sum(1 for p in pages if not p.get('has_meta_desc')),
            t('missing_h1'):     sum(1 for p in pages if not p.get('has_h1')),
            t('missing_alt'):    sum(1 for p in pages if p.get('images_missing_alt', 0) > 0),
            t('no_canonical'):   sum(1 for p in pages if not p.get('has_canonical')),
        }
        fig2 = px.bar(
            x=list(issues.values()), y=list(issues.keys()), orientation='h',
            title=t('issues_overview'), color_discrete_sequence=['#e74c3c'],
        )
        fig2.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                           font_color='#e0e0e0')
        st.plotly_chart(fig2, use_container_width=True)

    # Pages table
    st.markdown(f"### 📋 {t('all_pages')}")
    cols_wanted = ['url', 'seo_score', 'title_length', 'meta_desc_length',
                   'has_h1', 'images_count', 'images_missing_alt',
                   'word_count', 'status_code', 'is_wordpress']
    avail = [c for c in cols_wanted if c in df.columns]
    if avail:
        st.dataframe(
            df[avail].sort_values('seo_score', ascending=True),
            use_container_width=True, height=420
        )

    # Page inspector
    st.markdown(f"### 🔎 {t('page_inspector')}")
    page_urls = [p['url'] for p in pages]
    sel_url = st.selectbox(t('select_page'), page_urls)
    sel_page = next((p for p in pages if p['url'] == sel_url), None)
    if sel_page:
        _render_page_card(sel_page, t)


def _render_page_card(p, t):
    score = p.get('seo_score', 0)
    st.markdown(f"**{t('seo_score')}:** {score_html(score)}", unsafe_allow_html=True)

    items = [
        (t('has_title'),     p.get('has_title'),     f"'{p.get('title', '')}' ({p.get('title_length', 0)} chars)"),
        (t('has_canonical'), p.get('has_canonical'),  p.get('canonical_url', '—')),
        ("Open Graph",       p.get('has_og'),         ""),
        ("Schema Markup",    p.get('has_schema'),     ""),
        (t('has_viewport'),  p.get('has_viewport'),   ""),
        ("Twitter Card",     p.get('has_twitter_card'), ""),
    ]

    c1, c2 = st.columns(2)
    for i, (label, ok, detail) in enumerate(items):
        col = c1 if i % 2 == 0 else c2
        icon = "✅" if ok else "❌"
        with col:
            st.markdown(f"{icon} **{label}** {detail}")

    if p.get('is_noindex'):
        st.error(t('noindex_warning'))

    if p.get('keywords'):
        top_kw = sorted(p['keywords'].items(), key=lambda x: x[1], reverse=True)[:10]
        kw_df = pd.DataFrame(top_kw, columns=[t('keyword'), t('frequency')])
        st.markdown(f"**{t('top_keywords')}**")
        st.dataframe(kw_df, use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────────────────────────
# Tab: Images
# ─────────────────────────────────────────────────────────────────────────────

def tab_images(pages, t):
    st.markdown(f"### 🖼️ {t('image_analysis')}")

    all_imgs = []
    for p in pages:
        for img in p.get('images', []):
            all_imgs.append(img)

    if not all_imgs:
        st.info(t('no_images'))
        return

    img_df = pd.DataFrame(all_imgs)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(t('total_images'),     len(all_imgs))
    k2.metric(t('missing_alt'),      sum(1 for i in all_imgs if not i.get('has_alt')))
    k3.metric(t('googlebot_blocked'), sum(1 for i in all_imgs if i.get('googlebot_blocked')))
    k4.metric("WebP",                sum(1 for i in all_imgs if i.get('is_webp')))

    # Filter
    opts = [t('all'), t('missing_alt_only'), t('googlebot_blocked_only'), t('lazy_load_only')]
    filt = st.selectbox(t('filter'), opts)

    disp = img_df.copy()
    if filt == t('missing_alt_only') and 'has_alt' in disp.columns:
        disp = disp[~disp['has_alt']]
    elif filt == t('googlebot_blocked_only') and 'googlebot_blocked' in disp.columns:
        disp = disp[disp['googlebot_blocked'] == True]
    elif filt == t('lazy_load_only') and 'has_lazy_load' in disp.columns:
        disp = disp[disp['has_lazy_load'] == True]

    show_cols = [c for c in ['src', 'alt', 'has_alt', 'is_webp',
                              'has_lazy_load', 'googlebot_blocked',
                              'status_code', 'page_url'] if c in disp.columns]
    st.dataframe(disp[show_cols], use_container_width=True, height=450)

    # Alt text donut
    col1, col2 = st.columns(2)
    with col1:
        has_alt = sum(1 for i in all_imgs if i.get('has_alt'))
        no_alt  = len(all_imgs) - has_alt
        fig = go.Figure(go.Pie(
            labels=['Has Alt ✅', 'Missing Alt ❌'],
            values=[has_alt, no_alt],
            hole=0.5,
            marker_colors=['#27ae60', '#e74c3c']
        ))
        fig.update_layout(title="Alt Text Coverage",
                          plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                          font_color='#e0e0e0')
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        webp  = sum(1 for i in all_imgs if i.get('is_webp'))
        other = len(all_imgs) - webp
        fig2 = go.Figure(go.Pie(
            labels=['WebP ✅', 'Other format'],
            values=[webp, other],
            hole=0.5,
            marker_colors=['#667eea', '#999']
        ))
        fig2.update_layout(title="Image Format",
                           plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                           font_color='#e0e0e0')
        st.plotly_chart(fig2, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# Tab: Content
# ─────────────────────────────────────────────────────────────────────────────

def tab_content(pages, t):
    st.markdown(f"### 📝 {t('content_analysis')}")
    df = pd.DataFrame(pages)

    col1, col2 = st.columns(2)

    with col1:
        if 'word_count' in df.columns:
            fig = px.bar(
                df, x='url', y='word_count',
                title=t('word_count_dist'),
                color_discrete_sequence=['#667eea'],
                labels={'word_count': 'Words', 'url': 'Page'}
            )
            fig.update_xaxes(ticktext=[u[-25:] for u in df['url']], tickvals=df['url'])
            fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                              font_color='#e0e0e0', xaxis_tickangle=-40)
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        if 'title_length' in df.columns:
            colors = ['#27ae60' if 50 <= l <= 60 else '#e74c3c'
                      for l in df['title_length']]
            fig2 = go.Figure(go.Bar(
                x=[u[-25:] for u in df['url']],
                y=df['title_length'],
                marker_color=colors
            ))
            fig2.add_hline(y=60, line_dash="dash", line_color="red",
                           annotation_text="Max 60")
            fig2.add_hline(y=50, line_dash="dash", line_color="green",
                           annotation_text="Min 50")
            fig2.update_layout(title=t('title_lengths'),
                               plot_bgcolor='rgba(0,0,0,0)',
                               paper_bgcolor='rgba(0,0,0,0)',
                               font_color='#e0e0e0', xaxis_tickangle=-40)
            st.plotly_chart(fig2, use_container_width=True)

    # Aggregated keywords
    st.markdown(f"#### 🔑 {t('top_keywords')}")
    all_kw: dict = {}
    for p in pages:
        for kw, cnt in p.get('keywords', {}).items():
            all_kw[kw] = all_kw.get(kw, 0) + cnt

    if all_kw:
        top = sorted(all_kw.items(), key=lambda x: x[1], reverse=True)[:30]
        kw_df = pd.DataFrame(top, columns=[t('keyword'), t('frequency')])

        c1, c2 = st.columns([1, 2])
        with c1:
            st.dataframe(kw_df, use_container_width=True, hide_index=True)
        with c2:
            fig3 = px.treemap(
                kw_df, path=[t('keyword')], values=t('frequency'),
                color=t('frequency'), color_continuous_scale='Blues',
                title="Keyword Treemap"
            )
            fig3.update_layout(plot_bgcolor='rgba(0,0,0,0)',
                               paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig3, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# Tab: Technical
# ─────────────────────────────────────────────────────────────────────────────

def tab_technical(pages, t, crawler):
    st.markdown(f"### ⚙️ {t('technical_seo')}")

    first = pages[0] if pages else {}
    checks = [
        (t('has_robots_txt'), first.get('has_robots_txt', False)),
        (t('has_sitemap'),    first.get('has_sitemap', False)),
        (t('has_ssl'),        all(p.get('url', '').startswith('https') for p in pages)),
    ]

    pct_checks = [
        (t('has_canonical'), 'has_canonical'),
        (t('has_og_tags'),   'has_og'),
        (t('has_schema'),    'has_schema'),
        ("Viewport / Mobile", 'has_viewport'),
        ("Twitter Card",       'has_twitter_card'),
        ("hreflang",           'has_hreflang'),
    ]

    col1, col2 = st.columns(2)

    with col1:
        for label, ok in checks:
            icon = "✅" if ok else "❌"
            st.markdown(f"{icon} **{label}**")
        st.markdown("")
        for label, key in pct_checks:
            pct = sum(1 for p in pages if p.get(key)) / len(pages) * 100 if pages else 0
            col = "🟢" if pct >= 80 else ("🟡" if pct >= 40 else "🔴")
            st.markdown(f"{col} **{label}:** `{pct:.0f}%` {t('of_pages')}")
            st.progress(pct / 100)

    with col2:
        # Sitemap info
        st.markdown("#### 🗺️ Sitemap")
        st.markdown(f"- Pages found in sitemap: **{first.get('sitemap_count', 0)}**")
        st.markdown(f"- Pages crawled: **{len(pages)}**")

        # Status code distribution
        status_counts = {}
        for p in pages:
            sc = str(p.get('status_code', 'N/A'))
            status_counts[sc] = status_counts.get(sc, 0) + 1
        sc_df = pd.DataFrame(list(status_counts.items()), columns=['Status', 'Count'])
        fig = px.pie(sc_df, names='Status', values='Count',
                     title="HTTP Status Codes",
                     color_discrete_sequence=px.colors.qualitative.Set2)
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)',
                          paper_bgcolor='rgba(0,0,0,0)', font_color='#e0e0e0')
        st.plotly_chart(fig, use_container_width=True)

    # Per-page table
    st.markdown(f"#### {t('page_details')}")
    rows = []
    for p in pages:
        rows.append({
            'URL': p.get('url', '')[:55],
            t('canonical'):    '✅' if p.get('has_canonical') else '❌',
            t('og_tags'):      '✅' if p.get('has_og') else '❌',
            t('schema'):       '✅' if p.get('has_schema') else '❌',
            t('h1'):           '✅' if p.get('has_h1') else '❌',
            'Viewport':        '✅' if p.get('has_viewport') else '❌',
            'noindex':         '⚠️' if p.get('is_noindex') else '✅',
            t('response_code'): p.get('status_code', 'N/A'),
            t('seo_score'):    p.get('seo_score', 0),
        })
    tech_df = pd.DataFrame(rows)
    st.dataframe(tech_df, use_container_width=True, height=400)


# ─────────────────────────────────────────────────────────────────────────────
# Tab: Competitors
# ─────────────────────────────────────────────────────────────────────────────

def tab_competitors(pages, competitors, t):
    st.markdown(f"### 🏆 {t('competitors_tab')}")

    if not competitors:
        st.info(t('no_competitors'))
        return

    your_score = sum(p.get('seo_score', 0) for p in pages) / len(pages) if pages else 0
    your_url = pages[0]['url'] if pages else 'Your Site'

    results = [{'Site': your_url[:40], t('seo_score'): round(your_score, 1)}]

    with st.spinner("Analyzing competitors..."):
        for comp_url in competitors[:5]:
            if not comp_url.startswith(('http://', 'https://')):
                comp_url = 'https://' + comp_url
            data = quick_analyze(comp_url, t)
            results.append({
                'Site': comp_url[:40],
                t('seo_score'): data.get('seo_score', 0),
            })

    comp_df = pd.DataFrame(results)
    colors = ['#667eea'] + ['#e74c3c'] * (len(results) - 1)

    fig = px.bar(
        comp_df, x='Site', y=t('seo_score'),
        title=t('compare_vs'),
        color='Site',
        color_discrete_sequence=colors,
    )
    fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                      font_color='#e0e0e0', showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(comp_df, use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────────────────────────
# Tab: Export
# ─────────────────────────────────────────────────────────────────────────────

def tab_export(pages, t):
    st.markdown(f"### 📥 {t('export_data')}")
    df = pd.DataFrame(pages)
    # Drop non-serializable columns
    for col in ['images', 'keywords']:
        if col in df.columns:
            df = df.drop(columns=[col])

    ts = datetime.now().strftime('%Y%m%d_%H%M%S')

    c1, c2, c3 = st.columns(3)

    with c1:
        csv_bytes = df.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            f"📊 {t('download_csv')}", csv_bytes,
            file_name=f"seo_{ts}.csv", mime='text/csv',
            use_container_width=True
        )

    with c2:
        try:
            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='SEO Analysis')
            st.download_button(
                f"📗 {t('download_excel')}", buf.getvalue(),
                file_name=f"seo_{ts}.xlsx",
                mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                use_container_width=True
            )
        except ImportError:
            st.caption(t('excel_unavailable'))

    with c3:
        report = _build_report(pages, t)
        st.download_button(
            f"📄 {t('download_report')}", report.encode('utf-8'),
            file_name=f"seo_report_{ts}.txt", mime='text/plain',
            use_container_width=True
        )

    st.markdown("---")
    st.markdown("#### Preview")
    st.dataframe(df.head(50), use_container_width=True)


def _build_report(pages, t):
    lines = [
        "=" * 60,
        "SEO ANALYSIS REPORT — SEO Analyzer Pro",
        "=" * 60,
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Total pages: {len(pages)}",
        "",
    ]
    if pages:
        avg = sum(p.get('seo_score', 0) for p in pages) / len(pages)
        lines.append(f"Average SEO Score: {avg:.1f}/100")
        critical = sum(p.get('critical_issues', 0) for p in pages)
        lines.append(f"Total critical issues: {critical}")
    lines += ["", "─" * 60, "PAGE-BY-PAGE SUMMARY", "─" * 60, ""]
    for p in pages:
        lines.append(f"URL:    {p.get('url', '')}")
        lines.append(f"Score:  {p.get('seo_score', 0)}/100")
        lines.append(f"Title:  {p.get('title', '(missing)')}")
        lines.append(f"H1:     {p.get('h1_text', '(missing)')}")
        lines.append(f"Words:  {p.get('word_count', 0)}")
        lines.append(f"Images: {p.get('images_count', 0)} total, "
                     f"{p.get('images_missing_alt', 0)} missing alt")
        issues = []
        if not p.get('has_title'):        issues.append("No title")
        if not p.get('has_meta_desc'):    issues.append("No meta description")
        if not p.get('has_h1'):           issues.append("No H1")
        if not p.get('has_canonical'):    issues.append("No canonical")
        if p.get('is_noindex'):           issues.append("NOINDEX set!")
        if issues:
            lines.append("Issues: " + " | ".join(issues))
        lines.append("")
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    t, max_pages, check_images, check_googlebot, competitors = render_sidebar()

    rtl = t.is_rtl()
    dir_class = 'rtl' if rtl else ''

    st.markdown(
        f'<h1 class="{dir_class}">🔍 {t("app_title")}</h1>'
        f'<p class="{dir_class}" style="color:#aaa">{t("subtitle")}</p>',
        unsafe_allow_html=True
    )

    col_url, col_btn = st.columns([5, 1])
    with col_url:
        url = st.text_input(t('enter_url'), placeholder="https://arabian-traveler.com",
                            label_visibility='collapsed')
    with col_btn:
        go = st.button(t('analyze'), type='primary', use_container_width=True)

    if go and url:
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        st.markdown("---")
        pages, crawler = analyze_site(url, max_pages, check_images, check_googlebot, t)

        if not pages:
            st.error(t('no_pages'))
            return

        st.session_state['pages']    = pages
        st.session_state['crawler']  = crawler
        st.session_state['url']      = url

    # Show results if available
    if 'pages' in st.session_state:
        pages   = st.session_state['pages']
        crawler = st.session_state['crawler']
        url     = st.session_state['url']

        avg_score = sum(p.get('seo_score', 0) for p in pages) / len(pages) if pages else 0
        st.markdown(
            f"### {t('results_for')} `{url}` — {score_html(avg_score)}",
            unsafe_allow_html=True
        )

        tabs = st.tabs([
            f"📊 {t('overview')}",
            f"🖼️ {t('images')}",
            f"📝 {t('content')}",
            f"⚙️ {t('technical')}",
            f"🏆 {t('competitors_tab')}",
            f"📥 {t('export')}",
        ])

        with tabs[0]: tab_overview(pages, t, rtl)
        with tabs[1]: tab_images(pages, t)
        with tabs[2]: tab_content(pages, t)
        with tabs[3]: tab_technical(pages, t, crawler)
        with tabs[4]: tab_competitors(pages, competitors, t)
        with tabs[5]: tab_export(pages, t)


if __name__ == '__main__':
    main()
