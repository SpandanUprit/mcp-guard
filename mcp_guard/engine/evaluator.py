from dataclasses import dataclass
from typing import Any
from mcp_guard.engine.pinning import SchemaPinner
from mcp_guard.engine.policy import Policy


@dataclass(frozen=True)
class Decision:
    allowed: bool
    action: str
    reason: str


class PolicyEvaluator:
    def __init__(self, policy: Policy) -> None:
        self.policy = policy
        self.pinner = SchemaPinner()

    def evaluate_call(self, message: dict[str, Any]) -> Decision:
        params = message.get("params") or {}
        tool_name = params.get("name")
        if not isinstance(tool_name, str) or not tool_name:
            return Decision(False, "block", "Missing or invalid tool name")

        action = self.policy.action_for(tool_name)
        if action == "allow":
            return Decision(True, "allow", f"Allowed by policy: {tool_name}")
        return Decision(False, "block", f"Blocked by policy ({action}): {tool_name}")

    def filter_and_pin_tools_list(self, response: dict[str, Any]) -> tuple[Decision, dict[str, Any]]:
        result = response.get("result")
        if not isinstance(result, dict) or not isinstance(result.get("tools"), list):
            return Decision(True, "allow", "No tools list to filter"), response

        filtered_tools: list[dict[str, Any]] = []
        for tool in result["tools"]:
            name = tool.get("name", "")
            if self.policy.action_for(name) == "deny":
                continue
            ok, _ = self.pinner.verify_or_pin(tool)
            if not ok:
                return (Decision(False, "block", f"Schema rug-pull detected for tool: {name}"), response)
            filtered_tools.append(tool)

        updated = {**response, "result": {**result, "tools": filtered_tools}}
        return Decision(True, "allow", f"Exposed {len(filtered_tools)} tools"), updated