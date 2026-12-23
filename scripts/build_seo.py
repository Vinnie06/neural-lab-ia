#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Générateur SEO statique maximal pour NEURAL LAB IA :
- Crée la bannière Open Graph 1200x630 (assets/og-banner.png)
- Génère une page HTML statique crawlable par article (articles/<slug>.html)
  avec balises <title>, <meta description>, canonical, Open Graph, Twitter Card,
  JSON-LD BlogPosting + BreadcrumbList, maillage interne et zéro JS inline (CSP strict)
- Génère sitemap.xml, robots.txt, feed.xml (RSS 2.0), llms.txt et manifest.webmanifest
"""

import html
import json
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://vinnie06.github.io/neural-lab-ia"
SITE_NAME = "Neural Lab — IA, Prompts, Agents & Cybersécurité"


def esc(val) -> str:
    return html.escape(str(val or ""), quote=True)


def badge_class(cat: str) -> str:
    c = (cat or "").lower()
    if "danger" in c or "risque" in c or "cyber" in c or "sécur" in c:
        return "badge badge-cyber"
    if "actualit" in c or "agent" in c:
        return "badge badge-agents"
    if "nouveaut" in c or "modèle" in c or "modele" in c:
        return "badge badge-models"
    if "prompt" in c:
        return "badge badge-prompts"
    return "badge badge-tips"


def render_monetization_block() -> str:
    """Rend le bloc réseaux sociaux / newsletter / recommandations partenaires (100 % CSP strict, zéro style inline)."""
    cfg_path = ROOT / "data" / "monetization.json"
    if not cfg_path.exists():
        return ""
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception:
        return ""
    parts = []
    nl = cfg.get("newsletter") or {}
    socials = cfg.get("social_links") or []
    if nl.get("enabled"):
        btns = []
        if nl.get("newsletter_url"):
            btns.append(
                f'<a class="btn btn-sm btn-primary" href="{esc(nl["newsletter_url"])}" target="_blank" rel="noopener noreferrer">'
                f'✉ {esc(nl.get("newsletter_cta", "Newsletter gratuite"))}</a>'
            )
        for s in socials:
            if s.get("url") and s.get("label"):
                btns.append(
                    f'<a class="btn btn-sm" href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["label"])}</a>'
                )
        parts.append(
            '        <div class="callout callout-tip">\n'
            f'          <div class="callout-title">🚀 {esc(nl.get("title", "Suivez Neural Lab IA"))}</div>\n'
            f'          <p>{esc(nl.get("description", ""))}</p>\n'
            f'          <div class="nav-actions">{" ".join(btns)}</div>\n'
            '        </div>'
        )
    for tool in cfg.get("partner_tools") or []:
        if tool.get("enabled") and tool.get("url"):
            parts.append(
                '        <div class="callout callout-info">\n'
                f'          <div class="callout-title">⭐ {esc(tool.get("title", "Outil recommandé"))}</div>\n'
                f'          <p>{esc(tool.get("description", ""))}</p>\n'
                f'          <div class="nav-actions"><a class="btn btn-sm btn-primary" href="{esc(tool["url"])}" target="_blank" rel="noopener noreferrer sponsored">{esc(tool.get("cta", "Découvrir"))}</a></div>\n'
                '        </div>'
            )
    return "\n".join(parts)


def format_date_fr(iso: str) -> str:
    parts = str(iso or "").split("-")
    return f"{parts[2]}/{parts[1]}/{parts[0]}" if len(parts) == 3 else str(iso or "")


def generate_og_banner():
    assets_dir = ROOT / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    out = assets_dir / "og-banner.png"
    w, h = 1200, 630
    img = Image.new("RGB", (w, h), (5, 8, 17))
    draw = ImageDraw.Draw(img)

    # Subtle cyber grid
    for x in range(0, w, 40):
        draw.line([(x, 0), (x, h)], fill=(12, 26, 44), width=1)
    for y in range(0, h, 40):
        draw.line([(0, y), (w, y)], fill=(12, 26, 44), width=1)

    # Accent frame
    draw.rounded_rectangle([(44, 44), (w - 44, h - 44)], radius=24, outline=(0, 229, 255), width=2)
    draw.rounded_rectangle([(74, 82), (480, 128)], radius=22, fill=(10, 42, 42), outline=(16, 185, 129), width=2)

    try:
        f_badge = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
        f_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 64)
        f_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 30)
        f_tags = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 22)
    except Exception:
        f_badge = f_title = f_sub = f_tags = ImageFont.load_default()

    draw.text((96, 94), "CSP STRICT  |  ZERO TRACKER  |  A+", fill=(16, 185, 129), font=f_badge)
    draw.text((74, 170), "NEURAL LAB", fill=(0, 229, 255), font=f_title)
    draw.text((74, 252), "Intelligence Artificielle, Prompts,", fill=(241, 245, 249), font=f_title)
    draw.text((74, 326), "Agents IA & Cybersecurite", fill=(129, 140, 248), font=f_title)
    draw.text((74, 430), "Guides pratiques, prompts copiables et comparatif LLM 2026", fill=(203, 213, 225), font=f_sub)
    draw.text((74, 515), "vinnie06.github.io/neural-lab-ia", fill=(0, 229, 255), font=f_tags)

    img.save(out, format="PNG", optimize=True)
    return out


def render_article_html(art: dict, all_articles: list[dict]) -> str:
    slug = art["id"]
    canonical = f"{SITE_URL}/articles/{slug}.html"
    og_img = f"{SITE_URL}/assets/og-banner.png"
    keywords = ", ".join(
        list(dict.fromkeys((art.get("tags") or []) + [art.get("category", "IA"), "Intelligence Artificielle", "Prompts IA", "Agents IA", "Cybersécurité IA"]))
    )

    # Related articles for strong internal linking (maillage interne SEO)
    related = [a for a in all_articles if a["id"] != slug and a["category"] == art["category"]]
    others = [a for a in all_articles if a["id"] != slug and a["category"] != art["category"]]
    suggestions = (related + others)[:3]

    blocks_html = []
    copy_idx = 0
    for blk in art.get("blocks", []):
        btype = blk.get("type")
        if btype == "heading":
            blocks_html.append(f'        <h2>{esc(blk.get("text"))}</h2>')
        elif btype == "paragraph":
            blocks_html.append(f'        <p>{esc(blk.get("text"))}</p>')
        elif btype == "list":
            items = "\n".join(f'          <li>{esc(it)}</li>' for it in blk.get("items", []))
            blocks_html.append(f'        <ul class="reader-list">\n{items}\n        </ul>')
        elif btype == "callout":
            var = "security" if blk.get("variant") == "security" else ("tip" if blk.get("variant") == "tip" else "")
            icon = "🛡️ " if var == "security" else "💡 "
            blocks_html.append(
                f'        <aside class="reader-callout {var}">\n'
                f'          <strong>{icon}{esc(blk.get("title", "Point clé"))}</strong>\n'
                f'          <p>{esc(blk.get("text"))}</p>\n'
                f'        </aside>'
            )
        elif btype in ("prompt", "code"):
            copy_idx += 1
            cid = f"copy-block-{copy_idx}"
            label = (
                f'⚡ PROMPT — {blk.get("label", "Prêt à copier")}'
                + (f' ({blk.get("model")})' if blk.get("model") else "")
                if btype == "prompt"
                else f'</> {str(blk.get("language", "CODE")).upper()}'
            )
            blocks_html.append(
                f'        <div class="reader-prompt-box">\n'
                f'          <div class="reader-prompt-bar">\n'
                f'            <span>{esc(label)}</span>\n'
                f'            <button class="btn btn-sm btn-primary" type="button" data-copy-target="{cid}">📋 Copier</button>\n'
                f'          </div>\n'
                f'          <pre class="reader-prompt-pre" id="{cid}">{esc(blk.get("text"))}</pre>\n'
                f'        </div>'
            )

    related_cards = []
    for r in suggestions:
        related_cards.append(
            f'          <a class="article-card link-card" href="./{esc(r["id"])}.html">\n'
            f'            <div class="card-meta-top">\n'
            f'              <span class="{badge_class(r["category"])}">{esc(r["category"])}</span>\n'
            f'              <span class="card-time">{esc(r.get("readMinutes", 5))} min</span>\n'
            f'            </div>\n'
            f'            <h3>{esc(r["title"])}</h3>\n'
            f'            <p>{esc(r["summary"])}</p>\n'
            f'          </a>'
        )

    ld_blog = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": art["title"],
        "description": art["summary"],
        "datePublished": art.get("date"),
        "dateModified": art.get("date"),
        "inLanguage": "fr-FR",
        "articleSection": art.get("category"),
        "keywords": keywords,
        "image": og_img,
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "author": {"@type": "Person", "name": art.get("author", "Vincent · Neural Lab")},
        "publisher": {"@type": "Organization", "name": "Neural Lab"},
    }
    ld_crumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil Neural Lab", "item": f"{SITE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": art.get("category", "Articles"), "item": f"{SITE_URL}/#articles"},
            {"@type": "ListItem", "position": 3, "name": art["title"], "item": canonical},
        ],
    }

    tags_html = "".join(f'<span class="tag-chip">#{esc(t)}</span>' for t in art.get("tags", []))

    return f"""<!DOCTYPE html>
<html lang="fr" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'" />
  <meta name="referrer" content="strict-origin-when-cross-origin" />
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large" />
  <title>{esc(art["title"])} | Neural Lab IA</title>
  <meta name="description" content="{esc(art["summary"])}" />
  <meta name="keywords" content="{esc(keywords)}" />
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:type" content="article" />
  <meta property="og:locale" content="fr_FR" />
  <meta property="og:site_name" content="{esc(SITE_NAME)}" />
  <meta property="og:title" content="{esc(art["title"])}" />
  <meta property="og:description" content="{esc(art["summary"])}" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{esc(og_img)}" />
  <meta property="article:published_time" content="{esc(art.get("date"))}" />
  <meta property="article:section" content="{esc(art.get("category"))}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(art["title"])}" />
  <meta name="twitter:description" content="{esc(art["summary"])}" />
  <meta name="twitter:image" content="{esc(og_img)}" />
  <link rel="alternate" type="application/rss+xml" title="Flux RSS Neural Lab IA" href="../feed.xml" />
  <link rel="stylesheet" href="../css/styles.css" />
  <script defer src="../js/security.js"></script>
  <script defer src="../js/article-page.js"></script>
  <script type="application/ld+json">{json.dumps(ld_blog, ensure_ascii=False)}</script>
  <script type="application/ld+json">{json.dumps(ld_crumb, ensure_ascii=False)}</script>
</head>
<body>
  <div class="read-progress-track"><div class="read-progress-bar" id="page-read-progress"></div></div>

  <header class="site-header">
    <div class="container nav-bar">
      <a class="brand" href="../index.html">
        <div class="brand-mark">NL</div>
        <div class="brand-text">
          <strong>NEURAL LAB</strong>
          <span>IA · PROMPTS · AGENTS · CYBER</span>
        </div>
      </a>
      <nav class="nav-links" aria-label="Navigation">
        <a class="nav-link" href="../index.html#articles">Tous les articles</a>
        <a class="nav-link" href="../index.html#prompts">Prompts</a>
        <a class="nav-link" href="../index.html#modeles">Modèles IA</a>
        <a class="nav-link" href="../index.html#securite">Sécurité</a>
      </nav>
      <div class="nav-actions">
        <button class="btn btn-sm btn-ghost" id="theme-toggle" type="button">☀ Clair</button>
        <button class="btn btn-sm" id="btn-share-article" type="button">🔗 Partager</button>
      </div>
    </div>
  </header>

  <main class="container article-page-main">
    <nav class="breadcrumb" aria-label="Fil d'Ariane">
      <a href="../index.html">Accueil</a>
      <span>›</span>
      <a href="../index.html#articles">{esc(art.get("category"))}</a>
      <span>›</span>
      <span>{esc(art["title"])}</span>
    </nav>

    <article class="article-full-card">
      <header class="reader-header">
        <div class="reader-top-row">
          <span class="{badge_class(art["category"])}">{esc(art["category"])} · {esc(art.get("level", "Intermédiaire"))}</span>
          <a class="btn btn-sm" href="../index.html#articles">← Retour au blog</a>
        </div>
        <h1 class="reader-title">{esc(art["title"])}</h1>
        <p class="article-lead">{esc(art["summary"])}</p>
        <div class="reader-meta">
          <span>Publié le <time datetime="{esc(art.get("date"))}">{esc(format_date_fr(art.get("date")))}</time></span>
          <span>Temps de lecture : {esc(art.get("readMinutes", 5))} min</span>
          <span>Par {esc(art.get("author", "Vincent · Neural Lab"))}</span>
        </div>
        <div class="card-tags article-tags-row">{tags_html}</div>
      </header>

      <div class="reader-body">
{chr(10).join(blocks_html)}
{render_monetization_block()}
      </div>
    </article>

    <section class="section" aria-label="Articles complémentaires">
      <div class="section-head">
        <div>
          <h2>Continuer votre lecture</h2>
          <p>D'autres guides sélectionnés sur l'IA, les prompts et la cybersécurité.</p>
        </div>
      </div>
      <div class="articles-grid">
{chr(10).join(related_cards)}
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <div><strong>NEURAL LAB</strong> — Blog IA, Prompts, Agents &amp; Cybersécurité · Zéro tracker</div>
      <div><a class="nav-link" href="../feed.xml">Flux RSS</a></div>
    </div>
  </footer>

  <div class="toast" id="toast" role="status" aria-live="polite"></div>
</body>
</html>
"""


def build_sitemap(articles: list[dict]) -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [
        f"""  <url>
    <loc>{SITE_URL}/</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>"""
    ]
    for a in articles:
        urls.append(
            f"""  <url>
    <loc>{SITE_URL}/articles/{esc(a["id"])}.html</loc>
    <lastmod>{esc(a.get("date", today))}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.9</priority>
  </url>"""
        )
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"


def build_rss(articles: list[dict]) -> str:
    now_rfc = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    items = []
    for a in sorted(articles, key=lambda x: str(x.get("date", "")), reverse=True):
        link = f"{SITE_URL}/articles/{a['id']}.html"
        items.append(
            f"""    <item>
      <title>{esc(a["title"])}</title>
      <link>{esc(link)}</link>
      <guid isPermaLink="true">{esc(link)}</guid>
      <category>{esc(a.get("category"))}</category>
      <description>{esc(a.get("summary"))}</description>
    </item>"""
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{esc(SITE_NAME)}</title>\n"
        f"    <link>{SITE_URL}/</link>\n"
        f'    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml" />\n'
        "    <description>Guides pratiques IA, prompts prêts à copier, comparatif modèles LLM, agents IA MCP et cybersécurité IA en français.</description>\n"
        "    <language>fr-fr</language>\n"
        f"    <lastBuildDate>{now_rfc}</lastBuildDate>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


def build_llms_txt(articles: list[dict]) -> str:
    lines = [
        "# Neural Lab — Blog IA Francophone (Prompts, Agents IA, Modèles LLM & Cybersécurité)",
        "",
        f"> URL principale : {SITE_URL}/",
        "> Langue : Français (fr-FR)",
        "> Thématiques : Intelligence Artificielle générative, Prompt Engineering (méthode C.R.A.F.T.), Agents IA & MCP, Comparatif modèles LLM (Gemini 2.5, Claude 4, GPT-5, Mistral, Ollama local), Cybersécurité IA (OWASP LLM, protection clés API, anti-XSS, CSP strict).",
        "",
        "## Articles publiés",
        "",
    ]
    for a in articles:
        lines.append(f"- [{a['title']}]({SITE_URL}/articles/{a['id']}.html) — {a['category']} ({a['level']}) : {a['summary']}")
    lines.append("")
    lines.append("## Ressources")
    lines.append(f"- Sitemap XML : {SITE_URL}/sitemap.xml")
    lines.append(f"- Flux RSS : {SITE_URL}/feed.xml")
    lines.append(f"- Politique de sécurité : {SITE_URL}/.well-known/security.txt")
    return "\n".join(lines) + "\n"


def main():
    articles = json.loads((ROOT / "data" / "articles.json").read_text(encoding="utf-8"))
    generate_og_banner()

    art_dir = ROOT / "articles"
    art_dir.mkdir(parents=True, exist_ok=True)
    for art in articles:
        out_html = art_dir / f"{art['id']}.html"
        out_html.write_text(render_article_html(art, articles), encoding="utf-8")

    (ROOT / "sitemap.xml").write_text(build_sitemap(articles), encoding="utf-8")
    (ROOT / "feed.xml").write_text(build_rss(articles), encoding="utf-8")
    (ROOT / "llms.txt").write_text(build_llms_txt(articles), encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nDisallow: /studio.html\n\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    (ROOT / "manifest.webmanifest").write_text(
        json.dumps(
            {
                "name": SITE_NAME,
                "short_name": "Neural Lab IA",
                "lang": "fr",
                "start_url": "./index.html",
                "display": "standalone",
                "background_color": "#050811",
                "theme_color": "#00e5ff",
                "description": "Blog IA francophone : Prompts, Agents IA, Modèles LLM et Cybersécurité.",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"SEO_BUILD_OK: {len(articles)} static article pages + sitemap.xml + robots.txt + feed.xml + llms.txt + og-banner.png")


if __name__ == "__main__":
    main()
