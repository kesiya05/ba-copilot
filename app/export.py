"""Turn a spec into a Markdown document."""


def to_markdown(title: str, spec: dict) -> str:
    out = [f"# {title}", "", spec["summary"], "", "## Requirements", "",
           "| ID | Requirement | Type | Priority |", "|---|---|---|---|"]
    for r in spec["requirements"]:
        text = r["text"].replace("|", "\\|")
        out.append(f"| {r['id']} | {text} | {r['type']} | {r['priority']} |")
    out += ["", "## User stories", ""]
    for s in spec["stories"]:
        out.append(f"**{s['requirement_id']}** {s['story']}")
        out += [f"- [ ] {c}" for c in s["criteria"]] + [""]
    out += ["## Decisions", ""] + [f"- {d}" for d in spec["decisions"]]
    out += ["", "## Action items", ""]
    out += [f"- {a['owner']}: {a['task']} {('(' + a['due'] + ')') if a['due'] else ''}".rstrip()
            for a in spec["actions"]]
    out += ["", "## Risks", ""] + [f"- {r}" for r in spec["risks"]]
    out += ["", "## Open questions", ""]
    out += [f"- {', '.join(i['refs'])}: {i['detail']}" for i in spec["issues"]]
    return "\n".join(out) + "\n"
