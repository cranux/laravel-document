#!/usr/bin/env python3
"""
Post-process translated Chinese Markdown docs in docs/{lang}/docs/{version}/*.md
for seamless VitePress rendering across multiple versions:
  1. Preserve fenced code blocks completely untouched.
  2. Strip embedded <style>...</style> blocks (handled globally in custom.css).
  3. Convert <a name="foo"></a> -> <a id="foo" name="foo"></a> for reliable hash jumps.
  4. Strip Laravel-specific {.collection-method...} attribute annotations.
  5. Normalize ALL internal links so they stay pinned to the current {lang}/{version}:
       - /docs/{{version}}/slug -> /{lang}/docs/{version}/slug
       - /docs/slug -> /{lang}/docs/{version}/slug
       - /{lang}/docs/slug -> /{lang}/docs/{version}/slug
       - /{lang}/docs/{anyVer}/slug -> /{lang}/docs/{version}/slug
       - slug.md#hash or slug.md -> /{lang}/docs/{version}/slug#hash
  6. Escape stray {{ ... }} outside code blocks & inline code so Vue SFC doesn't choke.
  7. Escape non-standard HTML tags like <profile ...> outside code blocks & inline code.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
VERSIONS_PATH = ROOT / "data" / "versions.json"
INDEXES_DIR = ROOT / "data" / "indexes"

STANDARD_HTML_TAGS = {
    "a", "abbr", "article", "aside", "audio", "b", "blockquote", "br", "button",
    "caption", "cite", "code", "col", "colgroup", "dd", "del", "details", "dfn",
    "div", "dl", "dt", "em", "figcaption", "figure", "footer", "form", "h1", "h2",
    "h3", "h4", "h5", "h6", "header", "hr", "i", "iframe", "img", "input", "ins",
    "kbd", "label", "li", "main", "mark", "nav", "ol", "option", "p", "path",
    "picture", "pre", "q", "s", "samp", "section", "select", "small", "source",
    "span", "strong", "sub", "summary", "sup", "svg", "table", "tbody", "td",
    "textarea", "tfoot", "th", "thead", "time", "tr", "u", "ul", "var", "video",
    "wbr",
}


def split_by_fenced_code(text: str) -> list[tuple[bool, str]]:
    lines = text.splitlines(keepends=True)
    segments: list[tuple[bool, str]] = []
    buf: list[str] = []
    in_fence = False
    fchar = None
    flen = 0

    for line in lines:
        if not in_fence:
            m = re.match(r'^([ \t]*)(`{3,}|~{3,})(.*)$', line)
            if m:
                if buf:
                    segments.append((False, "".join(buf)))
                    buf = []
                in_fence = True
                fchar = m.group(2)[0]
                flen = len(m.group(2))
                buf = [line]
            else:
                buf.append(line)
        else:
            buf.append(line)
            m2 = re.match(r'^([ \t]*)(`{3,}|~{3,})\s*$', line)
            if m2 and m2.group(2)[0] == fchar and len(m2.group(2)) >= flen:
                in_fence = False
                segments.append((True, "".join(buf)))
                buf = []
    if buf:
        segments.append((in_fence, "".join(buf)))
    return segments


def process_non_inline_code(segment: str, lang: str, ver: str, valid_slugs: set[str], default_versions: dict[str, str]) -> str:
    # 1. Strip raw <style>...</style> blocks
    segment = re.sub(r'<style[^>]*>.*?</style>\s*', '', segment, flags=re.S | re.I)

    # 2. Upgrade <a name="foo"></a> -> <a id="foo" name="foo"></a>
    segment = re.sub(
        r'<a\s+name="([^"]+)"\s*>\s*</a>',
        r'<a id="\1" name="\1"></a>',
        segment,
    )

    # 3. Remove Laravel custom heading attr annotations {.collection-method...}
    segment = re.sub(r'\s*\{\.collection-method[^}]*\}', '', segment)

    # 4. Normalize internal links in markdown [text](href)
    def fix_link(m):
        prefix = m.group(1)  # ](
        href = m.group(2).strip()

        # /docs/{{version}}/slug or /docs/13.x/slug or /docs/slug
        m_docs = re.match(r'^/docs/(?:(?:\{\{version\}\}|[0-9]+\.x|master|main)/)?([a-zA-Z0-9_-]+)(#.*)?$', href)
        if m_docs:
            slug, anchor = m_docs.group(1), m_docs.group(2) or ""
            return f"{prefix}/{lang}/docs/{ver}/{slug}{anchor})"

        # /{l}/docs/{anyVer}/slug or /{l}/docs/slug
        m_lang = re.match(
            r'^/(php|rust|go)/docs/(?:(?:\{\{version\}\}|[0-9]+\.x|master|main)/)?([a-zA-Z0-9_-]+)(#.*)?$',
            href,
        )
        if m_lang:
            target_lang, slug, anchor = m_lang.group(1), m_lang.group(2), m_lang.group(3) or ""
            target_ver = ver if target_lang == lang else default_versions[target_lang]
            return f"{prefix}/{target_lang}/docs/{target_ver}/{slug}{anchor})"

        # relative slug.md or slug.md#anchor
        m_rel = re.match(r'^(?:\./)?([a-zA-Z0-9_-]+)\.md(#.*)?$', href)
        if m_rel:
            slug, anchor = m_rel.group(1), m_rel.group(2) or ""
            if slug in valid_slugs:
                return f"{prefix}/{lang}/docs/{ver}/{slug}{anchor})"

        return m.group(0)

    segment = re.sub(r'(\]\()([^)\s]+)\)', fix_link, segment)

    # 5. Escape {{ ... }} outside inline code (skip already-wrapped <span v-pre>)
    parts = re.split(r'(<span v-pre>.*?</span>)', segment, flags=re.S)
    for idx in range(0, len(parts), 2):
        parts[idx] = re.sub(r'\{\{([^}\n]+)\}\}', r'<span v-pre>{{\1}}</span>', parts[idx])
    segment = "".join(parts)

    # 6. Escape non-standard HTML tags (e.g. <profile ...>, <T>, <your-key>)
    def fix_tag(m):
        full = m.group(0)
        tag_name = m.group(1).lower()
        if tag_name in STANDARD_HTML_TAGS:
            return full
        if full.startswith("<http://") or full.startswith("<https://") or full.startswith("<mailto:"):
            return full
        return full.replace("<", "&lt;").replace(">", "&gt;")

    segment = re.sub(r'</?([a-zA-Z][a-zA-Z0-9_:-]*)(?:\s[^<>]*)?/?>', fix_tag, segment)
    return segment


def sanitize_prose(prose: str, lang: str, ver: str, valid_slugs: set[str], default_versions: dict[str, str]) -> str:
    parts = re.split(r'(`+[^`\n]+`+)', prose)
    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append(part)
        else:
            out.append(process_non_inline_code(part, lang, ver, valid_slugs, default_versions))
    return "".join(out)


def sanitize_file(path: Path, lang: str, ver: str, valid_slugs: set[str], default_versions: dict[str, str]) -> bool:
    orig = path.read_text(encoding="utf-8")
    segments = split_by_fenced_code(orig)
    new_parts = []
    for is_code, seg in segments:
        if is_code:
            new_parts.append(seg)
        else:
            new_parts.append(sanitize_prose(seg, lang, ver, valid_slugs, default_versions))
    updated = "".join(new_parts)
    if updated != orig:
        path.write_text(updated, encoding="utf-8")
        return True
    return False


def main():
    versions_data = json.loads(VERSIONS_PATH.read_text(encoding="utf-8"))
    default_versions = {lang: cfg["defaultVersion"] for lang, cfg in versions_data.items()}

    total = 0
    changed = 0
    for lang in ["php", "rust", "go"]:
        for v in versions_data[lang]["versions"]:
            ver = v["id"]
            idx_path = INDEXES_DIR / f"{lang}-{ver}.json"
            idx = json.loads(idx_path.read_text(encoding="utf-8"))
            valid_slugs = {
                item["slug"]
                for sec in idx["sections"]
                for item in sec["items"]
            }
            doc_dir = DOCS_DIR / lang / "docs" / ver
            if not doc_dir.exists():
                continue
            for md in sorted(doc_dir.glob("*.md")):
                total += 1
                if sanitize_file(md, lang, ver, valid_slugs, default_versions):
                    changed += 1
    print(f"Prepared {total} versioned VitePress markdown files ({changed} updated).")


if __name__ == "__main__":
    main()
