"""build_cards.py — render the canonical card list to a single HTML deck.

Inputs:
    --content     path to xlsx/csv/md/json (see load_content.py)
    --background  path or URL to hero background
    --logo        optional path to logo PNG (will be inlined as data URL)
    --output      output HTML path
    --theme       optional override CSS path (default: assets/default_theme.css)
    --badge-style {cn,arabic,letter}  badge numbering scheme (default cn)
    --badge-prefix STRING             text before the number (default "作品")
    --page-title  STRING              <title> for the deck

The result is a single self-contained HTML file (background + logo embedded
as base64). Sections with empty arrays render as empty placeholders that
are hidden — so a sparse content row still produces a clean card.
"""
from __future__ import annotations

import argparse
import base64
import mimetypes
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

from load_content import load_content  # noqa: E402

CN_NUMS = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十']
LETTERS = list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')


def cn_num(n: int) -> str:
    return CN_NUMS[n - 1] if 1 <= n <= 10 else str(n)


def badge_text(n: int, style: str, prefix: str) -> str:
    if style == 'cn':
        return f'{prefix}{cn_num(n)}'
    if style == 'letter':
        return f'{prefix}{LETTERS[n - 1] if 1 <= n <= 26 else n}'
    return f'{prefix}{n}'


def file_to_data_url(path: str | Path) -> str:
    """Return data:<mime>;base64,<...> for a local file path, or the URL as-is."""
    s = str(path)
    if s.startswith(('http://', 'https://', 'data:')):
        return s
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or 'application/octet-stream'
    return f'data:{mime};base64,' + base64.b64encode(p.read_bytes()).decode()


def render_card(c: dict, seq: int, logo_url: str | None,
                badge_style: str = 'cn', badge_prefix: str = '作品') -> str:
    badge = badge_text(seq, badge_style, badge_prefix)

    def _li_pairs(pairs):
        return '\n'.join(
            f'          <li><strong>{p[0]}</strong>{p[1]}</li>'
            for p in pairs
        )

    pains_html = f"""
      <div class="section pain">
        <div class="section-title">现状与痛点</div>
        <ul>
{_li_pairs(c['pains'])}
        </ul>
      </div>""" if c.get('pains') else ''

    solutions_html = f"""
      <div class="section solution">
        <div class="section-title">解决方案</div>
        <ul>
{_li_pairs(c['solutions'])}
        </ul>
      </div>""" if c.get('solutions') else ''

    body_html = ''
    if pains_html or solutions_html:
        body_html = f'    <div class="card-body">{pains_html}{solutions_html}\n    </div>'

    if c.get('highlights'):
        tags = '\n'.join(
            f'        <span class="highlight-tag"><span class="dot"></span>{t}</span>'
            for t in c['highlights']
        )
        highlight_html = f"""
    <div class="highlight-bar">
      <div class="highlight-label">
        <span class="lbl-icon">✦</span>
        <span>方案亮点</span>
      </div>
      <div class="highlight-tags">
{tags}
      </div>
    </div>"""
    else:
        highlight_html = ''

    if c.get('kpis'):
        kpis = '\n'.join(
            f'      <div class="kpi-item"><div class="kpi-value">{k[0]}</div><div class="kpi-label">{k[1]}</div></div>'
            for k in c['kpis']
        )
        kpi_html = f"""
    <div class="kpi-row">
{kpis}
    </div>"""
    else:
        kpi_html = ''

    slogan_html = f"""
    <div class="subtitle-bar">
      {c['slogan']}
    </div>""" if c.get('slogan') else ''

    if c.get('tools'):
        tools = '\n'.join(
            f'      <span class="tool-tag">{t}</span>'
            for t in c['tools']
        )
        tools_html = f"""
    <div class="card-footer">
{tools}
    </div>"""
    else:
        tools_html = ''

    team_parts = []
    if c.get('members'):
        team_parts.append(
            f'<span><span class="icon">👥</span>队员：{c["members"]}</span>'
        )
    if c.get('dept'):
        team_parts.append(
            f'<span><span class="icon">🏢</span>{c["dept"]}</span>'
        )
    team_html = f'<div class="team-info">{"".join(team_parts)}</div>' if team_parts else ''

    logo_html = (
        f'  <div class="logo-bar"><img src="{logo_url}" alt="logo"></div>'
        if logo_url else ''
    )

    return f"""
<div class="card-wrap">
<div class="card">
{logo_html}
  <div class="card-content">
    <div class="title-block">
      <div class="badge">{badge}</div>
      <div class="card-title">{c['title']}</div>
      {team_html}
    </div>
{body_html}{highlight_html}{kpi_html}{slogan_html}{tools_html}
  </div>
</div>
</div>
"""


def build_html(cards, bg_url: str, logo_url: str | None,
               css_template: str, page_title: str = '宣传卡片',
               badge_style: str = 'cn', badge_prefix: str = '作品') -> str:
    css = css_template.replace('__BG_URL__', bg_url)
    body = '\n'.join(
        render_card(c, i + 1, logo_url, badge_style, badge_prefix)
        for i, c in enumerate(cards)
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{page_title}</title>
<style>{css}</style>
</head>
<body>
{body}
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description='Build promo cards HTML deck.')
    ap.add_argument('--content', required=True, help='xlsx/csv/md/json content source')
    ap.add_argument('--background', required=True, help='hero background image path or URL')
    ap.add_argument('--logo', help='optional logo image path or URL')
    ap.add_argument('--output', required=True, help='output HTML path')
    ap.add_argument('--theme', help='override CSS path (default: assets/default_theme.css)')
    ap.add_argument('--badge-style', default='cn', choices=['cn', 'arabic', 'letter'])
    ap.add_argument('--badge-prefix', default='作品')
    ap.add_argument('--page-title', default='宣传卡片')
    args = ap.parse_args()

    cards = load_content(args.content)
    print(f'Loaded {len(cards)} cards')

    bg_url = file_to_data_url(args.background)
    logo_url = file_to_data_url(args.logo) if args.logo else None

    css_path = Path(args.theme) if args.theme else (ROOT / 'assets' / 'default_theme.css')
    css_template = css_path.read_text(encoding='utf-8')

    html = build_html(cards, bg_url, logo_url, css_template,
                      page_title=args.page_title,
                      badge_style=args.badge_style,
                      badge_prefix=args.badge_prefix)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding='utf-8')
    print(f'Wrote {out} ({len(html):,} chars, {len(cards)} cards)')


if __name__ == '__main__':
    main()
