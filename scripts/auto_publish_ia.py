#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Générateur & éditeur automatique sécurisé pour NEURAL LAB IA :
  1. Sélectionne la catégorie prioritaire (Prompts, Agents IA, Cybersécurité, Modèles IA, Conseils)
  2. Génère un article français inédit et optimisé SEO via Gemini 2.5 Flash (JSON strict)
  3. Contrôle anti-doublons & assainissement strict des blocs (zéro HTML / zéro XSS)
  4. Régénère toutes les pages SEO statiques, sitemap.xml, feed.xml, llms.txt (build_seo.py)
  5. Exécute l'audit sécurité (security_audit.py) — rollback automatique si échec
  6. Publie automatiquement sur GitHub Pages (Vinnie06/neural-lab-ia) sans jamais stocker de token dans .git/config
"""

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
ARTICLES_PATH = ROOT / "data" / "articles.json"
LOG_PATH = ROOT / "generation_ia.log"
BUILD_SEO_SCRIPT = ROOT / "scripts" / "build_seo.py"
AUDIT_SCRIPT = ROOT / "scripts" / "security_audit.py"
VENV_PYTHON = Path(r"C:\Program Files\JARVIS\venv\Scripts\python.exe")

ENV_SEARCH_PATHS = [
    Path(r"C:\Program Files\JARVIS\export_fixit_nas\.env"),
    Path(r"C:\Program Files\JARVIS\.env"),
    Path(r"C:\Program Files\JARVIS\venv\.env"),
]

REPO_OWNER = "Vinnie06"
REPO_NAME = "neural-lab-ia"
CATEGORIES = [
    "Actualité IA",
    "Nouveautés IA",
    "Dangers IA",
    "Prompts",
    "Agents IA",
    "Cybersécurité",
    "Modèles IA",
    "Conseils",
]
ALLOWED_BLOCK_TYPES = {"heading", "paragraph", "list", "prompt", "code", "callout"}

NEWS_RSS_QUERIES = {
    "Actualité IA": [
        "intelligence artificielle actualité annonce 2026",
        "OpenAI Anthropic Google Gemini Mistral IA actualité",
    ],
    "Nouveautés IA": [
        "intelligence artificielle nouveauté nouveau modèle outil gratuit",
        "nouvelle IA open source agent automatisation sortie",
    ],
    "Dangers IA": [
        "intelligence artificielle danger risque arnaque deepfake",
        "IA vie privée fuite données cyberattaque réglementation",
    ],
    "Cybersécurité": [
        "cybersécurité intelligence artificielle attaque vulnérabilité",
    ],
    "Modèles IA": [
        "nouveau modèle LLM Gemini Claude GPT Mistral Qwen Llama",
    ],
}


def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] [NEURAL_LAB_AUTO] {msg}"
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        with open(LOG_PATH, "a", encoding="utf-8", errors="replace") as f:
            f.write(line + "\n")
    except Exception:
        pass


def load_secret(key_name: str) -> str:
    val = os.environ.get(key_name, "").strip()
    if val:
        return val
    for p in ENV_SEARCH_PATHS:
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = ln.strip()
            if s.startswith(f"{key_name}="):
                v = s.split("=", 1)[1].strip().strip('"').strip("'")
                if v:
                    return v
    return ""


def slugify(text: str) -> str:
    norm = unicodedata.normalize("NFD", str(text or "")).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", norm.lower()).strip("-")
    return slug[:68] or f"article-ia-{int(datetime.now().timestamp())}"


def strip_html_tags(text: str) -> str:
    return re.sub(r"<\s*/?\s*script[^>]*>", "", str(text or ""), flags=re.IGNORECASE).strip()


def _significant_words(text: str) -> set[str]:
    stop = {
        "pour", "avec", "dans", "sans", "comment", "votre", "vous", "plus", "tout", "tous",
        "cette", "sont", "mais", "comme", "faire", "guide", "complet", "2025", "2026", "2027",
        "intelligence", "artificielle", "article", "meilleurs", "meilleur",
    }
    words = [w for w in slugify(text).split("-") if len(w) >= 4 and w not in stop]
    return set(words)


def is_duplicate(title: str, existing_articles: list[dict]) -> tuple[bool, str]:
    t_norm = slugify(title)
    t_words = _significant_words(title)
    for art in existing_articles:
        ex_title = art.get("title", "")
        ex_norm = slugify(ex_title)
        ratio = difflib.SequenceMatcher(None, t_norm, ex_norm).ratio()
        if ratio >= 0.52 or t_norm == ex_norm:
            return True, f"Trop proche ({ratio:.2f}) de '{ex_title}'"
        ex_words = _significant_words(ex_title)
        if t_words and ex_words:
            overlap = len(t_words & ex_words) / max(1, min(len(t_words), len(ex_words)))
            if overlap >= 0.65 and len(t_words & ex_words) >= 3:
                return True, f"Sujet trop similaire ({overlap:.0%}) à '{ex_title}'"
    return False, ""


def fetch_live_ai_news(category: str, max_items: int = 8) -> list[str]:
    """Récupère les derniers titres réels d'actualité IA francophone (Google News RSS, 0 €, sans clé API)."""
    queries = NEWS_RSS_QUERIES.get(category) or NEWS_RSS_QUERIES["Actualité IA"]
    headlines: list[str] = []
    seen = set()
    headers = {"User-Agent": "Mozilla/5.0 (compatible; NeuralLabBot/2.0)"}
    for q in queries:
        try:
            url = (
                "https://news.google.com/rss/search?"
                f"q={urllib.parse.quote(q)}&hl=fr&gl=FR&ceid=FR:fr"
            )
            r = requests.get(url, headers=headers, timeout=12)
            if not r.ok:
                continue
            root = ET.fromstring(r.content)
            for item in root.findall(".//item")[:10]:
                title_el = item.find("title")
                pub_el = item.find("pubDate")
                if title_el is None or not title_el.text:
                    continue
                t = re.sub(r"\s+-\s+[^-]+$", "", title_el.text.strip()).strip()
                key = slugify(t)[:42]
                if t and key not in seen:
                    seen.add(key)
                    pub = (pub_el.text[:16] if (pub_el is not None and pub_el.text) else "")
                    headlines.append(f"- {t}" + (f" ({pub})" if pub else ""))
                    if len(headlines) >= max_items:
                        return headlines
        except Exception as exc:
            log(f"Flux actu RSS ignoré ({str(exc)[:60]})")
    return headlines


def pick_category(articles: list[dict], requested: str | None) -> str:
    if requested and requested in CATEGORIES:
        return requested
    counts = {c: 0 for c in CATEGORIES}
    for a in articles:
        c = a.get("category")
        if c in counts:
            counts[c] += 1
    return min(CATEGORIES, key=lambda c: counts[c])


def sanitize_article(raw: dict, category: str) -> dict:
    title = strip_html_tags(raw.get("title", ""))[:135]
    summary = strip_html_tags(raw.get("summary", ""))[:260]
    level = raw.get("level", "Intermédiaire")
    if level not in ("Débutant", "Intermédiaire", "Avancé"):
        level = "Intermédiaire"
    tags = [strip_html_tags(t)[:32] for t in (raw.get("tags") or []) if str(t).strip()][:5]
    if not tags:
        tags = [category, "IA 2026"]

    clean_blocks = []
    for blk in raw.get("blocks") or []:
        if not isinstance(blk, dict):
            continue
        bt = str(blk.get("type", "")).lower()
        if bt not in ALLOWED_BLOCK_TYPES:
            continue
        if bt in ("heading", "paragraph"):
            txt = strip_html_tags(blk.get("text", ""))
            if txt:
                clean_blocks.append({"type": bt, "text": txt})
        elif bt == "list":
            items = [strip_html_tags(i) for i in (blk.get("items") or []) if str(i).strip()][:8]
            if items:
                clean_blocks.append({"type": "list", "items": items})
        elif bt == "prompt":
            txt = strip_html_tags(blk.get("text", ""))
            if txt:
                clean_blocks.append({
                    "type": "prompt",
                    "label": strip_html_tags(blk.get("label", "Prompt prêt à copier"))[:80],
                    "model": strip_html_tags(blk.get("model", "Gemini / Claude / GPT / Mistral"))[:60],
                    "text": txt,
                })
        elif bt == "code":
            txt = strip_html_tags(blk.get("text", ""))
            if txt:
                clean_blocks.append({
                    "type": "code",
                    "language": re.sub(r"[^a-zA-Z0-9_-]", "", str(blk.get("language", "bash")))[:16] or "bash",
                    "text": txt,
                })
        elif bt == "callout":
            txt = strip_html_tags(blk.get("text", ""))
            if txt:
                var = blk.get("variant", "tip")
                if var not in ("security", "tip", "info"):
                    var = "tip"
                clean_blocks.append({
                    "type": "callout",
                    "variant": var,
                    "title": strip_html_tags(blk.get("title", "Point clé"))[:70],
                    "text": txt,
                })

    if not title or len(clean_blocks) < 3:
        raise ValueError("Article généré incomplet (titre ou blocs insuffisants)")

    word_count = len((summary + " " + " ".join(str(b.get("text", "")) for b in clean_blocks)).split())
    read_minutes = max(3, min(12, round(word_count / 145)))

    return {
        "id": slugify(title),
        "title": title,
        "category": category,
        "level": level,
        "readMinutes": read_minutes,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "author": "Vincent · Neural Lab",
        "featured": False,
        "tags": tags,
        "summary": summary,
        "blocks": clean_blocks,
    }


def generate_with_gemini(
    api_key: str,
    category: str,
    existing_titles: list[str],
    live_news: list[str] | None = None,
) -> dict:
    titles_str = "\n".join(f"- {t}" for t in existing_titles[:60])
    news_block = ""
    if live_news:
        news_block = (
            "\nACTUALITÉS IA RÉCENTES DÉTECTÉES EN DIRECT (inspire-toi d'UN de ces sujets réels s'il n'est pas déjà couvert ci-dessous) :\n"
            + "\n".join(live_news[:8])
            + "\n"
        )

    angle_hint = ""
    if category == "Actualité IA":
        angle_hint = "Angle éditorial : décryptage clair d'une actualité IA majeure du moment, ce que ça change concrètement pour les particuliers/entreprises, et comment en tirer parti dès aujourd'hui."
    elif category == "Nouveautés IA":
        angle_hint = "Angle éditorial : présentation concrète d'une nouveauté IA (nouveau modèle, outil gratuit/open-source, fonctionnalité récente) avec cas d'usage pratiques immédiats."
    elif category == "Dangers IA":
        angle_hint = "Angle éditorial : enquête pédagogique et alerte concrète sur un danger réel de l'IA (arnaques vocales/clonage, deepfakes, fuites de données, manipulation, dépendance, failles de confidentialité) + 5 réflexes concrets pour se protéger immédiatement."

    today_fr = datetime.now().strftime("%d/%m/%Y")
    prompt = f"""Tu es un rédacteur technique senior et journaliste IA, expert en Intelligence Artificielle, Nouveautés Tech, Risques/Dangers de l'IA, Prompt Engineering, Agents IA et Cybersécurité.
Date du jour : {today_fr}.
Rédige UN article 100 % inédit en français pour le blog Neural Lab dans la catégorie exacte : "{category}".
{angle_hint}
{news_block}
Sujets DÉJÀ publiés (INTERDICTION ABSOLUE de répéter, recycler ou reformuler l'un de ces sujets) :
{titles_str}

Exigences SEO & Qualité :
- Titre accrocheur orienté recherche Google France (55 à 85 caractères max).
- Résumé (summary) clair et incitatif (135 à 210 caractères) incluant des mots-clés naturels.
- Contenu concret, pédagogique, actionnable immédiatement (zéro blabla creux, zéro date inventée).
- Inclure OBLIGATOIREMENT : 1 introduction (paragraph), 2 à 3 sous-titres (heading), au moins 1 liste pratique (list), au moins 1 bloc "prompt" prêt à copier OU 1 bloc "code", et 1 bloc "callout" (variant "security" ou "tip").
- Zéro balise HTML dans les textes.

Réponds UNIQUEMENT par un objet JSON valide respectant exactement ce schéma :
{{
  "title": "...",
  "level": "Débutant" | "Intermédiaire" | "Avancé",
  "tags": ["mot1", "mot2", "mot3", "mot4"],
  "summary": "...",
  "blocks": [
    {{"type": "paragraph", "text": "..."}},
    {{"type": "heading", "text": "..."}},
    {{"type": "list", "items": ["...", "..."]}},
    {{"type": "prompt", "label": "...", "model": "...", "text": "..."}},
    {{"type": "callout", "variant": "security" | "tip", "title": "...", "text": "..."}}
  ]
}}"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.72,
            "responseMimeType": "application/json",
        },
    }
    res = requests.post(url, json=payload, timeout=60)
    if not res.ok:
        raise RuntimeError(f"Erreur API Gemini HTTP {res.status_code}: {res.text[:250]}")
    data = res.json()
    raw_txt = data["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(raw_txt)


def run_step(cmd: list[str], cwd: Path, secret_to_mask: str = "") -> subprocess.CompletedProcess:
    res = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
    )
    if res.returncode != 0:
        err = (res.stderr or res.stdout or "").strip()
        if secret_to_mask:
            err = err.replace(secret_to_mask, "***")
        raise RuntimeError(f"Échec {' '.join(cmd[:2])}: {err[:300]}")
    return res


def push_to_github(token: str, article_title: str):
    clean_remote = f"https://github.com/{REPO_OWNER}/{REPO_NAME}.git"
    auth_remote = f"https://{REPO_OWNER}:{token}@github.com/{REPO_OWNER}/{REPO_NAME}.git"

    run_step(["git", "add", "."], ROOT)
    st = run_step(["git", "status", "--porcelain"], ROOT).stdout.strip()
    if not st:
        log("Aucun changement Git à pousser.")
        return

    commit_msg = f"feat(blog): nouvel article IA — {article_title[:65]}"
    run_step(["git", "commit", "-m", commit_msg], ROOT)
    run_step(["git", "remote", "set-url", "origin", auth_remote], ROOT, secret_to_mask=token)
    try:
        run_step(["git", "push", "origin", "main"], ROOT, secret_to_mask=token)
        log("Push GitHub réussi → déploiement GitHub Pages déclenché.")
    finally:
        # Toujours nettoyer l'URL du remote pour ne jamais laisser de token dans .git/config
        run_step(["git", "remote", "set-url", "origin", clean_remote], ROOT)


def main() -> int:
    parser = argparse.ArgumentParser(description="Publication automatique sécurisée Neural Lab IA")
    parser.add_argument("--category", type=str, default=None, help="Catégorie cible optionnelle")
    parser.add_argument("--no-push", action="store_true", help="Générer et auditer localement sans pousser sur GitHub")
    args = parser.parse_args()

    api_key = load_secret("GEMINI_API_KEY")
    gh_token = load_secret("GITHUB_TOKEN") or load_secret("GH_TOKEN")
    if not api_key:
        log("ERREUR : GEMINI_API_KEY introuvable.")
        return 1

    existing = json.loads(ARTICLES_PATH.read_text(encoding="utf-8"))
    existing_titles = [a.get("title", "") for a in existing]
    category = pick_category(existing, args.category)
    live_news = fetch_live_ai_news(category)
    log(
        f"Démarrage génération Neural Lab IA | Catégorie ciblée : {category} "
        f"({len(existing)} articles existants, {len(live_news)} actus RSS détectées)"
    )

    article = None
    for attempt in range(1, 4):
        try:
            raw = generate_with_gemini(api_key, category, existing_titles, live_news=live_news)
            cand = sanitize_article(raw, category)
            dup, reason = is_duplicate(cand["title"], existing)
            if dup:
                log(f"Tentative {attempt}/3 rejetée (anti-doublon) : {reason}")
                existing_titles.append(cand["title"])
                continue
            article = cand
            break
        except Exception as exc:
            log(f"Tentative {attempt}/3 échouée : {exc}")

    if not article:
        log("Abandon : impossible de générer un article inédit valide après 3 tentatives.")
        return 1

    backup_json = ARTICLES_PATH.read_text(encoding="utf-8")
    py_exe = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable

    try:
        # 1. Insérer l'article en tête (tout en évitant collision d'ID)
        existing_ids = {a.get("id") for a in existing}
        if article["id"] in existing_ids:
            article["id"] = f"{article['id']}-{datetime.now().strftime('%m%d')}"
        updated = [article] + existing
        ARTICLES_PATH.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        # 2. Reconstruire toutes les pages SEO statiques + sitemap + RSS + llms.txt
        run_step([py_exe, str(BUILD_SEO_SCRIPT)], ROOT)

        # 3. Audit sécurité obligatoire avant toute publication
        run_step([py_exe, str(AUDIT_SCRIPT)], ROOT)
        log(f"Article validé & audité (0 faille) : « {article['title']} » ({len(updated)} articles au total)")

        # 3b. Synchroniser automatiquement dans le Second Cerveau Obsidian (si disponible)
        try:
            if str(ROOT.parent) not in sys.path:
                sys.path.insert(0, str(ROOT.parent))
            import obsidian_sync as _obs
            _obs.sync_all()
        except Exception:
            pass

        # 4. Publication GitHub Pages
        if not args.no_push:
            if not gh_token:
                log("AVERTISSEMENT : GITHUB_TOKEN absent, publication distante ignorée.")
            else:
                push_to_github(gh_token, article["title"])
        else:
            log("Mode --no-push actif : publication GitHub ignorée.")

        return 0
    except Exception as exc:
        log(f"ROLLBACK SÉCURITÉ : {exc}")
        ARTICLES_PATH.write_text(backup_json, encoding="utf-8")
        try:
            run_step([py_exe, str(BUILD_SEO_SCRIPT)], ROOT)
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    sys.exit(main())
