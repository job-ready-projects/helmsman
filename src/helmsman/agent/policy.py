"""What the Developer Agent may read, write and run. Pure functions, checked
before every tool call; the model never sees a way around them."""

from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath

from helmsman.config import Policy


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


ALLOW = Decision(True, "allowed")


def _deny(reason: str) -> Decision:
    return Decision(False, reason)


def normalise(root: Path, path: str) -> PurePosixPath | Decision:
    """Turn an agent-supplied path into a clean path relative to the repo root."""
    if not path or "\x00" in path:
        return _deny("empty or invalid path")
    candidate = PurePosixPath(path.replace("\\", "/"))
    if candidate.is_absolute():
        return _deny("absolute paths are not allowed")
    if ".." in candidate.parts:
        return _deny("'..' is not allowed in paths")
    resolved = (root / candidate).resolve()
    if not resolved.is_relative_to(root.resolve()):
        return _deny("path resolves outside the workspace (symlink?)")
    return PurePosixPath(resolved.relative_to(root.resolve()).as_posix())


def _is_denied(policy: Policy, rel: PurePosixPath) -> str | None:
    text = rel.as_posix()
    for pattern in policy.denied:
        if pattern.endswith("/"):
            if text == pattern.rstrip("/") or text.startswith(pattern):
                return f"{pattern} is off limits"
        elif fnmatch(text, pattern) or fnmatch(rel.name, pattern.removeprefix("**/")):
            return f"files matching {pattern} are off limits"
    return None


def check_read(policy: Policy, root: Path, path: str) -> tuple[Decision, PurePosixPath | None]:
    rel = normalise(root, path)
    if isinstance(rel, Decision):
        return rel, None
    denied = _is_denied(policy, rel)
    return (_deny(denied), None) if denied else (ALLOW, rel)


def check_write(policy: Policy, root: Path, path: str) -> tuple[Decision, PurePosixPath | None]:
    decision, rel = check_read(policy, root, path)
    if rel is None:
        return decision, None
    if not any(rel.as_posix().startswith(w) for w in policy.writable):
        return _deny(f"writes are only allowed under {', '.join(policy.writable)}"), None
    return ALLOW, rel


def check_command(policy: Policy, argv: list[str]) -> Decision:
    """Allowed when argv starts with one of the allowlisted prefixes. No shell is
    ever used, so metacharacters are plain arguments; still, refuse them so a
    confused agent gets a clear message."""
    if not argv or not all(isinstance(a, str) and a for a in argv):
        return _deny("command must be a non-empty list of strings")
    if any(ch in arg for arg in argv for ch in ";|&`$<>\n"):
        return _deny("shell metacharacters are not allowed; commands run without a shell")
    for prefix in policy.commands:
        if argv[: len(prefix)] == prefix:
            return ALLOW
    allowed = "; ".join(" ".join(p) for p in policy.commands)
    return _deny(f"command not allowed. Allowed prefixes: {allowed}")
