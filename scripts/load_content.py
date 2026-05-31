"""load_content.py — turn user-provided content (xlsx / csv / markdown / json)
into the canonical list of card dicts that scripts/build_cards.py expects.

Canonical card schema (all optional except `title`):
    {
        "title":      str,
        "team_name":  str,
        "members":    str,
        "dept":       str,
        "pains":      [[headline, description], ...],
        "solutions":  [[headline, description], ...],
        "highlights": [str, ...],
        "kpis":       [[value, label], ...],
        "slogan":     str,
        "tools":      [str, ...],
    }

Both English and Chinese column names are accepted (see KEY_MAP below).
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any, Iterable

# Map source-column / source-key → canonical key.
# Lowercase for matching; original case in source is fine.
KEY_MAP = {
    # title
    'title': 'title', '作品名称': 'title', '项目名称': 'title', '名称': 'title',
    'project': 'title', 'name': 'title',
    # team
    'team_name': 'team_name', '团队名': 'team_name', '团队名称': 'team_name',
    'team': 'team_name', '队伍名称': 'team_name',
    # members
    'members': 'members', '成员': 'members', '团队成员': 'members', '队员': 'members',
    # dept
    'dept': 'dept', 'department': 'dept', '部门': 'dept', '所属部门': 'dept', '事业部': 'dept',
    # pains
    'pains': 'pains', '痛点': 'pains', '现状与痛点': 'pains', '痛点与现状': 'pains',
    'pain_points': 'pains', '问题': 'pains',
    # solutions
    'solutions': 'solutions', '解决方案': 'solutions', '方案': 'solutions',
    'solution': 'solutions',
    # highlights
    'highlights': 'highlights', '亮点': 'highlights', '方案亮点': 'highlights',
    'features': 'highlights', '特点': 'highlights',
    # kpis
    'kpis': 'kpis', 'kpi': 'kpis', '指标': 'kpis', '数据': 'kpis', '关键指标': 'kpis',
    # slogan
    'slogan': 'slogan', '口号': 'slogan', '标语': 'slogan', 'tagline': 'slogan',
    # tools
    'tools': 'tools', '工具': 'tools', '使用工具': 'tools', 'stack': 'tools',
}


def _canon_key(k: str) -> str | None:
    if not k:
        return None
    return KEY_MAP.get(str(k).strip().lower())


# ---------- coercers ----------

def _coerce_list(v: Any) -> list[str]:
    """Accept list, JSON string, or delimited string."""
    if v is None or v == '':
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    if isinstance(v, str):
        s = v.strip()
        if s.startswith('['):
            try:
                return _coerce_list(json.loads(s))
            except Exception:
                pass
        # split on common delimiters: newline, ;, ；, |, comma (Chinese/English), pipe
        parts = re.split(r'[\n;；|｜,，、]+', s)
        return [p.strip() for p in parts if p.strip()]
    return [str(v).strip()]


def _coerce_pairs(v: Any) -> list[list[str]]:
    """Accept list-of-pairs, JSON, or "Headline: description" lines."""
    if v is None or v == '':
        return []
    if isinstance(v, list):
        out = []
        for item in v:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                out.append([str(item[0]).strip(), str(item[1]).strip()])
            elif isinstance(item, dict):
                # {'title':..., 'desc':...} or single-pair dict
                title = item.get('title') or item.get('headline') or item.get('标题')
                desc = item.get('desc') or item.get('description') or item.get('描述') or item.get('content')
                if title is None and len(item) == 1:
                    k, val = next(iter(item.items()))
                    title, desc = k, val
                out.append([str(title or '').strip(), str(desc or '').strip()])
            elif isinstance(item, str):
                out.append(_split_pair(item))
        return [p for p in out if any(p)]
    if isinstance(v, str):
        s = v.strip()
        if s.startswith('['):
            try:
                return _coerce_pairs(json.loads(s))
            except Exception:
                pass
        lines = re.split(r'[\n；;]+', s)
        return [_split_pair(line) for line in lines if line.strip()]
    return []


def _split_pair(line: str) -> list[str]:
    """Split 'Headline: description' or 'Headline – description'."""
    line = line.strip().lstrip('-•▸·*').strip()
    m = re.match(r'^(.{1,16}?)\s*[:：\-—–]\s*(.+)$', line)
    if m:
        return [m.group(1).strip(), m.group(2).strip()]
    return [line, '']


def _normalize_card(raw: dict[str, Any]) -> dict[str, Any]:
    """Map any-case/CJK keys → canonical keys, coerce types."""
    card: dict[str, Any] = {}
    for k, v in raw.items():
        canon = _canon_key(k)
        if not canon:
            continue
        card[canon] = v

    if 'title' not in card:
        return {}

    return {
        'title':      str(card.get('title', '')).strip(),
        'team_name':  str(card.get('team_name', '')).strip(),
        'members':    str(card.get('members', '')).strip(),
        'dept':       str(card.get('dept', '')).strip(),
        'pains':      _coerce_pairs(card.get('pains')),
        'solutions':  _coerce_pairs(card.get('solutions')),
        'highlights': _coerce_list(card.get('highlights')),
        'kpis':       _coerce_pairs(card.get('kpis')),
        'slogan':     str(card.get('slogan', '')).strip(),
        'tools':      _coerce_list(card.get('tools')),
    }


# ---------- loaders ----------

def _load_json(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(data, dict) and 'cards' in data:
        data = data['cards']
    if not isinstance(data, list):
        raise ValueError('JSON must be a list of cards or {"cards": [...]}')
    return data


def _load_csv(path: Path) -> list[dict]:
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def _load_xlsx(path: Path) -> list[dict]:
    try:
        from openpyxl import load_workbook
    except ImportError as e:
        raise SystemExit('openpyxl required for .xlsx: pip install --user --break-system-packages openpyxl') from e
    wb = load_workbook(path, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h).strip() if h is not None else '' for h in rows[0]]
    out = []
    for row in rows[1:]:
        if all(v is None or str(v).strip() == '' for v in row):
            continue
        out.append({headers[i]: row[i] for i in range(len(headers)) if i < len(row)})
    return out


def _load_markdown(path: Path) -> list[dict]:
    """Two supported MD shapes:
    (a) GitHub-flavored table whose header row contains the column keys.
    (b) A series of `## Card Title` sections with `**Key:** value` lines.
    """
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()

    # try table mode first
    for i, line in enumerate(lines):
        if line.strip().startswith('|') and i + 1 < len(lines) and re.match(r'^\s*\|?[\s:|-]+\|?\s*$', lines[i+1]):
            headers = [c.strip() for c in line.strip().strip('|').split('|')]
            rows = []
            for ln in lines[i+2:]:
                if not ln.strip().startswith('|'):
                    break
                cells = [c.strip() for c in ln.strip().strip('|').split('|')]
                if len(cells) < len(headers):
                    cells += [''] * (len(headers) - len(cells))
                rows.append({headers[k]: cells[k] for k in range(len(headers))})
            if rows:
                return rows

    # heading-section mode
    sections = re.split(r'^##\s+', text, flags=re.MULTILINE)
    out = []
    for section in sections[1:]:
        sec_lines = section.splitlines()
        title = sec_lines[0].strip()
        d = {'title': title}
        # state for collecting list-valued keys
        cur_key = None
        cur_buf: list[str] = []

        def flush():
            nonlocal cur_key, cur_buf
            if cur_key and cur_buf:
                d[cur_key] = '\n'.join(cur_buf).strip()
            cur_key, cur_buf = None, []

        for ln in sec_lines[1:]:
            m = re.match(r'^\s*[-*]?\s*\*\*([^*]+)\*\*\s*[:：]?\s*(.*)$', ln)
            if m:
                flush()
                cur_key = m.group(1).strip()
                rest = m.group(2).strip()
                if rest:
                    d[cur_key] = rest
                else:
                    cur_buf = []
            elif ln.strip().startswith(('-', '*', '•')):
                if cur_key:
                    cur_buf.append(ln.strip().lstrip('-*• ').strip())
            elif ln.strip():
                if cur_key and not d.get(cur_key):
                    cur_buf.append(ln.strip())
        flush()
        out.append(d)
    return out


def load_content(path: str | Path) -> list[dict]:
    """Dispatch by file extension. Returns list of canonical card dicts."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    ext = p.suffix.lower()
    if ext == '.json':
        raw = _load_json(p)
    elif ext == '.csv':
        raw = _load_csv(p)
    elif ext in {'.xlsx', '.xlsm'}:
        raw = _load_xlsx(p)
    elif ext in {'.md', '.markdown'}:
        raw = _load_markdown(p)
    else:
        raise ValueError(f'Unsupported content extension: {ext}')

    cards = []
    for r in raw:
        c = _normalize_card(r)
        if c.get('title'):
            cards.append(c)
    if not cards:
        raise ValueError(f'No cards parsed from {p}. Check column / key names.')
    return cards


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print('Usage: load_content.py <path>')
        sys.exit(1)
    cards = load_content(sys.argv[1])
    print(f'Loaded {len(cards)} cards')
    print(json.dumps(cards, ensure_ascii=False, indent=2))
