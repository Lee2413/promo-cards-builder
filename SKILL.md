---
name: promo-cards-builder
description: Build a polished set of HTML promotional / award cards (3:2 aspect ratio, dark purple-indigo theme) from a user-provided background image and structured content (Excel / CSV / Markdown / JSON), then export every card to PNG and assemble a 2-up PDF, with an optional A4-portrait cover page. Use this skill whenever the user wants to produce a "宣传卡片 / 决赛作品集 / award showcase / promo deck / poster set / 多页卡片海报" from a list of projects, teams, or items — even if they don't explicitly say "skill". Trigger phrases include "做一套宣传卡 / 生成卡片海报 / 决赛作品集 / 把这份名单做成卡片 / build promo cards / award card deck / card-style HTML poster". The user usually supplies (1) a hero background image (and optional logo), and (2) a content source listing N items each with title / team / members / dept / pains / solutions / highlights / KPIs / slogan / tools. Output is a self-contained HTML + N PNGs + a 2-up PDF.
---

# Promo Cards Builder

Turn a background image + a content document into a complete deck of award / promo cards.

## What you get
- `promo_cards.html` — single self-contained HTML with all N cards
- `cards/card_XX.png` — one PNG per card (default 1500×1000, 3:2)
- `promo_cards_2up.pdf` — PDF with 2 cards per page
- Optional `cover.png` / `cover.pdf` — A4-portrait cover page

## When to invoke
Any request that fits the pattern: *"here is a background image + a list of N items, make me a deck of styled HTML cards and export them"*. Common Chinese cues: "宣传卡 / 海报集 / 作品集 / 决赛作品 / 卡片化展示". English cues: "promo cards / award cards / poster deck / card-style summary".

## Workflow

### 1. Gather inputs
Ask the user (only for the ones they haven't already provided):
- **Background image** (required) — path or URL to a hero image. Ideally 3:2 or wider.
- **Logo** (optional) — typically a PNG with dark or transparent background. If the logo is on a dark background, the skill can key it transparent.
- **Content source** (required) — Excel (`.xlsx`), CSV, Markdown table, or JSON listing the cards.
- **Cover** (optional) — main title + subtitle for an A4-portrait cover page.
- **Branding tweaks** (optional) — primary accent color, gold accent color, language.

If any of these is ambiguous, ask once, then proceed.

### 2. Prepare assets
- If the user provides a logo on a dark background and wants it to sit on the card without a hard rectangle, run `scripts/process_logo.py --input LOGO --output assets/logo.png --mode transparent-bg`. This uses luminance-based alpha keying (`lum < 50` → transparent).
- Inspect the background. If it is 16:9 but the user wants 3:2 (e.g., for the cover), they may need an asymmetric crop — refer to `scripts/build_cover.py --help`.

### 3. Normalize content
Use `scripts/load_content.py` to load any supported source into the canonical list-of-dicts. Each card supports these fields (all optional except `title`):

```json
{
  "title": "Project name (required)",
  "team_name": "Team",
  "members": "Member 1, Member 2, ...",
  "dept": "Department",
  "pains":      [["Headline 1", "Description"], ...],
  "solutions":  [["Headline 1", "Description"], ...],
  "highlights": ["Tag 1", "Tag 2", ...],
  "kpis":       [["Value", "Label"], ...],
  "slogan":     "One-line tagline",
  "tools":      ["Tool 1", "Tool 2", ...]
}
```

Both English and Chinese keys are accepted (`title` or `作品名称`, `pains` or `痛点`, etc.). See `references/content_schema.md` for the full schema.

### 4. Build the deck HTML
```bash
python3 scripts/build_cards.py \
  --content   /path/to/content.xlsx \
  --background /path/to/bg.jpg \
  --logo       /path/to/logo.png \
  --output     output/promo_cards.html
```

Notes:
- Background & logo are embedded as base64 → HTML is fully portable.
- Cards default to **3:2** with **square corners** (`border-radius: 0`).
- Top-left badge shows `作品一 / 作品二 / ... / 作品十` (CN numerals). Override with `--badge-prefix` and `--badge-style {cn,arabic,letter}`.
- Sections with empty arrays are hidden, so a sparse content row still renders cleanly.

### 5. Export PNGs + PDF
```bash
python3 scripts/export_assets.py \
  --html    output/promo_cards.html \
  --out-dir output \
  --pdf-2up
```

This produces `output/cards/card_01.png` … `card_NN.png` and `output/promo_cards_2up.pdf`. The screenshots use **exact viewport clipping** (no element bounding box) — that's the only way to eliminate the sub-pixel white edges that bbox-based screenshots produce.

If Playwright complains about `libgbm.so.1`, see `references/playwright_setup.md`.

### 6. Optional cover
```bash
python3 scripts/build_cover.py \
  --background /path/to/bg.jpg \
  --logo       /path/to/logo.png \
  --title      "主标题" \
  --subtitle   "副标题" \
  --output     output/cover.html

python3 scripts/export_assets.py \
  --html   output/cover.html \
  --out-dir output \
  --single cover \
  --pdf
```

The cover defaults to **A4 portrait (1488×2105 @ ~180dpi)**. The background uses `<img width:100%>` + `transform: scaleY(1.28)` (capped at 1.4) so it fills more page height **without distorting any subject in the image horizontally**.

### 7. Deliver
Hand the user:
- The HTML file (so they can re-render at any size in a browser)
- The folder of PNGs
- The 2-up PDF
- (Optional) the cover PNG/PDF
Upload via the runtime `upload_file` tool so the user gets shareable links.

## Design conventions
- Dark base (`#0b0f1a`) with purple→indigo gradient overlay (`rgba(8,8,30,.90)` → `rgba(10,8,35,.62)`)
- Title in silver gradient (`#fff → #c9d4ff`)
- Badge in purple gradient (`#5b6cff → #8b5cf6`), text centered
- All sizing in `cqw` (container query units) so the same card renders crisp from 700px to 3000px wide
- 3:2 aspect ratio is fixed; never use 4:3 or 16:9 for these cards

## Common pitfalls
- **Don't use shell `sed` / `cat` heredocs to edit the templates** — CJK + f-strings + escaping conspire to mangle quotes. Use the `Write` / `Edit` tools.
- **Don't fall back to element-bbox screenshots** — they leak 1–2 px of body background. Always pass an explicit `clip={x:0,y:0,width:W,height:H}` to Playwright.
- **Don't scale the background horizontally** to "fill" the page — it stretches faces / sculptures / logos. Use `width:100%` + bounded `scaleY` instead.
- **Don't put the badge text directly on the card** — it must sit inside the purple gradient box with `display:flex; justify-content:center; align-items:center`.

## Asset / script index
| File | Purpose |
| --- | --- |
| `assets/default_theme.css` | The baked CSS template (contains `__BG_URL__` placeholder) |
| `scripts/load_content.py` | Multi-format → canonical content list |
| `scripts/process_logo.py` | Dark-bg logo → transparent PNG |
| `scripts/build_cards.py` | Content + bg + logo → deck HTML |
| `scripts/build_cover.py` | A4-portrait cover HTML |
| `scripts/export_assets.py` | Playwright PNG + 2-up PDF export |
| `references/content_schema.md` | Full content schema documentation |
| `references/playwright_setup.md` | libgbm.so.1 workaround for sandboxed Linux |
