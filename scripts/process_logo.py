"""process_logo.py — turn a dark-background raster logo into a transparent PNG
suitable for placing on the dark card.

Uses luminance-based alpha keying: pixels darker than `bg_max_lum` become fully
transparent; pixels in the transition band (`bg_max_lum` … `transition_max_lum`)
get a graduated alpha; brighter pixels are kept opaque (with their original
white-ish color).

CLI:
    python3 process_logo.py --input LOGO.png --output assets/logo.png \
        --mode {auto,transparent-bg,keep}
"""
from __future__ import annotations

import argparse
from pathlib import Path


def _luminance_to_alpha(img, bg_max_lum: int = 50, transition_max_lum: int = 120):
    """Return a new RGBA image where dark pixels become transparent."""
    from PIL import Image

    img = img.convert('RGBA')
    px = img.load()
    w, h = img.size
    span = max(1, transition_max_lum - bg_max_lum)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if lum < bg_max_lum:
                px[x, y] = (0, 0, 0, 0)
            elif lum < transition_max_lum:
                alpha = int(255 * (lum - bg_max_lum) / span)
                # bias toward white for non-dark pixels (typical logo colors)
                nr = min(255, int(r + (255 - r) * 0.15))
                ng = min(255, int(g + (255 - g) * 0.15))
                nb = min(255, int(b + (255 - b) * 0.15))
                px[x, y] = (nr, ng, nb, alpha)
            else:
                px[x, y] = (r, g, b, a)
    return img


def process(input_path: Path, output_path: Path, mode: str = 'auto'):
    from PIL import Image

    src = Image.open(input_path)
    if mode == 'keep':
        src.save(output_path)
        return output_path

    if mode == 'auto':
        # heuristic: if image already has a usable alpha channel, just copy
        if src.mode == 'RGBA':
            alpha = src.split()[-1]
            mn, mx = alpha.getextrema()
            if mn == 0:
                src.save(output_path)
                return output_path
        mode = 'transparent-bg'

    if mode == 'transparent-bg':
        out = _luminance_to_alpha(src)
        out.save(output_path)
        return output_path

    raise ValueError(f'Unknown mode: {mode}')


def main():
    ap = argparse.ArgumentParser(description='Logo background remover (luminance key).')
    ap.add_argument('--input', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--mode', default='auto',
                    choices=['auto', 'transparent-bg', 'keep'])
    args = ap.parse_args()
    out = process(Path(args.input), Path(args.output), args.mode)
    print(f'Wrote {out}')


if __name__ == '__main__':
    main()
