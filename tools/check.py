#!/usr/bin/env python3
"""Check the plugin, the marketplace entry and the site. Standard library only.

Usage: python3 tools/check.py [repository root]
"""
import csv
import io
import json
import re
import struct
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

REPO = "https://github.com/scarson/litigation-workbench"
SITE = "https://scarson.github.io/litigation-workbench/"
BLOB = "https://github.com/scarson/litigation-workbench/blob/main/"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.stack, self.errors = [], [], [], []
        self.title = self.lang = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        for name in ("href", "src"):
            if attrs.get(name):
                self.links.append(attrs[name])
        if tag == "html":
            self.lang = attrs.get("lang", "")
        if tag == "img" and "alt" not in attrs:
            self.errors.append(f"image without alt text: {attrs.get('src')}")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"line {self.getpos()[0]}: unexpected </{tag}> inside <{self.stack[-1] if self.stack else 'nothing'}>")
            if tag not in self.stack:
                return
            while self.stack[-1] != tag:
                self.stack.pop()
        self.stack.pop()

    def handle_data(self, data):
        if self.stack and self.stack[-1] == "title":
            self.title += data


def frontmatter(text):
    """Return the flat key/value frontmatter used by these skills."""
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError("no frontmatter block")
    fields = {}
    for line in match[1].splitlines():
        key, separator, value = line.partition(":")
        if not separator or not re.fullmatch(r"[a-z][a-z-]*", key):
            raise ValueError(f"unreadable frontmatter line: {line!r}")
        value = value.strip()
        if value.startswith('"'):
            value = json.loads(value)
        elif ": " in value or " #" in value or value[:1] in tuple("'[]{}>|*&!%@`"):
            raise ValueError(f"{key} needs double quotes to be valid YAML")
        fields[key] = value
    return fields


def check_plugin(root, report):
    market = json.loads((root / ".agents/plugins/marketplace.json").read_text("utf-8"))
    for entry in market["plugins"]:
        plugin = (root / entry["source"]["path"]).resolve()
        portable = json.loads((plugin / "plugin.json").read_text("utf-8"))
        codex = json.loads((plugin / ".codex-plugin/plugin.json").read_text("utf-8"))
        for key in ("name", "version", "description"):
            if portable.get(key) != codex.get(key):
                report(f"{entry['name']}: {key} differs between plugin.json and .codex-plugin/plugin.json")
        if portable["name"] != entry["name"]:
            report(f"marketplace name {entry['name']} does not match plugin name {portable['name']}")
        if not re.fullmatch(r"\d+\.\d+\.\d+", portable["version"]):
            report(f"version {portable['version']} is not major.minor.patch")
        for key in ("logo", "composerIcon"):
            icon = plugin / codex["interface"][key]
            if not icon.is_file():
                report(f"{key} is missing: {icon}")
            else:
                head = icon.read_bytes()[:24]
                if head[:8] != b"\x89PNG\r\n\x1a\n":
                    report(f"{key} is not a PNG")
                elif len(set(struct.unpack(">II", head[16:24]))) != 1:
                    report(f"{key} is not square")
        skills = sorted(p for p in (plugin / codex["skills"]).iterdir() if p.is_dir())
        names = {path.name for path in skills}
        for path in skills:
            check_skill(path, names, report)
        yield plugin, names


def check_skill(path, names, report):
    source = path / "SKILL.md"
    if not source.is_file():
        report(f"{path.name}: SKILL.md is missing")
        return
    text = source.read_text("utf-8")
    try:
        fields = frontmatter(text)
    except ValueError as error:
        report(f"{path.name}: {error}")
        return
    if fields.get("name") != path.name:
        report(f"{path.name}: frontmatter name is {fields.get('name')!r}")
    if not 40 <= len(fields.get("description", "")) <= 1024:
        report(f"{path.name}: description must be 40 to 1024 characters")
    linked = set()
    for target in re.findall(r"\]\((?!https?:|#)([^)]+)\)", text):
        linked.add((path / target).resolve())
        if not (path / target).is_file():
            report(f"{path.name}: linked file is missing: {target}")
    for extra in path.rglob("*"):
        if extra.is_file() and extra != source and extra.resolve() not in linked:
            report(f"{path.name}: {extra.relative_to(path)} is never linked from SKILL.md")
    # A hyphenated name followed by "if available" is a handoff to a sibling skill.
    for name in re.findall(r"\buse ([a-z]+(?:-[a-z]+)+)\b", text):
        if name not in names:
            report(f"{path.name}: refers to unknown skill {name}")


def headings(path):
    """Anchor names GitHub gives the headings of a Markdown file."""
    found = re.findall(r"^#+ +(.+?)\s*$", path.read_text("utf-8"), re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in found}


def check_site(root, names, report):
    docs = root / "docs"
    pages = {}
    for path in sorted(docs.glob("*.html")):
        page = Page()
        page.feed(path.read_text("utf-8"))
        page.close()
        pages[path.name] = page
        for error in page.errors:
            report(f"{path.name}: {error}")
        if page.stack:
            report(f"{path.name}: unclosed {page.stack}")
        if not page.title.strip() or not page.lang:
            report(f"{path.name}: needs a title and a language")
        for name in {i for i in page.ids if page.ids.count(i) > 1}:
            report(f"{path.name}: duplicate id {name}")

    def resolve(source, link):
        if link.split("#")[0] == REPO:
            link = f"{BLOB}README.md{link[len(REPO):]}"
        if link.startswith(BLOB):
            parts = urlsplit(link)
            file = root / unquote(parts.path.split("/blob/main/", 1)[1])
            if not file.exists():
                report(f"{source}: no such file in the repository: {link}")
            elif parts.fragment and file.suffix == ".md" and unquote(parts.fragment) not in headings(file):
                report(f"{source}: no such heading {link}")
            return
        if link.startswith(SITE.rstrip("/")) and not link.startswith(SITE):
            report(f"{source}: not a page on this site: {link}")
            return
        if link.startswith(SITE):
            link = link[len(SITE):]
            if not link or link[0] in "#?":
                link = "./" + link
        parts = urlsplit(link)
        if parts.scheme == "codex":
            if not parse_qs(parts.query).get("prompt"):
                report(f"{source}: Codex link has no prompt")
            return
        if parts.scheme or parts.netloc:
            return
        name = unquote(parts.path)
        target = source if not name else "index.html" if name in (".", "./") else name
        if not (docs / target).resolve().is_relative_to(docs.resolve()):
            report(f"{source}: {link} is not published with the site")
        elif not (docs / target).is_file():
            report(f"{source}: broken link {link}")
        elif parts.fragment and target in pages and unquote(parts.fragment) not in pages[target].ids:
            report(f"{source}: no such section {link}")

    for name, page in pages.items():
        for link in page.links:
            resolve(name, link)
    for path in (root / "README.md", root / "LEGAL-TOOLS.md"):
        text = path.read_text("utf-8")
        for link in re.findall(r"\]\(([^)\s]+)\)", text):
            if link.startswith("#"):
                link = BLOB + path.name + link
            if link.startswith((REPO, SITE.rstrip("/"))):
                resolve(path.name, link)
            elif not re.match(r"[a-z]+:", link) and not (root / unquote(urlsplit(link).path)).exists():
                report(f"{path.name}: broken link {link}")
    readme = (root / "README.md").read_text("utf-8")
    for name in names:
        if name.replace("-", " ") not in readme.lower() and name not in readme:
            report(f"README.md does not mention {name}")


def check_files(root, report):
    for path in sorted((root / "docs/files").rglob("*")):
        try:
            if path.suffix == ".csv":
                rows = list(csv.reader(io.StringIO(path.read_text("utf-8-sig"))))
                if len({len(row) for row in rows if row}) > 1:
                    report(f"{path.relative_to(root)}: rows have different lengths")
            elif path.suffix in (".zip", ".xlsx"):
                with zipfile.ZipFile(path) as archive:
                    if archive.testzip():
                        report(f"{path.relative_to(root)}: damaged archive")
            elif path.suffix in (".txt", ".md"):
                path.read_text("utf-8")
        except (ValueError, csv.Error, zipfile.BadZipFile) as error:
            report(f"{path.relative_to(root)}: {error}")


def check(root):
    problems = []
    names = set()
    for _, found in check_plugin(root, problems.append):
        names |= found
    check_site(root, names, problems.append)
    check_files(root, problems.append)
    return problems


if __name__ == "__main__":
    base = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent).resolve()
    found = check(base)
    print("\n".join(found) if found else "Plugin, marketplace and site checks passed.")
    sys.exit(bool(found))
