"""Give every generated report the vault's report shape (ADR-094, the report template in
`docs/Templates/Report-Template.md`).

A report script renders its usual markdown: frontmatter, a `# Title`, an opening paragraph saying
how it was measured, then its tables and `##` sections, then a `Related:` line. `shape_report`
rearranges that into Question · Method · Result · What we did about it without changing a word
of the rendered content: the opening paragraph becomes Method, everything after it becomes
Result (its `##` sections become `###`, their own subheadings one level lower), and sections
named in `method_sections` (such as Definitions) move under Method.
"""

import re

_SECTION = re.compile(r"^## (.+)$", re.M)


def shape_report(
    text: str, question: str, used_for: str, method_sections: tuple[str, ...] = ("Definitions",)
) -> str:
    if re.search(r"^## Question$", text, re.M):
        return text  # already shaped
    related = ""
    m = re.search(r"\n((?:Related:|Up:)[^\n]*)\s*\Z", text)
    if m:
        related, text = m.group(1), text[: m.start()]
    title = re.search(r"^# [^\n]*\n", text, re.M)
    if title is None:
        raise ValueError("a report needs a '# Title' line")
    top, body = text[: title.end()], text[title.end() :].strip("\n")

    first = _SECTION.search(body)
    cut = len(body) if first is None else first.start()
    intro, sections = body[:cut], body[cut:]
    paragraphs = [p for p in re.split(r"\n\s*\n", intro.strip("\n")) if p.strip()]
    method = paragraphs[:1]
    result = paragraphs[1:]
    for part in re.split(r"^## ", sections, flags=re.M)[1:]:
        heading, _, content = part.partition("\n")
        inner = re.sub(r"^(#{3,5}) ", r"#\1 ", content.strip("\n"), flags=re.M)  # nest one level
        block = f"### {heading.strip()}\n{inner}".rstrip()
        (method if heading.strip() in method_sections else result).append(block)

    out = [top.rstrip("\n"), "", "## Question", question, "", "## Method", "\n\n".join(method)]
    if result:
        out += ["", "## Result", "\n\n".join(result)]
    out += ["", "## What we did about it", used_for]
    if related:
        out += ["", related]
    return "\n".join(out) + "\n"
