# Content schema

`scripts/load_content.py` accepts these source formats and normalizes every
row into a canonical dict. All keys are optional except `title`.

## Canonical card dict

```json
{
  "title":      "Project name (required)",
  "team_name":  "Team display name",
  "members":    "Member 1, Member 2, ...",
  "dept":       "Department",
  "pains":      [["Headline", "Description"], ...],
  "solutions":  [["Headline", "Description"], ...],
  "highlights": ["Tag 1", "Tag 2", ...],
  "kpis":       [["Value", "Label"], ...],
  "slogan":     "One-line tagline",
  "tools":      ["Tool 1", "Tool 2", ...]
}
```

## Accepted key aliases (case-insensitive)

| Canonical | Aliases |
| --- | --- |
| `title` | `title`, `name`, `project`, `作品名称`, `项目名称`, `名称` |
| `team_name` | `team`, `team_name`, `团队名`, `团队名称`, `队伍名称` |
| `members` | `members`, `成员`, `团队成员`, `队员` |
| `dept` | `dept`, `department`, `部门`, `所属部门`, `事业部` |
| `pains` | `pains`, `pain_points`, `痛点`, `现状与痛点`, `痛点与现状`, `问题` |
| `solutions` | `solutions`, `solution`, `解决方案`, `方案` |
| `highlights` | `highlights`, `features`, `亮点`, `方案亮点`, `特点` |
| `kpis` | `kpis`, `kpi`, `指标`, `数据`, `关键指标` |
| `slogan` | `slogan`, `tagline`, `口号`, `标语` |
| `tools` | `tools`, `stack`, `工具`, `使用工具` |

## Format examples

### JSON

```json
{
  "cards": [
    {
      "title": "Demo Project",
      "members": "Alice, Bob",
      "dept": "R&D",
      "pains": [
        ["Slow review", "Manual checks take 3 hours per case"],
        ["Inconsistent rules", "Each reviewer applies different standards"]
      ],
      "solutions": [["AI-first triage", "Auto-flag risky clauses"]],
      "highlights": ["Real-time scoring", "Audit log"],
      "kpis": [["80%", "time saved"], ["100%", "coverage"]],
      "slogan": "Review smarter, not harder",
      "tools": ["Feishu Bitable", "Aily"]
    }
  ]
}
```

### Excel / CSV

One row per card. Column headers may be any alias from the table above.
List-typed cells accept:

- JSON array literal: `[["Slow review","Manual checks…"], ["…","…"]]`
- Newline-separated lines with `Headline: description` pattern.
- Comma / `;` / `|` separated tags (for `highlights`, `tools`).

Example CSV cell for `pains`:
```
Slow review: Manual checks take 3 hours per case
Inconsistent rules: Each reviewer applies different standards
```

### Markdown

Two supported shapes:

**(a) GFM table** — first row = headers (use any aliases above).

```
| title | members | pains | solutions |
| --- | --- | --- | --- |
| Demo | Alice, Bob | Slow review: …; Inconsistent rules: … | AI-first triage: … |
```

**(b) Heading sections** — one `## Card title` block per card, with
`**Key:** value` lines.

```markdown
## Demo Project
**Members:** Alice, Bob
**Dept:** R&D
**Pains:**
- Slow review: Manual checks take 3 hours per case
- Inconsistent rules: Each reviewer applies different standards
**Solutions:**
- AI-first triage: Auto-flag risky clauses
**Highlights:** Real-time scoring; Audit log
**KPIs:**
- 80%: time saved
- 100%: coverage
**Slogan:** Review smarter, not harder
**Tools:** Feishu Bitable, Aily
```

## Field-level rules

- **`pains` / `solutions`** — each entry is `[headline, description]`. Headline is bold; description follows on the same line and ellipsizes when it overflows. Aim for **26–32 CJK chars** in the description for a clean single line at 1500×1000.
- **`highlights`** — short tag strings (8–12 chars works best). 4–6 entries fit comfortably.
- **`kpis`** — exactly 4 entries renders the cleanest 4-column row. Value top (large gradient text), label bottom.
- **`slogan`** — single line, < 30 CJK chars. Decorative left-quote sits in the gradient bar.
- **`tools`** — small chip row at the bottom. 3–5 entries works well.
