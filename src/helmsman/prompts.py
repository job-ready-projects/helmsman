"""Versioned prompts: prompts/<agent>/<version>.md, pinned by prompts/manifest.yaml.

A pinned prompt is immutable: changing its text without adding a new version
and re-pinning fails `load_prompt` (and the test suite), so every run records
exactly which prompt it used.
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import yaml

from helmsman.config import REPO_ROOT

PROMPTS_DIR = REPO_ROOT / "prompts"


class PromptIntegrityError(RuntimeError):
    pass


@dataclass(frozen=True)
class Prompt:
    agent: str
    version: str
    sha256: str
    template: str

    def render(self, **values: str) -> str:
        return self.template.format(**values)

    @property
    def ref(self) -> str:
        return f"{self.agent}/{self.version}@{self.sha256[:12]}"


def load_prompt(agent: str, prompts_dir: Path = PROMPTS_DIR) -> Prompt:
    manifest = yaml.safe_load((prompts_dir / "manifest.yaml").read_text())
    pin = manifest[agent]
    text = (prompts_dir / agent / f"{pin['version']}.md").read_text()
    digest = hashlib.sha256(text.encode()).hexdigest()
    if digest != pin["sha256"]:
        raise PromptIntegrityError(
            f"prompts/{agent}/{pin['version']}.md changed but is still pinned; "
            "add a new version file and update prompts/manifest.yaml"
        )
    return Prompt(agent, pin["version"], digest, text)
