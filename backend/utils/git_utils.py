import base64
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
GIT_TIMEOUT_SECONDS = 300


def _git_env(token: str | None) -> dict:
    """
    Environment for git. Challenge repos are private, so the platform's GitHub
    token is sent as an HTTP header configured through the environment - never
    in the URL or the arguments, where it could end up in an error message.
    """
    env = {
        **os.environ,
        # Never wait for a human: no terminal prompt, no credential-manager window.
        "GIT_TERMINAL_PROMPT": "0",
        "GCM_INTERACTIVE": "never",
    }
    config = {"credential.helper": "", "core.symlinks": "false"}
    if token:
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        config["http.https://github.com/.extraheader"] = f"AUTHORIZATION: basic {basic}"
    env["GIT_CONFIG_COUNT"] = str(len(config))
    for i, (key, value) in enumerate(config.items()):
        env[f"GIT_CONFIG_KEY_{i}"] = key
        env[f"GIT_CONFIG_VALUE_{i}"] = value
    return env


def _run_git(args: list[str], cwd: str, env: dict) -> None:
    try:
        result = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, env=env, timeout=GIT_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"git {args[0]} timed out after {GIT_TIMEOUT_SECONDS} seconds") from None
    if result.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed: {result.stderr.strip()}")


def get_code_from_repo(clone_url: str, commit_hash: str) -> str:
    """
    Fetches a repository at a specific commit and returns the content of every
    source file, concatenated with a header line per file.

    Blocking (runs git); call it with asyncio.to_thread from async code.
    """
    env = _git_env(os.getenv("GITHUB_ACCESS_TOKEN"))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp_dir:
        _run_git(["init", "--quiet"], temp_dir, env)
        _run_git(["fetch", "--quiet", "--depth", "1", clone_url, commit_hash], temp_dir, env)
        _run_git(["checkout", "--quiet", "FETCH_HEAD"], temp_dir, env)

        root = Path(temp_dir)
        files = []
        for path in sorted(root.rglob("*")):
            relative = path.relative_to(root)
            # Symlinks are skipped: a committed link could point at a file on this server.
            if path.is_symlink() or not path.is_file() or path.suffix.lower() not in CODE_FILE_EXTENSIONS:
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
