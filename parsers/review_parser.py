import re

REWRITE_SECTION_RE = re.compile(
    r"(?:^|\n)(?:#{1,3}\s*)?(?:Suggested\s+[Rr]ewrite|🔧[^\n]*)[^\n]*\n+```(\w*)\n([\s\S]*?)```",
    re.IGNORECASE,
)

FIRST_CODE_BLOCK_RE = re.compile(r"```(\w*)\n([\s\S]*?)```")


def extract_suggested_code(reply: str) -> dict[str, str | None]:
    """Extract the suggested rewrite code block from a review message."""
    match = REWRITE_SECTION_RE.search(reply)
    if not match:
        match = FIRST_CODE_BLOCK_RE.search(reply)

    if not match:
        return {"suggested_code": None, "suggested_language": None}

    language = match.group(1).strip() or None
    code = match.group(2).strip()
    return {
        "suggested_code": code or None,
        "suggested_language": language,
    }
