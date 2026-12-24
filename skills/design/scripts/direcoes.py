#!/usr/bin/env python3
"""Turn a product description into 3 different visual directions (stdlib only).

Usage:
  direcoes.py "agenda para salão de beleza, elegante"

Each direction has a style, a palette named after our design tokens and a font
pair; all three differ. The output is meant to be pasted into the DESIGN.md
frontmatter. Portuguese and English queries, no network.

The files in ../data are a cut of ui-ux-pro-max (MIT, Copyright (c) 2024 Next
Level Builder); see ../THIRD_PARTY.md.
"""
import argparse
import csv
import functools
import math
import os
import re
import sys
import unicodedata

from tokens_to_css import contrast_ratio

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
COLUMNS = {
    "products": ("Product Type", "Keywords", "Primary Style Recommendation",
                 "Secondary Styles"),
    "colors": ("Product Type", "Primary", "Secondary", "Background",
               "Foreground", "Muted Foreground", "Border", "Destructive"),
    "typography": ("Font Pairing Name", "Category", "Heading Font",
                   "Body Font", "Mood/Style Keywords", "Best For"),
    "styles": ("Style Category", "Keywords", "Do Not Use For", "Aliases",
               "Preferred Mode"),
}
TOKENS = (("primary", "Primary"), ("secondary", "Secondary"),
          ("surface", "Background"), ("text", "Foreground"),
          ("error", "Destructive"), ("muted", "Muted Foreground"),
          ("border", "Border"))
# used in this order when the query does not give 3 of its own
NEUTRAL_PRODUCTS = ("SaaS (General)", "B2B Service", "Productivity Tool",
                    "Knowledge Base/Documentation")
NEUTRAL_STYLES = ("Minimalism & Swiss Style", "Flat Design",
                  "Soft UI Evolution", "Accessible & Ethical")
NEUTRAL_FONTS = ("Minimal Swiss", "Modern Professional", "Friendly SaaS",
                 "Geometric Modern")
# pairs for one script or language only, unless the query names it
LANGUAGES = ("vietnamese", "japanese", "korean", "chinese", "arabic", "thai",
             "hebrew")

STOP = set("a an and app as com da das de do dos e em for in meu minha my na "
           "no o of on online os page para platform por service sistema site "
           "software system the to tool um uma website with sem que ao nao "
           "mais".split())

# Portuguese (no accents, singular) -> English words found in the data
BUSINESS = {
    "salao": "salon beauty", "beleza": "beauty", "barbearia": "salon beauty",
    "cabeleireiro": "salon beauty", "manicure": "salon beauty",
    "estetica": "beauty aesthetic", "spa": "spa", "clinica": "clinic medical",
    "medico": "medical", "medica": "medical", "consultorio": "clinic medical",
    "saude": "health healthcare medical", "dentista": "dental",
    "odontologia": "dental", "odontologica": "dental",
    "odontologico": "dental", "veterinaria": "veterinary pet",
    "veterinario": "veterinary pet", "petshop": "pet veterinary",
    "farmacia": "pharmacy drug", "agenda": "booking appointment calendar",
    "agendamento": "booking appointment schedule", "reserva": "reservation booking",
    "loja": "ecommerce", "cachorro": "pet", "gato": "pet", "dog": "pet",
    "mercado": "grocery marketplace",
    "restaurante": "restaurant food", "lanchonete": "restaurant food",
    "pizzaria": "restaurant food", "padaria": "bakery cafe", "cafeteria": "cafe",
    "delivery": "delivery food", "academia": "gym fitness", "treino": "workout",
    "imobiliaria": "estate property", "imovel": "estate property",
    "imoveis": "estate property", "oficina": "automotive car",
    "mecanica": "automotive", "carro": "car automotive",
    "escola": "school education", "curso": "course learning",
    "aula": "learning education", "financa": "finance fintech",
    "financeiro": "financial finance", "banco": "banking",
    "contabilidade": "accounting invoice", "fatura": "invoice billing",
    "estoque": "inventory stock", "painel": "dashboard analytics",
    "relatorio": "analytics dashboard", "vendas": "sales crm",
    "cliente": "crm client", "advogado": "legal law",
    "advocacia": "legal law", "juridico": "legal", "hotel": "hotel hospitality",
    "pousada": "hotel hospitality", "viagem": "travel", "turismo": "tourism",
    "casamento": "wedding", "evento": "event", "igreja": "church",
    "ong": "nonprofit charity", "floricultura": "florist flower",
    "fotografia": "photography photo", "fotografo": "photography photo",
    "agencia": "agency", "marketing": "marketing", "obra": "construction",
    "construtora": "construction", "entrega": "delivery logistics",
    "noticia": "news", "jogo": "game", "musica": "music",
    "crianca": "kids children", "infantil": "kids children",
}
MOODS = {
    "elegante": "elegant", "sofisticado": "sophisticated", "luxo": "luxury",
    "luxuoso": "luxury", "moderno": "modern", "moderna": "modern",
    "minimalista": "minimal", "simples": "simple", "limpo": "clean",
    "escuro": "dark", "escura": "dark", "claro": "light",
    "noturno": "dark", "noturna": "dark", "noite": "dark",
    "divertido": "playful fun", "divertida": "playful fun",
    "alegre": "playful vibrant", "colorido": "vibrant colorful",
    "vibrante": "vibrant", "calmo": "calm", "suave": "soft",
    "profissional": "professional", "serio": "corporate",
    "acolhedor": "friendly warm", "ousado": "bold", "natural": "organic",
    "retro": "retro", "vintage": "vintage", "tecnologico": "tech",
    "futurista": "futuristic",
}


class DataError(ValueError):
    pass


@functools.lru_cache(maxsize=None)
def words(text):
    """Lowercase, accent-free words; a plural `s` is dropped."""
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss")
            else w for w in re.findall(r"[a-z0-9]+", plain)]


def _keyed(table):
    return {words(k)[0]: words(v) for k, v in table.items()}


def read_query(text):
    """Return (business, mood): one list of alternative terms per word."""
    business_map, mood_map = _keyed(BUSINESS), _keyed(MOODS)
    moods = set(words(" ".join(MOODS.values())))
    stop = set(words(" ".join(STOP)))
    business, mood = [], []
    for word in words(text):
        if word in mood_map:
            mood.append(mood_map[word])
        elif word in moods:
            mood.append([word])
        elif word in business_map:
            business.append(business_map[word])
        elif word not in stop:
            business.append([word])
    return business, mood


def load(data_dir):
    tables = {}
    for name, columns in COLUMNS.items():
        path = os.path.join(data_dir, name + ".csv")
        try:
            with open(path, encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
        except (OSError, UnicodeError, csv.Error) as exc:
            raise DataError("cannot read data file %s: %s" % (path, exc))
        if not rows or any(row.get(c) is None for row in rows for c in columns):
            raise DataError("broken data file %s: needs rows with the columns %s"
                            % (path, ", ".join(columns)))
        tables[name] = rows
    return tables


def rank(rows, query, fields):
    """Return [(score, row)], best first; `fields` is {column: weight}.

    Rare terms weigh more; each query word counts once per column, whatever the
    number of its alternatives.
    """
    docs = [{c: set(words(row[c])) for c in fields} for row in rows]
    seen = {}
    for doc in docs:
        for term in set().union(*doc.values()):
            seen[term] = seen.get(term, 0) + 1

    def score(doc):
        return sum(
            weight * max([math.log(1 + len(docs) / seen[t])
                          for t in alternatives if t in doc[column]] or [0])
            for alternatives in query
            for column, weight in fields.items())

    scored = [(score(doc), i) for i, doc in enumerate(docs)]
    return [(s, rows[i]) for s, i in sorted(scored, key=lambda p: (-p[0], p[1]))]


def unique(items):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
    return out


def named(rows, column, names):
    index = {row[column]: row for row in rows}
    return [index[n] for n in names if n in index]


def is_dark(colors):
    ratio = contrast_ratio(colors["Background"], "#000000")
    return ratio is not None and ratio < 4.5


def style_candidates(tables, products, mood):
    """Styles by preference: mood, then the products' own picks, then neutral."""
    styles = tables["styles"]
    by_name = {}
    for style in styles:
        for name in [style["Style Category"]] + style["Aliases"].split("|"):
            by_name.setdefault(tuple(words(name)), style)
    picks = []
    for product in products:
        names = (product["Primary Style Recommendation"].split("+")
                 + product["Secondary Styles"].split(","))
        picks += [by_name[k] for k in (tuple(words(n)) for n in names)
                  if k in by_name]
    moody = [s for score, s in rank(styles, mood, {"Style Category": 3,
                                                   "Aliases": 2, "Keywords": 1})
             if score > 0]
    # the best product's first pick stays first; a mood takes the next places
    return unique(picks[:1] + moody[:2] + picks
                  + named(styles, "Style Category", NEUTRAL_STYLES) + styles)


def font_candidates(tables, business, mood, product, style, asked):
    rows = [r for r in tables["typography"]
            if not any(lang in words(r["Font Pairing Name"])
                       and lang not in asked for lang in LANGUAGES)]
    query = (business + mood * 2
             + [[w] for w in words(style["Style Category"])]
             + [[w] for w in words(product) if w not in STOP])
    scored = rank(rows, query, {"Font Pairing Name": 1,
                                "Mood/Style Keywords": 2, "Best For": 1})
    return ([r for score, r in scored if score > 0]
            + named(rows, "Font Pairing Name", NEUTRAL_FONTS) + rows)


def directions(tables, text):
    """Return (matched product names, list of 3 (product, colors, style, font))."""
    business, mood = read_query(text)
    matched = [p for score, p in rank(tables["products"], business,
                                      {"Product Type": 3, "Keywords": 1})
               if score > 0]
    neutral = named(tables["products"], "Product Type", NEUTRAL_PRODUCTS)
    pool = unique(matched + neutral + tables["products"])
    palette_of = {r["Product Type"]: r for r in tables["colors"]}

    dark_asked = any("dark" in terms for terms in mood)
    if dark_asked:  # dark palettes first; the sort keeps the order inside each half
        pool.sort(key=lambda p: not (p["Product Type"] in palette_of
                                     and is_dark(palette_of[p["Product Type"]])))

    palettes, primaries = [], set()
    for product in pool:
        colors = palette_of.get(product["Product Type"])
        if colors and colors["Primary"].upper() not in primaries:
            primaries.add(colors["Primary"].upper())
            palettes.append((product["Product Type"], colors))
        if len(palettes) == 3:
            break

    candidates = style_candidates(tables, matched[:3] or neutral, mood)
    asked = set(words(text))
    out, used_styles, used_fonts = [], [], set()
    for product, colors in palettes:
        style = next((s for s in candidates if s not in used_styles
                      and (s["Preferred Mode"] != "dark" or is_dark(colors))),
                     None)
        if style is None:
            break
        font = next((f for f in font_candidates(tables, business, mood, product,
                                                style, asked)
                     if f["Heading Font"] not in used_fonts), None)
        if font is None:
            break
        used_styles.append(style)
        used_fonts.add(font["Heading Font"])
        out.append((product, colors, style, font))
    if len(out) < 3:
        raise DataError("broken data: not enough different styles, palettes and "
                        "fonts for 3 directions")
    return [p["Product Type"] for p in matched[:3]], out


def clip(text, limit):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 3].rstrip(" ,") + "..."


def stack(font, category_part, name):
    kinds = words(category_part)
    # the data tags a few sans pairs as mono, so the font name decides
    if {"mono", "code"} & set(words(name)):
        end = "ui-monospace, monospace"
    elif "script" in kinds or "handwritten" in kinds:
        end = "cursive"
    elif "serif" in kinds and "sans" not in kinds + words(name):
        end = "Georgia, serif"
    else:
        end = "system-ui, sans-serif"
    return "'\"%s\", %s'" % (font, end)


def contrast_note(colors):
    notes = []
    for label, one, two in (("text/surface", "Foreground", "Background"),
                            ("surface/primary", "Background", "Primary")):
        ratio = contrast_ratio(colors[one], colors[two])
        if ratio is None:
            notes.append("%s not checked" % label)
        else:
            notes.append("%s %.2f:1%s" % (label, ratio, " WARNING below 4.5"
                                          if ratio < 4.5 else ""))
    return "  # contrast: " + "; ".join(notes)


def render(text, matched, chosen):
    asked = clip(text, 100)
    if matched:
        lines = ['product match for "%s": %s' % (asked, ", ".join(matched))]
    else:
        lines = ['no product match for "%s"; generic directions' % asked]
    lines.append("Named fonts show only if installed (no web font is loaded); "
                 "otherwise the fallback does.")
    if (any("dark" in terms for terms in read_query(text)[1])
            and not all(is_dark(colors) for _, colors, _, _ in chosen)):
        lines.append("Dark was asked, but no dark palette was found for every direction.")
    for no, (product, colors, style, font) in enumerate(chosen, 1):
        parts = font["Category"].split("+")
        lines += ["", "## Direction %d: %s" % (no, style["Style Category"]),
                  "traits: " + clip(style["Keywords"], 160)]
        if style["Do Not Use For"].strip():
            lines.append("do not use for: " + clip(style["Do Not Use For"], 160))
        lines += ["palette from: " + product, "colors:", contrast_note(colors)]
        lines += ['  %s: "%s"' % (token, colors[column])
                  for token, column in TOKENS if colors[column].strip()]
        lines.append("typography:")
        for role, column, part in (("heading", "Heading Font", parts[0]),
                                   ("body", "Body Font",
                                    parts[1] if len(parts) > 1 else parts[0])):
            lines += ["  %s:" % role, "    fontFamily: "
                      + stack(font[column], part, font[column])]
    return "\n".join(lines)


def main(argv=None, data_dir=DATA):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("query", nargs="+", help="product, audience, mood words")
    text = " ".join(ap.parse_args(argv).query).strip()
    if not words(text):
        ap.error("the query is empty")
    try:
        matched, chosen = directions(load(data_dir), text)
    except DataError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    out = render(text, matched, chosen) + "\n"
    # a Windows console may not be able to show every character of the query
    enc = sys.stdout.encoding or "utf-8"
    sys.stdout.write(out.encode(enc, "replace").decode(enc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
