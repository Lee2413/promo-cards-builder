"""build_cover.py — render an A4-portrait cover page sharing the hero artwork.

Design:
- A4 portrait at ~180 dpi → 1488 × 2105 px (override with --width/--height)
- Background as <img width:100%> so we never horizontally distort subjects.
- transform: scaleY(N) (default 1.28, capped at 1.4) gently fills the page
  vertically without cropping the subject in the bg.
- Logo top-left at natural aspect ratio, default 630px wide (~1.5x of older 420).
- Title (silver gradient) + subtitle (gold gradient), centered vertically.

CLI:
    python3 build_cover.py \
      --background path/to/bg.jpg \
      --logo       path/to/logo.png \
      --title      "百饮飞书效率先锋大赛" \
      --subtitle   "决赛10强优秀作品集" \
      --output     output/cover.html
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from build_cards import file_to_data_url  # noqa: E402


def build_cover_html(bg_url: str, logo_url: str | None,
                     title_main: str, title_sub: str,
                     width: int = 1488, height: int = 2105,
                     logo_width: int = 630, scale_y: float = 1.28,
                     bg_position: str = 'center') -> str:
    scale_y = max(1.0, min(scale_y, 1.4))
    logo_html = (
        f'<img class="logo" src="{logo_url}" alt="logo">' if logo_url else ''
    )
    sub_html = (
        f'<div class="title-sub">{title_sub}</div>' if title_sub else ''
    )

    return f"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
  @page {{ size: {width}px {height}px; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width:{width}px; height:{height}px; background:#0b0f1a; overflow:hidden; }}
  .cover {{
    position: relative;
    width:{width}px; height:{height}px;
    background-color: #0b0f1a;
    overflow: hidden;
  }}
  .bg {{
    position: absolute;
    top: 50%; left: 50%;
    width: 100%;
    height: auto;
    transform: translate(-50%, -50%) scaleY({scale_y});
    transform-origin: {bg_position};
    z-index: 0;
    user-select: none;
    pointer-events: none;
  }}
  .cover::before {{
    content: '';
    position: absolute; inset: 0;
    background:
      linear-gradient(180deg,
        rgba(8,12,30,0.55) 0%,
        rgba(8,12,30,0.05) 22%,
        rgba(8,12,30,0.05) 75%,
        rgba(8,12,30,0.55) 100%);
    z-index: 1;
    pointer-events: none;
  }}
  .logo {{
    position: absolute;
    top: 80px; left: 80px;
    width: {logo_width}px;
    height: auto;
    z-index: 5;
    opacity: 0.96;
    filter: drop-shadow(0 4px 14px rgba(0,0,0,0.45));
  }}
  .title-block {{
    position: absolute;
    left: 0; right: 0;
    top: 50%;
    transform: translateY(-50%);
    z-index: 4;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 52px;
    padding: 0 60px;
  }}
  .title-main {{
    font-family: 'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif;
    font-size: 124px;
    font-weight: 900;
    letter-spacing: 8px;
    line-height: 1.1;
    text-align: center;
    background: linear-gradient(180deg, #ffffff 0%, #d9e6ff 35%, #8aa7e8 70%, #b9c8f0 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-shadow: 0 4px 18px rgba(80,120,255,0.45);
    filter: drop-shadow(0 6px 22px rgba(80,120,255,0.35));
  }}
  .title-sub {{
    font-family: 'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif;
    font-size: 100px;
    font-weight: 900;
    letter-spacing: 6px;
    line-height: 1.18;
    text-align: center;
    background: linear-gradient(180deg, #fff2b8 0%, #f5d27a 32%, #c89236 68%, #f5d27a 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    filter: drop-shadow(0 4px 16px rgba(200,150,40,0.45));
  }}
</style></head>
<body>
  <div class="cover">
    <img class="bg" src="{bg_url}" alt="">
    {logo_html}
    <div class="title-block">
      <div class="title-main">{title_main}</div>
      {sub_html}
    </div>
  </div>
</body></html>"""


def main():
    ap = argparse.ArgumentParser(description='A4-portrait cover page builder.')
    ap.add_argument('--background', required=True)
    ap.add_argument('--logo')
    ap.add_argument('--title', required=True, help='Main title')
    ap.add_argument('--subtitle', default='', help='Sub title (gold)')
    ap.add_argument('--output', required=True)
    ap.add_argument('--width', type=int, default=1488)
    ap.add_argument('--height', type=int, default=2105)
    ap.add_argument('--logo-width', type=int, default=630)
    ap.add_argument('--scale-y', type=float, default=1.28,
                    help='Vertical fill multiplier for the bg (max 1.4)')
    ap.add_argument('--bg-position', default='center')
    args = ap.parse_args()

    bg_url = file_to_data_url(args.background)
    logo_url = file_to_data_url(args.logo) if args.logo else None

    html = build_cover_html(
        bg_url, logo_url, args.title, args.subtitle,
        width=args.width, height=args.height,
        logo_width=args.logo_width, scale_y=args.scale_y,
        bg_position=args.bg_position,
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding='utf-8')
    print(f'Wrote {out} ({args.width}x{args.height}, scale_y={min(args.scale_y, 1.4)})')


if __name__ == '__main__':
    main()
