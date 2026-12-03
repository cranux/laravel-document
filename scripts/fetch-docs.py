#!/usr/bin/env python3
"""
Version-aware fetcher for official Laravel PHP, Rust, and Go Markdown docs.
Reads configured versions from data/versions.json.

Usage:
  python3 scripts/fetch-docs.py                       # sync all configured versions
  python3 scripts/fetch-docs.py --lang php --ver 12.x # sync a specific lang & version
  python3 scripts/fetch-docs.py --force               # re-download existing files
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSIONS_PATH = ROOT / "data" / "versions.json"
INDEXES_DIR = ROOT / "data" / "indexes"
SOURCE_DIR = ROOT / "source-en"
DOCS_DIR = ROOT / "docs"

HEADERS = {
    "User-Agent": "laravel-docs-zh-fetcher/2.0",
}


def fetch_bytes(url: str, retries: int = 4) -> bytes:
    last_err = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except Exception as e:
            last_err = e
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def fetch_text(url: str, retries: int = 4) -> str:
    return fetch_bytes(url, retries=retries).decode("utf-8", errors="replace")


def parse_documentation_md(lang: str, ver: str, md_text: str) -> dict:
    """Parse Laravel's official documentation.md navigation file into sections JSON."""
    sections = []
    cur_sec = None
    for line in md_text.splitlines():
        sec_m = re.match(r'^-\s+##\s+(.+?)\s*$', line)
        if sec_m:
            cur_sec = {"title": sec_m.group(1).strip(), "items": []}
            sections.append(cur_sec)
            continue
        item_m = re.match(r'^\s+-\s+\[([^\]]+)\]\(([^)]+)\)', line)
        if item_m and cur_sec is not None:
            title = item_m.group(1).strip()
            raw_href = item_m.group(2).strip()
            if raw_href.startswith(("http://", "https://")):
                continue
            slug = raw_href.rstrip("/").split("/")[-1].replace(".md", "")
            if not slug:
                continue
            cur_sec["items"].append({
                "title": title,
                "slug": slug,
                "href": f"/{lang}/docs/{ver}/{slug}",
            })
    return {"lang": lang, "version": ver, "sections": sections}


def ensure_version_index(lang: str, ver_cfg: dict, force: bool = False) -> dict:
    ver = ver_cfg["id"]
    idx_path = INDEXES_DIR / f"{lang}-{ver}.json"
    if idx_path.exists() and not force:
        return json.loads(idx_path.read_text(encoding="utf-8"))

    repo = ver_cfg["repo"]
    branch = ver_cfg["branch"]
    prefix = ver_cfg.get("docsPrefix", "")
    url = f"https://raw.githubusercontent.com/{repo}/{branch}/{prefix}documentation.md"
    print(f"Fetching navigation index from {url}...", flush=True)
    md_text = fetch_text(url)
    parsed = parse_documentation_md(lang, ver, md_text)
    INDEXES_DIR.mkdir(parents=True, exist_ok=True)
    idx_path.write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
    return parsed


def download_doc(lang: str, ver_cfg: dict, slug: str, force: bool = False) -> tuple[str, str, str, int, str | None]:
    ver = ver_cfg["id"]
    out_path = SOURCE_DIR / lang / ver / f"{slug}.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not force and out_path.exists() and out_path.stat().st_size > 50:
        return (lang, ver, slug, out_path.stat().st_size, None)

    repo = ver_cfg["repo"]
    branch = ver_cfg["branch"]
    prefix = ver_cfg.get("docsPrefix", "")
    url = f"https://raw.githubusercontent.com/{repo}/{branch}/{prefix}{slug}.md"
    try:
        content = fetch_text(url)
        out_path.write_text(content, encoding="utf-8")
        return (lang, ver, slug, len(content.encode("utf-8")), None)
    except Exception as e:
        return (lang, ver, slug, 0, str(e))


def sync_relative_images(lang: str, ver_cfg: dict):
    ver = ver_cfg["id"]
    repo = ver_cfg["repo"]
    branch = ver_cfg["branch"]
    prefix = ver_cfg.get("docsPrefix", "")
    src_dir = SOURCE_DIR / lang / ver
    img_root = DOCS_DIR / lang / "docs" / ver

    seen = set()
    for md in src_dir.glob("*.md"):
        txt = md.read_text(encoding="utf-8")
        no_code = re.sub(r'^([ \t]*)(`{3,}|~{3,}).*?\n\1\2\s*$', '', txt, flags=re.M | re.S)
        no_code = re.sub(r'`[^`\n]+`', '', no_code)
        for m in re.findall(r'!\[[^\]]*\]\(([^)]+)\)', no_code) + re.findall(r'<img[^>]+src="([^"]+)"', no_code):
            if m.startswith(("http://", "https://", "/", "data:")):
                continue
            rel = m.lstrip("./")
            if rel in seen:
                continue
            seen.add(rel)
            dst = img_root / rel
            if dst.exists():
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            url = f"https://raw.githubusercontent.com/{repo}/{branch}/{prefix}{rel}"
            try:
                dst.write_bytes(fetch_bytes(url))
                print(f"  [IMG] {lang}/{ver}/{rel}", flush=True)
            except Exception as e:
                print(f"  [IMG FAIL] {url}: {e}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Fetch Laravel docs for configured versions")
    parser.add_argument("--lang", choices=["php", "rust", "go"], help="Filter by language")
    parser.add_argument("--ver", "--version", dest="ver", help="Filter by version id (e.g. 13.x, 0.x)")
    parser.add_argument("--force", action="store_true", help="Force re-download")
    args = parser.parse_args()

    versions_data = json.loads(VERSIONS_PATH.read_text(encoding="utf-8"))
    langs = [args.lang] if args.lang else ["php", "rust", "go"]

    tasks = []
    targets_ver_cfgs = []
    seen = set()

    for lang in langs:
        for ver_cfg in versions_data[lang]["versions"]:
            if args.ver and ver_cfg["id"] != args.ver:
                continue
            targets_ver_cfgs.append((lang, ver_cfg))
            meta = ensure_version_index(lang, ver_cfg, force=args.force)
            for sec in meta["sections"]:
                for item in sec["items"]:
                    key = (lang, ver_cfg["id"], item["slug"])
                    if key not in seen:
                        seen.add(key)
                        tasks.append((lang, ver_cfg, item["slug"]))

    print(f"Syncing {len(tasks)} official Markdown files across {len(targets_ver_cfgs)} version(s)...", flush=True)
    failures = []
    total_bytes = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(download_doc, lang, vc, slug, args.force) for lang, vc, slug in tasks]
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            lang, ver, slug, size, err = fut.result()
            done += 1
            if err:
                failures.append((lang, ver, slug, err))
                print(f"  [FAIL] {lang}/{ver}/{slug}: {err}", flush=True)
            else:
                total_bytes += size
            if done % 50 == 0 or done == len(tasks):
                print(f"  Progress: {done}/{len(tasks)} ({total_bytes/1024/1024:.2f} MB)", flush=True)

    for lang, ver_cfg in targets_ver_cfgs:
        sync_relative_images(lang, ver_cfg)

    print(f"\nDone! Succeeded: {len(tasks) - len(failures)}/{len(tasks)}, Failures: {len(failures)}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
