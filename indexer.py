import os
import pathspec

EXCLUDED_DIRS = {
    '.git', 'node_modules', '__pycache__',
    '.venv', 'venv', 'dist', 'build', '.next',
    'coverage', '.mypy_cache', '.pytest_cache'
}

SUPPORTED_EXTENSIONS = {
    '.py', '.ts', '.tsx', '.js', '.jsx',
    '.go', '.rs', '.java', '.cpp', '.c', '.h',
    '.cs', '.rb', '.php', '.swift', '.kt'
}

def index_repository(repo_path: str) -> dict[str, str]:
    """
    Recursively index the repository at the given path, returning a mapping of file paths to their contents.
    """

    gitignore = os.path.join(repo_path, '.gitignore')
    spec = None
    if os.path.exists(gitignore):
        with open(gitignore, 'r') as f:
            spec = pathspec.PathSpec.from_lines('gitwildmatch', f) 

    indexed: dict[str, str] = {}

    for dirpath, dirnames, filenames in os.walk(repo_path):
        # Skip excluded directories
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]

        for filename in filenames:
            filepath = os.path.join(dirpath, filename)
            relpath = os.path.relpath(filepath, repo_path)

            # Skip files that don't match supported extensions
            if not any(relpath.endswith(ext) for ext in SUPPORTED_EXTENSIONS):
                continue

            # Skip files ignored by .gitignore
            if spec and spec.match_file(relpath):
                continue

            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    indexed[relpath] = f.read()
            except Exception as e:
                print(f"Error reading {filepath}: {e}")

    return indexed

def build_context_string(indexed: dict[str, str], max_chars: int = 30000) -> str:
    """
    Flattens the indexed files into a single prompt-ready string.
    Stops adding files once max_chars is reached.
    """

    parts: list[str] = []
    total = 0

    for rel_path, content in indexed.items():
        chunk = f"\n\n### FILE: {rel_path}\n```\n{content}\n```"
        if total + len(chunk) > max_chars:
            parts.append("\n\n[... remaining files omitted due to context limit ...]")
            break 
        parts.append(chunk)
        total += len(chunk)
    
    return ''.join(parts)