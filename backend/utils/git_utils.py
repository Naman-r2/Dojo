import os
import subprocess
import tempfile
from pathlib import Path

CODE_FILE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".html", ".css", ".scss",
    ".rb", ".php", ".cs", ".cpp", ".c", ".h", ".swift", ".kt", ".rs", ".sql",
}
# Vendored / generated directories that are not the participant's own work.
SKIPPED_DIRS = {".git", "node_modules", "venv", ".venv", "dist", "build", "__pycache__", "vendor", "target"}


def _authenticated_url(clone_url: str, token: str | None) -> str:
    """Challenge repos are private, so the clone needs the platform's GitHub token."""
    prefix = "https://github.com/"
    if token and clone_url.startswith(prefix):
        return f"https://x-access-token:{token}@github.com/{clone_url[len(prefix):]}"
    return clone_url


def _run_git(args: list[str], cwd: str | None, token: str | None) -> None:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env, timeout=300)
    if result.returncode != 0:
        stderr = result.stderr.replace(token, "***") if token else result.stderr
        raise RuntimeError(f"git {args[0]} failed: {stderr.strip()}")


def get_code_from_repo(clone_url: str, commit_hash: str) -> str:
    """
    Clones a repository at a specific commit and returns the content of every
    source file, concatenated with a header line per file.

    Blocking (runs git); call it with asyncio.to_thread from async code.
    """
    token = os.getenv("GITHUB_ACCESS_TOKEN")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:
        _run_git(["init", "--quiet"], temp_dir, token)
        _run_git(["fetch", "--quiet", "--depth", "1", _authenticated_url(clone_url, token), commit_hash], temp_dir, token)
        _run_git(["checkout", "--quiet", "FETCH_HEAD"], temp_dir, token)

        root = Path(temp_dir)
        files = []
        for path in sorted(root.rglob("*")):
            relative = path.relative_to(root)
            if not path.is_file() or path.suffix.lower() not in CODE_FILE_EXTENSIONS:
                continue
            if SKIPPED_DIRS.intersection(relative.parts):
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError) as e:
                print(f"[git] Could not read {relative}: {e}")
                continue
            files.append(f"# --- File: {relative.as_posix()} ---\n{content}")

        if not files:
            raise ValueError("No recognised source files were found in the repository.")
        return "\n\n".join(files)
