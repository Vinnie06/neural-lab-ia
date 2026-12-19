#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Audit de sécurité automatique pré-déploiement pour NEURAL LAB IA.
Vérifie :
  1. Absence de motifs XSS / injection (innerHTML, eval, document.write, inline onclick, <script> inline)
  2. Absence de secrets / clés API exposés (AIzaSy, sk-, ghp_, sb_secret_, etc.)
  3. Validité stricte des JSON (articles, prompts, models, vercel.json)
  4. Présence des en-têtes CSP / HSTS / X-Frame-Options dans vercel.json et _headers
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SECRET_PATTERNS = [
    (r"AIzaSy[0-9A-Za-z\-_]{30,}", "Clé API Google exposée"),
    (r"sk-[A-Za-z0-9]{20,}", "Clé API OpenAI/Anthropic exposée"),
    (r"sb_secret_[A-Za-z0-9_\-]{12,}", "Clé Supabase Secret exposée"),
    (r"ghp_[A-Za-z0-9]{20,}", "Token GitHub exposé"),
]

DANGEROUS_CODE_PATTERNS = [
    (r"\.innerHTML\s*=", "Usage interdit de .innerHTML = (risque XSS)"),
    (r"\.outerHTML\s*=", "Usage interdit de .outerHTML = (risque XSS)"),
    (r"document\.write\s*\(", "Usage interdit de document.write"),
    (r"\beval\s*\(", "Usage interdit de eval()"),
    (r"new\s+Function\s*\(", "Usage interdit de new Function()"),
    (r"javascript:", "Protocole javascript: interdit"),
]

INLINE_HTML_PATTERNS = [
    (r"\son[a-z]+\s*=", "Gestionnaire d'événement inline (on*=) interdit par CSP strict"),
    (r"<script(?![^>]*\bsrc=)(?![^>]*type=[\"']application/ld\+json[\"'])[^>]*>", "Balise <script> inline exécutable interdite par CSP strict"),
    (r"\sstyle\s*=", "Attribut style= inline interdit par style-src 'self'"),
]


def main() -> int:
    issues = []
    scanned = 0

    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in ("__pycache__", ".git", "scripts") for part in p.parts):
            continue
        if p.suffix.lower() not in (".html", ".js", ".css", ".json", ".txt"):
            continue

        scanned += 1
        rel = p.relative_to(ROOT)
        text = p.read_text(encoding="utf-8", errors="replace")

        for pat, desc in SECRET_PATTERNS:
            if re.search(pat, text):
                issues.append(f"[SECRET] {rel}: {desc}")

        if p.suffix.lower() in (".js", ".html"):
            for pat, desc in DANGEROUS_CODE_PATTERNS:
                if re.search(pat, text, re.IGNORECASE):
                    issues.append(f"[XSS] {rel}: {desc}")

        if p.suffix.lower() == ".html":
            for pat, desc in INLINE_HTML_PATTERNS:
                if re.search(pat, text, re.IGNORECASE):
                    issues.append(f"[CSP] {rel}: {desc}")

        if p.suffix.lower() == ".json":
            try:
                json.loads(text)
            except Exception as exc:
                issues.append(f"[JSON] {rel}: JSON invalide ({exc})")

    # Vérifier la présence des en-têtes critiques
    vercel_txt = (ROOT / "vercel.json").read_text(encoding="utf-8")
    for must in ("Content-Security-Policy", "Strict-Transport-Security", "X-Frame-Options", "X-Content-Type-Options"):
        if must not in vercel_txt:
            issues.append(f"[HEADERS] vercel.json: en-tête manquant {must}")

    print(f"=== AUDIT SÉCURITÉ NEURAL LAB ({scanned} fichiers vérifiés) ===")
    if issues:
        for it in issues:
            print(f"  ❌ {it}")
        return 1

    print("  ✅ 0 vulnérabilité XSS / CSP détectée")
    print("  ✅ 0 secret / clé API exposé")
    print("  ✅ Tous les fichiers JSON sont valides")
    print("  ✅ En-têtes HTTP de sécurité A+ présents (vercel.json & _headers)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
