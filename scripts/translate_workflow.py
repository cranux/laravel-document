"""
Version-aware dynamic workflow script for high-fidelity, chunked, parallel
Chinese translation of official Laravel PHP / Rust / Go Markdown documentation.

Run via run_workflow(ScriptPath=..., Args={...}):
  Args:
    targets: optional list of "lang/version/slug" (e.g. ["php/14.x/routing"])
    lang: optional "php" | "rust" | "go"
    version: optional version id (e.g. "14.x", "12.x", "0.x")
    concurrency: int (default 10)
    max_chunk_chars: int (default 15000)
    model: "flash" | "inherit" | "pro" (default "flash")
    force: bool (default False)
"""
import asyncio
import json
import re
from pathlib import Path

ROOT = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
SOURCE_DIR = ROOT / "source-en"
DOCS_DIR = ROOT / "docs"
CACHE_DIR = ROOT / ".translate-cache"
VERSIONS_PATH = ROOT / "data" / "versions.json"
INDEXES_DIR = ROOT / "data" / "indexes"

SYSTEM_GUIDELINES = """你是一名资深的技术文档翻译专家，精通 Laravel（PHP / Rust / Go）生态与现代中文技术写作。
请将下面给定的官方英文 Markdown 文档片段**完整、准确、自然**地翻译为简体中文。

必须严格遵守以下规则：
1. **100% 完整翻译**：翻译所有英文正文、标题（# / ## / ### / ####）、列表项、表格内容、链接显示文本、引用提示块文字；严禁遗漏、缩写、概括或跳过任何段落、条目或表格行。
2. **严格保留代码块占位符**：原文中所有形如 `[[CODE_BLOCK_0001]]` 的占位符必须原样保留在对应位置并独占一行，绝对不可删减、改名、合并、重复或翻译！
3. **严格保留锚点与链接目标**：
   - 原样保留所有 `<a name="..."></a>` 锚点标签及其 `name` 属性值；
   - 链接 `[显示文本](url)` 只翻译方括号中的“显示文本”，圆括号中的 URL / 路径 / `#锚点` 必须原样保留；
   - 原样保留 GitHub 提示框标记 `> [!NOTE]`、`> [!WARNING]`、`> [!TIP]`、`> [!IMPORTANT]`、`> [!CAUTION]`（只翻译标记后面的正文内容）；
   - 原样保留行内代码 `` `...` `` 中的代码标识符、命令、类名、方法名、路径、环境变量与配置键；
   - 原样保留 `{.collection-method}`、`<div ...>`、`</div>` 等 Markdown/HTML 属性与结构标签。
4. **术语规范**：
   - Routing→路由，Middleware→中间件，Controller→控制器，Handler→处理器，Service Container→服务容器，Service Provider→服务提供者，Facade→门面，Migration→数据库迁移，Seeding→数据填充，Query Builder→查询构造器，Queue→队列，Job→任务，Worker→工作进程，Broadcasting→事件广播，Rate Limiting→限流，Feature Flags→功能开关，Dependency Injection→依赖注入，Route Model Binding→路由模型绑定，Soft Deleting→软删除，Signed URL→签名 URL，Fallback Route→回退路由，Closure→闭包，Struct→结构体，Macro→宏，Context→上下文（Context）。
   - 专有名词保留英文：Laravel、Eloquent、Blade、Inertia、Artisan、Prelude、Vite、Composer、Cargo、Go、Redis、Stripe、Paddle、Sanctum、Passport、Horizon、Octane、Telescope、Pulse、Reverb、Scout、Socialite、Dusk、Sail、Pint、Pennant、Fortify、Folio、Cashier、Prompts、Precognition、MCP、Trait。
5. **排版要求**：中英文与数字之间适当留空格（如 `Laravel 路由`、`HTTP 请求`），保持清晰流畅的中文技术文档风格。
6. **纯文本输出**：只输出翻译后的 Markdown 内容本身，不要添加任何前后说明，也不要在最外层包裹 ```markdown 代码块。"""


def extract_code_blocks(text: str):
    lines = text.splitlines(keepends=True)
    out = []
    blocks = {}
    in_fence = False
    fchar = None
    flen = 0
    buf = []
    block_idx = 0

    for line in lines:
        if not in_fence:
            m = re.match(r'^([ \t]*)(`{3,}|~{3,})(.*)$', line)
            if m:
                in_fence = True
                fchar = m.group(2)[0]
                flen = len(m.group(2))
                buf = [line]
            else:
                out.append(line)
        else:
            buf.append(line)
            m2 = re.match(r'^([ \t]*)(`{3,}|~{3,})\s*$', line)
            if m2 and m2.group(2)[0] == fchar and len(m2.group(2)) >= flen:
                in_fence = False
                block_idx += 1
                token = f"[[CODE_BLOCK_{block_idx:04d}]]"
                blocks[token] = "".join(buf)
                out.append(token + "\n")
                buf = []

    if buf:
        block_idx += 1
        token = f"[[CODE_BLOCK_{block_idx:04d}]]"
        blocks[token] = "".join(buf)
        out.append(token + "\n")

    return "".join(out), blocks


def restore_code_blocks(text: str, blocks: dict) -> str:
    def repl(m):
        token = m.group(0)
        return blocks.get(token, token).rstrip("\n")
    return re.sub(r'\[\[CODE_BLOCK_\d{4}\]\]', repl, text)


def split_into_chunks(stripped_text: str, max_chars: int = 15000) -> list:
    if len(stripped_text) <= max_chars:
        return [stripped_text]

    lines = stripped_text.splitlines(keepends=True)
    units = []
    cur = []
    for line in lines:
        is_break = False
        if cur:
            if line.startswith('<a name="') or line.startswith("## ") or line.startswith("### "):
                prev_nonempty = ""
                for prev in reversed(cur):
                    if prev.strip():
                        prev_nonempty = prev.strip()
                        break
                if not prev_nonempty.startswith('<a name="'):
                    is_break = True
        if is_break:
            units.append("".join(cur))
            cur = [line]
        else:
            cur.append(line)
    if cur:
        units.append("".join(cur))

    fine_units = []
    for u in units:
        if len(u) <= max_chars:
            fine_units.append(u)
        else:
            paras = re.split(r'(\n\s*\n)', u)
            buf = ""
            for p in paras:
                if buf and len(buf) + len(p) > max_chars:
                    fine_units.append(buf)
                    buf = p
                else:
                    buf += p
            if buf:
                fine_units.append(buf)

    chunks = []
    cur_chunk = ""
    for u in fine_units:
        if cur_chunk and len(cur_chunk) + len(u) > max_chars:
            chunks.append(cur_chunk)
            cur_chunk = u
        else:
            cur_chunk += u
    if cur_chunk:
        chunks.append(cur_chunk)

    return chunks


def clean_model_output(text: str) -> str:
    s = text.strip()
    m = re.match(r'^```(?:markdown|md)?\s*\n(.*)\n```\s*$', s, re.S)
    if m and "[[CODE_BLOCK_" in m.group(1):
        s = m.group(1).strip()
    return s + "\n"


def validate_chunk(en_chunk: str, zh_chunk: str) -> list:
    errors = []
    if not zh_chunk or not zh_chunk.strip():
        return ["Empty translation output"]

    en_tokens = re.findall(r'\[\[CODE_BLOCK_\d{4}\]\]', en_chunk)
    zh_tokens = re.findall(r'\[\[CODE_BLOCK_\d{4}\]\]', zh_chunk)
    if en_tokens != zh_tokens:
        missing = sorted(set(en_tokens) - set(zh_tokens))
        extra = sorted(set(zh_tokens) - set(en_tokens))
        if missing or extra:
            errors.append(f"Placeholder mismatch: missing={missing[:5]}, extra={extra[:5]}")
        else:
            errors.append(f"Placeholder count/order mismatch: expected {len(en_tokens)}, got {len(zh_tokens)}")

    en_anchors = re.findall(r'<a name="([^"]+)">', en_chunk)
    zh_anchors = re.findall(r'<a name="([^"]+)">', zh_chunk)
    missing_anchors = sorted(set(en_anchors) - set(zh_anchors))
    if missing_anchors:
        errors.append(f"Missing anchors: {missing_anchors[:5]}")

    prose_only = re.sub(r'\[\[CODE_BLOCK_\d{4}\]\]', '', en_chunk)
    prose_only = re.sub(r'`[^`]+`', '', prose_only)
    prose_only = re.sub(r'\]\([^)]+\)', ']', prose_only)
    prose_only = re.sub(r'<[^>]+>', '', prose_only)
    prose_non_table = "\n".join(
        line for line in prose_only.splitlines()
        if not line.lstrip().startswith("|")
    )
    en_letters = len(re.findall(r'[A-Za-z]', prose_non_table))
    zh_chars = len(re.findall(r'[\u4e00-\u9fff]', zh_chunk))
    if en_letters > 240 and zh_chars < max(15, en_letters // 25):
        errors.append(f"Insufficient Chinese translation (en_letters={en_letters}, zh_chars={zh_chars})")

    en_h = len(re.findall(r'^#{1,4}\s+', en_chunk, re.M))
    zh_h = len(re.findall(r'^#{1,4}\s+', zh_chunk, re.M))
    if en_h >= 2 and zh_h < en_h - 1:
        errors.append(f"Too few headings: expected ~{en_h}, got {zh_h}")

    for bad in ["...（省略", "（以下省略", "（其余部分略）", "其余部分略去", "[rest of document", "// ... rest"]:
        if bad in zh_chunk:
            errors.append(f"Truncation marker detected: {bad}")

    return errors


async def translate_chunk_with_retry(
    sem: asyncio.Semaphore,
    lang: str,
    ver: str,
    slug: str,
    chunk_idx: int,
    total_chunks: int,
    en_chunk: str,
    cache_path: Path,
    model_tier: str,
):
    if cache_path.exists():
        cached = cache_path.read_text(encoding="utf-8")
        if not validate_chunk(en_chunk, cached):
            return cached, True

    feedback = ""
    last_err = None
    for attempt in range(1, 4):
        prompt = (
            f"{SYSTEM_GUIDELINES}\n\n"
            f"当前文档：Laravel {lang.upper()} {ver} — `{slug}.md`（第 {chunk_idx + 1}/{total_chunks} 段）\n"
        )
        if feedback:
            prompt += f"\n上一次输出存在以下校验问题，请务必修正：\n{feedback}\n"
        prompt += f"\n--- 英文原文开始 ---\n{en_chunk}\n--- 英文原文结束 ---\n"

        async with sem:
            try:
                raw = await agent(
                    prompt,
                    schema={"type": "string"},
                    role=f"Translate {lang}/{ver}/{slug} #{chunk_idx+1}/{total_chunks}",
                    model=model_tier,
                )
            except Exception as e:
                last_err = str(e)
                if "RESOURCE_EXHAUSTED" in last_err or "429" in last_err:
                    raise RuntimeError(f"Quota exhausted on {lang}/{ver}/{slug} chunk {chunk_idx+1}/{total_chunks}: {last_err}")
                feedback = f"调用异常：{e}"
                continue

        zh = clean_model_output(raw)
        errs = validate_chunk(en_chunk, zh)
        if not errs:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(zh, encoding="utf-8")
            return zh, False
        last_err = "; ".join(errs)
        feedback = "\n".join(f"- {e}" for e in errs)
        log(f"[RETRY {attempt}/3] {lang}/{ver}/{slug} chunk {chunk_idx+1}/{total_chunks}: {last_err}")

    raise RuntimeError(f"Failed {lang}/{ver}/{slug} chunk {chunk_idx+1}/{total_chunks}: {last_err}")


async def translate_doc(
    sem: asyncio.Semaphore,
    lang: str,
    ver: str,
    slug: str,
    max_chunk_chars: int,
    model_tier: str,
    force: bool = False,
):
    src_path = SOURCE_DIR / lang / ver / f"{slug}.md"
    out_path = DOCS_DIR / lang / "docs" / ver / f"{slug}.md"

    if not force and out_path.exists() and out_path.stat().st_size > 80:
        existing = out_path.read_text(encoding="utf-8")
        if len(re.findall(r'[\u4e00-\u9fff]', existing)) >= 20:
            return {"doc": f"{lang}/{ver}/{slug}", "status": "skipped", "chunks": 0}

    en_text = src_path.read_text(encoding="utf-8")
    stripped, blocks = extract_code_blocks(en_text)
    chunks = split_into_chunks(stripped, max_chars=max_chunk_chars)

    chunk_dir = CACHE_DIR / lang / ver / slug
    tasks = [
        translate_chunk_with_retry(
            sem,
            lang,
            ver,
            slug,
            i,
            len(chunks),
            ch,
            chunk_dir / f"chunk_{i:03d}.zh.md",
            model_tier,
        )
        for i, ch in enumerate(chunks)
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    failed = [str(r) for r in results if isinstance(r, Exception)]
    if failed:
        log(f"[ERROR] {lang}/{ver}/{slug}: {failed[0]}")
        return {"doc": f"{lang}/{ver}/{slug}", "status": "failed", "error": failed[0]}

    zh_chunks = [r[0] for r in results]
    zh_stripped = "\n".join(c.rstrip("\n") for c in zh_chunks) + "\n"
    zh_full = restore_code_blocks(zh_stripped, blocks)

    leftover = re.findall(r'\[\[CODE_BLOCK_\d{4}\]\]', zh_full)
    if leftover:
        err = f"Unresolved placeholders after restore: {leftover[:5]}"
        log(f"[ERROR] {lang}/{ver}/{slug}: {err}")
        return {"doc": f"{lang}/{ver}/{slug}", "status": "failed", "error": err}

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(zh_full, encoding="utf-8")
    log(f"[DONE] {lang}/{ver}/{slug} ({len(chunks)} chunks, {len(blocks)} code blocks)")
    return {"doc": f"{lang}/{ver}/{slug}", "status": "ok", "chunks": len(chunks)}


# ---- Main workflow entry ----
targets = args.get("targets")
lang_filter = args.get("lang")
ver_filter = args.get("version")
concurrency = int(args.get("concurrency", 10))
max_chunk_chars = int(args.get("max_chunk_chars", 15000))
model_tier = args.get("model", "flash")
force = bool(args.get("force", False))

versions_data = json.loads(VERSIONS_PATH.read_text(encoding="utf-8"))
doc_list = []

if targets:
    for t in targets:
        parts = t.split("/")
        if len(parts) == 3:
            doc_list.append((parts[0], parts[1], parts[2]))
        elif len(parts) == 2:
            lang, slug = parts
            doc_list.append((lang, versions_data[lang]["defaultVersion"], slug))
else:
    langs = [lang_filter] if lang_filter else ["php", "rust", "go"]
    seen = set()
    for lang in langs:
        for v in versions_data[lang]["versions"]:
            ver = v["id"]
            if ver_filter and ver != ver_filter:
                continue
            idx = json.loads((INDEXES_DIR / f"{lang}-{ver}.json").read_text(encoding="utf-8"))
            for sec in idx["sections"]:
                for item in sec["items"]:
                    key = (lang, ver, item["slug"])
                    if key not in seen:
                        seen.add(key)
                        doc_list.append(key)

phase(f"Translate {len(doc_list)} docs (concurrency={concurrency}, model={model_tier})")
log(f"Starting translation of {len(doc_list)} docs...")

sem = asyncio.Semaphore(concurrency)
res = await asyncio.gather(
    *(translate_doc(sem, lang, ver, slug, max_chunk_chars, model_tier, force) for lang, ver, slug in doc_list),
    return_exceptions=True,
)

ok_cnt = sum(1 for r in res if isinstance(r, dict) and r.get("status") == "ok")
skip_cnt = sum(1 for r in res if isinstance(r, dict) and r.get("status") == "skipped")
fail_items = [r for r in res if not (isinstance(r, dict) and r.get("status") in ("ok", "skipped"))]

log(f"SUMMARY: total={len(doc_list)}, ok={ok_cnt}, skipped={skip_cnt}, failed={len(fail_items)}")
for f in fail_items:
    log(f"FAILED: {f}")

print(json.dumps({
    "total": len(doc_list),
    "ok": ok_cnt,
    "skipped": skip_cnt,
    "failed": [str(x) for x in fail_items],
}, ensure_ascii=False, indent=2))
