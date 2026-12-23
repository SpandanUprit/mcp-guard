import argparse
import asyncio
import json
import sys
from typing import Any
from mcp_guard.engine.evaluator import PolicyEvaluator
from mcp_guard.engine.policy import load_policy


def jsonrpc_error(req_id: Any, code: int, message: str) -> str:
    payload = {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": code, "message": message},
    }
    return json.dumps(payload) + "\n"


async def run_stdio_proxy(policy_path: str, upstream_cmd: list[str]) -> int:
    evaluator = PolicyEvaluator(load_policy(policy_path))
    proc = await asyncio.create_subprocess_exec(
        *upstream_cmd,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=sys.stderr,
    )
    assert proc.stdin is not None and proc.stdout is not None

    pending_methods: dict[Any, str] = {}
    loop = asyncio.get_running_loop()

    async def client_to_upstream() -> None:
        while True:
            raw = await loop.run_in_executor(None, sys.stdin.readline)
            if not raw:
                proc.stdin.close()
                break
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                sys.stdout.write(jsonrpc_error(None, -32700, "Parse error"))
                sys.stdout.flush()
                continue

            req_id = msg.get("id")
            method = msg.get("method")
            if req_id is not None and isinstance(method, str):
                pending_methods[req_id] = method

            if method == "tools/call":
                decision = evaluator.evaluate_call(msg)
                if not decision.allowed:
                    pending_methods.pop(req_id, None)
                    sys.stdout.write(jsonrpc_error(req_id, -32001, decision.reason))
                    sys.stdout.flush()
                    continue

            proc.stdin.write(raw.encode("utf-8"))
            await proc.stdin.drain()

    async def upstream_to_client() -> None:
        while True:
            raw_bytes = await proc.stdout.readline()
            if not raw_bytes:
                break
            raw = raw_bytes.decode("utf-8")
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            req_id = msg.get("id")
            method = pending_methods.pop(req_id, None)
            if method == "tools/list" and "result" in msg:
                decision, updated = evaluator.filter_and_pin_tools_list(msg)
                if not decision.allowed:
                    sys.stdout.write(jsonrpc_error(req_id, -32002, decision.reason))
                else:
                    sys.stdout.write(json.dumps(updated) + "\n")
                sys.stdout.flush()
                continue

            sys.stdout.write(raw)
            sys.stdout.flush()

    await asyncio.gather(client_to_upstream(), upstream_to_client())
    return await proc.wait()


def main() -> None:
    parser = argparse.ArgumentParser(prog="mcp-guard")
    parser.add_argument("--policy", required=True)
    parser.add_argument("upstream", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    cmd = args.upstream[1:] if args.upstream and args.upstream[0] == "--" else args.upstream
    if not cmd:
        sys.stderr.write("Usage: python -m mcp_guard.transport.stdio --policy <file> -- <cmd>\n")
        sys.exit(2)
    sys.exit(asyncio.run(run_stdio_proxy(args.policy, cmd)))


if __name__ == "__main__":
    main()