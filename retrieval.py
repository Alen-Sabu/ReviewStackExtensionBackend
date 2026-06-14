import os
import re
from typing import TypedDict


PRIORITY = {
    "target_file": 0,
    "same_directory": 1,
    "import": 2,
    "symbol_reference": 3,
    "related_content": 4,
}

RESOLVE_EXTENSIONS = (
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".py",
    ".go",
    ".rs",
    ".java",
    ".cpp",
    ".c",
    ".h",
    ".cs",
    ".rb",
    ".php",
)
IMPORT_PATTERNS = {
    "python": [
        re.compile(r"^\s*from\s+(\S+)\s+import", re.MULTILINE),
        re.compile(r"^\s*import\s+(\S+)", re.MULTILINE),
    ],
    "typescript": [
        re.compile(r"""from\s+['"]([^'"]+)['"]"""),
        re.compile(r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)"""),
    ],
    "javascript": [
        re.compile(r"""from\s+['"]([^'"]+)['"]"""),
        re.compile(r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)"""),
    ],
}
# Map review "language" field to pattern group
LANG_ALIASES = {
    "python": "python",
    "typescript": "typescript",
    "ts": "typescript",
    "javascript": "javascript",
    "js": "javascript",
    "jsx": "javascript",
    "tsx": "typescript",
}
SYMBOL_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
MAX_SYMBOLS = 8


class Candidate(TypedDict):
    reason: str
    score: int
    content: str


def normailze_rel_path(file_path: str, repo_path: str) -> str:
    if os.path.isabs(file_path):
        rel = os.path.relpath(file_path, repo_path)
    else:
        rel = file_path
    return rel.replace("\\", "/")


def format_file_chunk(rel_path: str, content: str) -> str:
    return f"\n\n### FILE: {rel_path}\n```\n{content}\n```"


def resolve_import_to_indexed(
    import_path: str,
    current_rel: str,
    indexed: dict[str, str],
) -> list[str]:
    if not import_path.startswith("."):
        return []

    current_dir = os.path.dirname(current_rel).replace("\\", "/")
    base = os.path.normpath(os.path.join(current_dir, import_path)).replace("\\", "/")

    candidates: list[str] = []
    if base in indexed:
        candidates.append(base)

    for ext in RESOLVE_EXTENSIONS:
        p = base + ext
        if p in indexed:
            candidates.append(p)

    for ext in (".ts", ".tsx", ".js", ".jsx"):
        p = f"{base}/index{ext}"
        if p in indexed:
            candidates.append(p)

    # Deduplicate, preserve order
    seen: set[str] = set()
    out: list[str] = []
    for p in candidates:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def extract_imports(content: str, language: str) -> list[str]:
    lang_key = LANG_ALIASES.get(language.lower(), "javascript")
    patterns = IMPORT_PATTERNS.get(lang_key, IMPORT_PATTERNS["javascript"])
    found: list[str] = []

    for pat in patterns:
        found.extend(pat.findall(content))
    return found


def extract_symbols(function_code: str) -> list[str]:
    """Identifiers length >= 3; drop common noise."""
    stop = {
        "def",
        "class",
        "return",
        "if",
        "else",
        "for",
        "while",
        "try",
        "except",
        "import",
        "from",
        "async",
        "await",
        "const",
        "let",
        "var",
        "function",
        "true",
        "false",
        "null",
        "undefined",
        "self",
        "int",
        "str",
        "bool",
        "None",
        "print",
    }
    counts: dict[str, int] = {}
    for m in SYMBOL_RE.finditer(function_code):
        name = m.group(0)
        if name in stop:
            continue
        counts[name] = counts.get(name, 0) + 1
    ranked = sorted(counts.keys(), key=lambda s: (-counts[s], s))
    return ranked[:MAX_SYMBOLS]


def score_symbol_in_file(symbol: str, content: str) -> int:
    """Lightweight: definition/export sites, not every mention."""
    patterns = [
        rf"\bdef\s+{re.escape(symbol)}\b",
        rf"\bclass\s+{re.escape(symbol)}\b",
        rf"\bfunction\s+{re.escape(symbol)}\b",
        rf"\bexport\s+(?:default\s+)?(?:function|class|const)\s+{re.escape(symbol)}\b",
        rf"\bexport\s*\{{\s*[^}}]*\b{re.escape(symbol)}\b",
        rf"\b{re.escape(symbol)}\s*[=:]\s*(?:function|\()",
    ]
    score = 0
    for pat in patterns:
        if re.search(pat, content):
            score += 1
    return score


def add_candidate(
    candidates: dict[str, Candidate],
    path: str,
    reason: str,
    content: str,
    score: int = 0,
) -> None:
    if not path:
        return

    existing = candidates.get(path)
    new_pri = PRIORITY[reason]
    if existing is None:
        candidates[path] = {"reason": reason, "score": score, "content": content}
        return

    old_pri = PRIORITY[existing["reason"]]

    if new_pri < old_pri or (new_pri == old_pri and score > existing["score"]):
        candidates[path] = {"reason": reason, "score": score, "content": content}


def discover_candidates(
    indexed: dict[str, str],
    rel_path: str,
    function_code: str,
    language: str,
) -> dict[str, Candidate]:
    candidates: dict[str, Candidate] = {}

    # Target file: highest priority
    if rel_path in indexed:
        add_candidate(candidates, rel_path, "target_file", indexed[rel_path], score=100)

    current_content = indexed.get(rel_path, "")
    scan_content = (current_content + "\n" + function_code).strip()

    # Same directory: nearby files
    dir_path = os.path.dirname(rel_path).replace("\\", "/")
    for key in indexed:
        if key == rel_path:
            continue
        if os.path.dirname(key).replace("\\", "/") == dir_path:
            add_candidate(candidates, key, "same_directory", indexed[key], score=1)

    # Extract imports
    for imp in extract_imports(scan_content, language):
        for resolved in resolve_import_to_indexed(imp, rel_path, indexed):
            add_candidate(candidates, resolved, "import", indexed[resolved], score=10)

    # Symbol References
    symbols = extract_symbols(function_code)
    for key, content in indexed.items():
        if key == rel_path:
            continue
        total = sum(score_symbol_in_file(sym, content) for sym in symbols)
        if total > 0:
            add_candidate(candidates, key, "symbol_reference", content, score=total)

    return candidates


def pack_context(
    candidates: dict[str, Candidate],
    max_chars: int = 30000,
) -> dict:
    sorted_items = sorted(
        candidates.items(),
        key=lambda item: (PRIORITY[item[1]["reason"]], -item[1]["score"]),
    )

    parts: list[str] = []
    retrieved_context: list[dict] = []
    total = 0
    limit_hit = False

    for path, meta in sorted_items:
        content = meta["content"]
        chunk = format_file_chunk(path, content)

        if total + len(chunk) <= max_chars:
            parts.append(chunk)
            total += len(chunk)
            retrieved_context.append(
                {
                    "path": path,
                    "chars": len(content),
                    "reason": meta["reason"],
                    "score": meta["score"],
                    "truncated": False,
                }
            )

            continue

        remaining = max_chars - total
        if remaining <= 0:
            limit_hit = True
            break

        header = format_file_chunk(path, "")
        overhead = len(header)  # empty code block still has markers
        body_budget = remaining - overhead
        if body_budget > 200:
            truncated_body = content[: body_budget - 20] + "\n# ... truncated ..."
            chunk = format_file_chunk(path, truncated_body)
            parts.append(chunk)
            total += len(chunk)
            retrieved_context.append(
                {
                    "path": path,
                    "chars": len(truncated_body),
                    "reason": meta["reason"],
                    "score": meta["score"],
                    "truncated": True,
                }
            )
            limit_hit = True
            break

        limit_hit = True
        break

    if len(retrieved_context) < len(sorted_items):
        limit_hit = True

    return {
        "context": "".join(parts),
        "retrieved_context": retrieved_context,
        "context_limit_hit": limit_hit,
        "candidates_considered": len(candidates),
    }

def select_context_for_review(
    indexed: dict[str, str],
    repo_path: str,
    file_path: str,
    function_code: str,
    language: str,
    max_chars: int = 30000,
) -> dict:
    indexed = {k.replace("\\", "/"): v for k, v in indexed.items()}
    rel_path = normailze_rel_path(file_path, repo_path)
    candidates = discover_candidates(indexed, rel_path, function_code, language)
    return pack_context(candidates, max_chars)
