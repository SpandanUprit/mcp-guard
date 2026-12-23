from pathlib import Path
from typing import Literal
import yaml
from pydantic import BaseModel, ConfigDict, Field


class ToolRule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["allow", "deny", "require_approval"] = "deny"


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: str = "1.0"
    mode: Literal["enforce", "dry_run"] = "enforce"
    default_action: Literal["deny", "allow"] = "deny"
    tools: dict[str, ToolRule] = Field(default_factory=dict)

    def action_for(self, tool_name: str) -> str:
        rule = self.tools.get(tool_name)
        return rule.action if rule else self.default_action


def load_policy(path: str | Path) -> Policy:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    return Policy.model_validate(data)