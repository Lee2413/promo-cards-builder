"""export_assets.py — Playwright export for the promo card deck.

Modes:
    --deck     (default) screenshot each .card-wrap in the input HTML as a
               separate PNG, then build a 2-up PDF (2 cards per page).
    --single NAME  treat the input as a single-page document (e.g. cover) and
                   output NAME.png (+ optional NAME.pdf with --pdf).

Critical: PNG screenshots use an explicit clip={x:0,y:0,width:W,height:H}
rather than element bbox — bbox-based shots leak 1-2px of body background,
producing the dreaded "white edge". We also force `border-radius: 0` and
`box-shadow: none` on the rendered card so PNGs are perfectly rectangular.

Requirements:
    pip install --user --break-system-packages playwright
    python -m playwright install chromium
    (On sandboxed Linux missing libgbm.so.1, see references/playwright_setup.md)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


SQUARE_CARD_CSS = """
  html,body{margin:0;padding:0;background:#0b0f1a;overflow:hidden;}
  .single-holder{
    width:__W__px;height:__H__px;
    position:absolute;top:0;left:0;
    overflow:hidden;background:#0b0f1a;
  }
  .single-holder > *{
    width:100%!important;height:100%!important;
    aspect-ratio:auto!important;
    margin:0!important;padding:0!important;
    border-radius:0!important;
    box-shadow:none!important;
  }
  .single-holder .card,
  .single-holder .card-wrap{
    border-radius:0!important;
    box-shadow:none!important;
    margin:0!important;
    width:__W__px!important;
    height:__H__px!important;
  }
"""


def _extract_head(html: str) -> str:
    m = re.search(r'<head>(.*?)</head>', html, re.DOTALL | re.IGNORECASE)
    return m.group(1) if m else ''


def _extract_card_blocks(html: str) -> list[str]:
    """Balanced-div walker for <div class="card-wrap">…</div>. Falls back to .card."""
    def walk(pattern: re.Pattern):
        blocks = []
        for m in pattern.finditer(html):
            i = m.end()
            depth = 1
            while i < len(html) and depth > 0:
                nxt_open = html.find('<div', i)
                nxt_close = html.find('</div>', i)
                if nxt_close == -1:
                    break
                if nxt_open != -1 and nxt_open < nxt_close:
                    depth += 1
                    i = nxt_open + 4
                else:
                    depth -= 1
                    i = nxt_close + 6
            blocks.append(html[m.start():i])
        return blocks

    blocks = walk(re.compile(r'<div\s+class="card-wrap"[^>]*>'))
    if not blocks:
        blocks = walk(re.compile(r'<div\s+class="card"[^>]*>'))
    return blocks


def _single_card_doc(card_html: str, head_content: str, w: int, h: int) -> str:
    css = SQUARE_CARD_CSS.replace('__W__', str(w)).replace('__H__', str(h))
    return f"""<!doctype html><html><head>{head_content}
<style>{css}</style>
</head><body><div class="single-holder">{card_html}</div></body></html>"""


def _pdf_2up_doc(blocks: list[str], head_content: str, page_w: int, page_h: int) -> str:
    """`page_h` is the full PDF page height (2 cards stacked)."""
    half = page_h // 2
    css = f"""
  @page {{ size: {page_w}px {page_h}px; margin: 0; }}
  html,body{{margin:0;padding:0;background:#0b0f1a;}}
  .pdf-page{{
    width:{page_w}px;
    height:{page_h}px;
    display:flex;
    flex-direction:column;
    page-break-after: always;
    break-after: page;
    overflow:hidden;
    background:#0b0f1a;
  }}
  .pdf-page:last-child{{page-break-after:auto;}}
  .pdf-card{{
    width:{page_w}px;
    height:{half}px;
    overflow:hidden;
    background:#0b0f1a;
  }}
  .pdf-card > *{{
    width:100%!important;height:100%!important;
    aspect-ratio:auto!important;
    margin:0!important;padding:0!important;
    border-radius:0!important;
    box-shadow:none!important;
  }}
  .pdf-card .card,
  .pdf-card .card-wrap{{
    border-radius:0!important;
    box-shadow:none!important;
    margin:0!important;
    width:{page_w}px!important;
    height:{half}px!important;
  }}
"""
    sections = []
    for i in range(0, len(blocks), 2):
        pair = ''.join(f'<div class="pdf-card">{b}</div>' for b in blocks[i:i+2])
        sections.append(f'<section class="pdf-page">{pair}</section>')
    return f"""<!doctype html><html><head>{head_content}
<style>{css}</style>
</head><body>{''.join(sections)}</body></html>"""


def export_deck(html_path: Path, out_dir: Path,
                card_w: int = 1500, card_h: int = 1000,
                scale: int = 2, do_pdf_2up: bool = True):
    from playwright.sync_api import sync_playwright

    cards_dir = out_dir / 'cards'
    cards_dir.mkdir(parents=True, exist_ok=True)
    src = html_path.read_text(encoding='utf-8')
    head = _extract_head(src)
    blocks = _extract_card_blocks(src)
    print(f'Found {len(blocks)} card blocks')
    if not blocks:
        raise SystemExit('No cards found in HTML — check that card-wrap/card divs exist')

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={'width': card_w, 'height': card_h},
            device_scale_factor=scale,
        )

        for idx, block in enumerate(blocks, 1):
            page = ctx.new_page()
            tmp = out_dir / f'_tmp_card_{idx}.html'
            tmp.write_text(_single_card_doc(block, head, card_w, card_h), encoding='utf-8')
            page.goto(tmp.as_uri())
            page.wait_for_load_state('networkidle')
            out = cards_dir / f'card_{idx:02d}.png'
            page.screenshot(
                path=str(out),
                clip={'x': 0, 'y': 0, 'width': card_w, 'height': card_h},
                omit_background=False,
            )
            print(f'  saved {out.name}')
            page.close()
            tmp.unlink(missing_ok=True)

        if do_pdf_2up:
            page = ctx.new_page()
            pdf_html = out_dir / '_promo_cards_2up.html'
            pdf_w = card_w
            pdf_h = card_h * 2
            pdf_html.write_text(_pdf_2up_doc(blocks, head, pdf_w, pdf_h), encoding='utf-8')
            page.set_viewport_size({'width': pdf_w, 'height': pdf_h})
            page.goto(pdf_html.as_uri())
            page.wait_for_load_state('networkidle')
            pdf_out = out_dir / 'promo_cards_2up.pdf'
            page.pdf(
                path=str(pdf_out),
                width=f'{pdf_w}px',
                height=f'{pdf_h}px',
                print_background=True,
                margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'},
                prefer_css_page_size=True,
            )
            print(f'  saved {pdf_out.name}')
            pdf_html.unlink(missing_ok=True)
            page.close()
        browser.close()


def export_single(html_path: Path, out_dir: Path, name: str,
                  width: int, height: int, scale: int, do_pdf: bool):
    from playwright.sync_api import sync_playwright

    out_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={'width': width, 'height': height},
            device_scale_factor=scale,
        )
        page = ctx.new_page()
        page.goto(html_path.as_uri())
        page.wait_for_load_state('networkidle')
        png_out = out_dir / f'{name}.png'
        page.screenshot(
            path=str(png_out),
            clip={'x': 0, 'y': 0, 'width': width, 'height': height},
            omit_background=False,
        )
        print(f'  saved {png_out.name}')
        if do_pdf:
            pdf_out = out_dir / f'{name}.pdf'
            page.pdf(
                path=str(pdf_out),
                width=f'{width}px', height=f'{height}px',
                print_background=True,
                margin={'top': '0', 'bottom': '0', 'left': '0', 'right': '0'},
                prefer_css_page_size=True,
            )
            print(f'  saved {pdf_out.name}')
        browser.close()


def main():
    ap = argparse.ArgumentParser(description='Export promo card deck PNGs + PDF.')
    ap.add_argument('--html', required=True, help='input HTML to export')
    ap.add_argument('--out-dir', required=True, help='output directory')
    ap.add_argument('--card-width', type=int, default=1500)
    ap.add_argument('--card-height', type=int, default=1000)
    ap.add_argument('--scale', type=int, default=2, help='device pixel ratio (default 2)')
    ap.add_argument('--no-pdf-2up', dest='pdf_2up', action='store_false',
                    help='skip the 2-up PDF (deck mode only)')
    ap.add_argument('--single', help='export single-page HTML (e.g. "cover") instead of deck')
    ap.add_argument('--pdf', action='store_true', help='also emit PDF in --single mode')
    ap.set_defaults(pdf_2up=True)
    args = ap.parse_args()

    html_path = Path(args.html)
    out_dir = Path(args.out_dir)

    try:
        if args.single:
            export_single(html_path, out_dir, args.single,
                          args.card_width, args.card_height, args.scale, args.pdf)
        else:
            export_deck(html_path, out_dir,
                        args.card_width, args.card_height, args.scale, args.pdf_2up)
    except Exception as e:
        msg = str(e)
        if 'libgbm' in msg or 'libnss' in msg or 'libatk' in msg:
            print('\n[ERROR] Playwright is missing system libraries.', file=sys.stderr)
            print('See references/playwright_setup.md for the sandbox workaround.', file=sys.stderr)
        raise


if __name__ == '__main__':
    main()
