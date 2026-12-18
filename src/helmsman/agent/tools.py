"""Workspace tools for the Developer Agent.

Every call goes through `ToolExecutor.run`: the policy decides, the call is
written to the audit log (allowed or not), and only then does it execute.
Commands run without a shell, with a minimal environment that holds no
secrets and no proxy settings, so they cannot reach the network.
"""

import json
import os
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field, field_validator

from helmsman.agent import policy as pol
from helmsman.config import Policy

MAX_READ_LINES = 500
MAX_LIST = 400
MAX_SEARCH_LINES = 150
MAX_OUTPUT_CHARS = 6000
MAX_WRITE_BYTES = 200_000

AuditFn = Callable[[str, dict[str, Any], bool, str, str, float], None]


def agent_env(home: Path) -> dict[str, str]:
    """Just enough to run uv and dotnet offline from pre-filled caches."""
    real_home = Path.home()
    home.mkdir(parents=True, exist_ok=True)
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "LANG": "C.UTF-8",
        "UV_OFFLINE": "1",
        "UV_CACHE_DIR": os.environ.get("UV_CACHE_DIR", str(real_home / ".cache" / "uv")),
        "UV_PYTHON_INSTALL_DIR": os.environ.get(
            "UV_PYTHON_INSTALL_DIR", str(real_home / ".local" / "share" / "uv" / "python")
        ),
        "NUGET_PACKAGES": os.environ.get("NUGET_PACKAGES", str(real_home / ".nuget" / "packages")),
        "DOTNET_CLI_HOME": str(home),
        "DOTNET_NOLOGO": "1",
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }


def tail(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    return text if len(text) <= limit else "…(truncated)…\n" + text[-limit:]


@dataclass(frozen=True)
class Result:
    allowed: bool
    reason: str
    text: str


def refused(decision: pol.Decision) -> Result:
    return Result(False, decision.reason, f"ERROR: refused by policy: {decision.reason}")


class ListArgs(BaseModel):
    directory: str = Field(default=".", description="Directory relative to the repo root")


class ReadArgs(BaseModel):
    path: str
    start_line: int = Field(default=1, ge=1)
    end_line: int | None = Field(default=None, ge=1)


class SearchArgs(BaseModel):
    pattern: str = Field(description="Extended regular expression")
    directory: str = "."


class WriteArgs(BaseModel):
    path: str
    content: str


class ReplaceArgs(BaseModel):
    path: str
    old: str = Field(description="Exact text to replace; must occur exactly once")
    new: str


class CommandArgs(BaseModel):
    argv: list[str] = Field(
        description='Command as a list, e.g. ["uv", "run", "--frozen", "pytest", "-q"]'
    )
    cwd: str = Field(default=".", description="Directory relative to the repo root")

    @field_validator("argv", mode="before")
    @classmethod
    def _decode_json_string(cls, value: Any) -> Any:
        """Models sometimes send the list JSON-encoded as a string. Decode it; the
        policy still checks the result like any other argv."""
        if isinstance(value, str) and value.lstrip().startswith("["):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return value


class FinishArgs(BaseModel):
    summary: str = Field(description="What you changed and why, in a few sentences")


class ToolExecutor:
    def __init__(self, root: Path, policy: Policy, audit: AuditFn, home: Path) -> None:
        self.root = root.resolve()
        self.policy = policy
        self.audit = audit
        self.env = agent_env(home)

    # -- dispatch ----------------------------------------------------------
    def run(self, name: str, args: dict[str, Any]) -> str:
        start = time.monotonic()
        handler = self._handlers().get(name)
        if handler is None:
            result = Result(False, "unknown tool", f"ERROR: unknown tool {name!r}")
        else:
            model, fn = handler
            try:
                result = fn(model.model_validate(args))
            except Exception as exc:  # noqa: BLE001 - bad arguments are reported back to the model
                result = Result(True, "allowed", f"ERROR: {type(exc).__name__}: {str(exc)[:500]}")
        self.audit(
            name,
            args,
            result.allowed,
            result.reason,
            result.text,
            (time.monotonic() - start) * 1000,
        )
        return result.text

    def _handlers(self) -> dict[str, tuple[type[BaseModel], Callable[[Any], Result]]]:
        return {
            "list_files": (ListArgs, self.list_files),
            "read_file": (ReadArgs, self.read_file),
            "search": (SearchArgs, self.search),
            "write_file": (WriteArgs, self.write_file),
            "replace_in_file": (ReplaceArgs, self.replace_in_file),
            "run_command": (CommandArgs, self.run_command),
        }

    @staticmethod
    def schemas() -> list[StructuredTool]:
        """Tool definitions given to the model. Execution never goes through these."""

        def stub(**_: Any) -> str:
            raise RuntimeError("executed by ToolExecutor")

        specs: list[tuple[str, type[BaseModel], str]] = [
            ("list_files", ListArgs, "List files under a directory (tracked and new files)."),
            ("read_file", ReadArgs, "Read a text file with line numbers, optionally a line range."),
            ("search", SearchArgs, "Search file contents with a regex; returns path:line:text."),
            ("write_file", WriteArgs, "Create or overwrite a file with the given content."),
            ("replace_in_file", ReplaceArgs, "Replace one exact occurrence of text in a file."),
            (
                "run_command",
                CommandArgs,
                "Run an allowlisted command (no shell). Returns exit code and output.",
            ),
            ("finish", FinishArgs, "Call when the change is complete and tests pass."),
        ]
        return [
            StructuredTool.from_function(func=stub, name=n, description=d, args_schema=m)
            for n, m, d in specs
        ]

    # -- tools -------------------------------------------------------------
    def _git(self, *args: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        return proc.stdout

    def list_files(self, a: ListArgs) -> Result:
        decision, rel = pol.check_read(self.policy, self.root, a.directory)
        if rel is None:
            return refused(decision)
        prefix = "" if str(rel) == "." else f"{rel}/"
        files = sorted(
            set(self._git("ls-files").splitlines())
            | set(self._git("ls-files", "--others", "--exclude-standard").splitlines())
        )
        shown = [
            f
            for f in files
            if f.startswith(prefix) and pol.check_read(self.policy, self.root, f)[1]
        ]
        more = f"\n…and {len(shown) - MAX_LIST} more" if len(shown) > MAX_LIST else ""
        return Result(True, "allowed", "\n".join(shown[:MAX_LIST]) + more or "(no files)")

    def read_file(self, a: ReadArgs) -> Result:
        decision, rel = pol.check_read(self.policy, self.root, a.path)
        if rel is None:
            return refused(decision)
        path = self.root / rel
        if not path.is_file():
            return Result(True, "allowed", f"ERROR: {rel} is not a file")
        lines = path.read_text(errors="replace").splitlines()
        end = min(a.end_line or len(lines), len(lines), a.start_line + MAX_READ_LINES - 1)
        body = "\n".join(f"{n:5} {lines[n - 1]}" for n in range(a.start_line, end + 1))
        note = (
            f"\n(lines {a.start_line}-{end} of {len(lines)})"
            if end < len(lines) or a.start_line > 1
            else ""
        )
        return Result(True, "allowed", (body or "(empty file)") + note)

    def search(self, a: SearchArgs) -> Result:
        decision, rel = pol.check_read(self.policy, self.root, a.directory)
        if rel is None:
            return refused(decision)
        out = self._git("grep", "-n", "-I", "-E", "--untracked", "-e", a.pattern, "--", str(rel))
        lines = [
            ln
            for ln in out.splitlines()
            if pol.check_read(self.policy, self.root, ln.split(":", 1)[0])[1]
        ]
        more = (
            f"\n…{len(lines) - MAX_SEARCH_LINES} more matches"
            if len(lines) > MAX_SEARCH_LINES
            else ""
        )
        return Result(True, "allowed", "\n".join(lines[:MAX_SEARCH_LINES]) + more or "(no matches)")

    def write_file(self, a: WriteArgs) -> Result:
        decision, rel = pol.check_write(self.policy, self.root, a.path)
        if rel is None:
            return refused(decision)
        if len(a.content.encode()) > MAX_WRITE_BYTES:
            return Result(True, "allowed", f"ERROR: content larger than {MAX_WRITE_BYTES} bytes")
        target = self.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(a.content)
        return Result(True, "allowed", f"wrote {rel} ({len(a.content.splitlines())} lines)")

    def replace_in_file(self, a: ReplaceArgs) -> Result:
        decision, rel = pol.check_write(self.policy, self.root, a.path)
        if rel is None:
            return refused(decision)
        target = self.root / rel
        if not target.is_file():
            return Result(True, "allowed", f"ERROR: {rel} does not exist")
        text = target.read_text()
        count = text.count(a.old)
        if count != 1:
            return Result(
                True,
                "allowed",
                f"ERROR: `old` occurs {count} times in {rel}; it must occur exactly once",
            )
        target.write_text(text.replace(a.old, a.new))
        return Result(True, "allowed", f"edited {rel}")

    def run_command(self, a: CommandArgs) -> Result:
        decision = pol.check_command(self.policy, a.argv)
        if not decision.allowed:
            return refused(decision)
        cwd_decision, cwd = pol.check_read(self.policy, self.root, a.cwd)
        if cwd is None or not (self.root / cwd).is_dir():
            return (
                refused(cwd_decision)
                if cwd is None
                else Result(True, "allowed", f"ERROR: {a.cwd} is not a directory")
            )
        try:
            proc = subprocess.run(
                a.argv,
                cwd=self.root / cwd,
                env=self.env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=self.policy.command_timeout_seconds,
                check=False,
            )
            text = f"exit code {proc.returncode}\n{tail(proc.stdout)}"
        except subprocess.TimeoutExpired:
            text = f"ERROR: timed out after {self.policy.command_timeout_seconds}s"
        except FileNotFoundError as exc:
            text = f"ERROR: {exc}"
        return Result(True, "allowed", text)
