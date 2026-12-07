"""MkDocs hooks: keep DM-only material off the public site.

- Story/ is left out by `exclude_docs` in mkdocs.yml (session plans, handouts, scenes).
- A note with `publish: false` in its frontmatter is left out whole.
- A callout whose title starts with "Behind the screen" is cut from every page, e.g.
      > [!warning] Behind the screen
      > The secret...
  Everything else on the page is published as usual. These stay visible in Obsidian.
"""
import re

SECRET = re.compile(r"^\s*>\s*\[!\w+\][-+]?\s*Behind the screen", re.I)
SECRET_ADMONITION = re.compile(r'^(\s*)(!!!|\?\?\?\+?)\s+\w+\s+"Behind the screen', re.I)
PUBLISH_FALSE = re.compile(r"^publish:\s*(false|no)\s*$", re.M | re.I)


def strip_secrets(markdown: str) -> str:
    out, lines, i = [], markdown.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if SECRET.match(line):
            i += 1
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                i += 1
            continue
        m = SECRET_ADMONITION.match(line)
        if m:  # the same callout after the callouts plugin turned it into an admonition
            indent = len(m.group(1))
            i += 1
            while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > indent):
                i += 1
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


def on_files(files, config):
    for f in list(files):
        if f.src_uri.endswith(".md"):
            try:
                with open(f.abs_src_path, encoding="utf-8") as fh:
                    text = fh.read(4096)
            except OSError:
                continue
            if text.startswith("---") and PUBLISH_FALSE.search(text.split("\n---", 1)[0]):
                files.remove(f)
    return files


def on_page_markdown(markdown, page, config, files):
    return strip_secrets(markdown)
