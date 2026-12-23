# MCP Guard

A deterministic policy proxy that sits transparently between an AI agent and its MCP (Model Context Protocol) servers, blocking dangerous tool calls, poisoned tool descriptions, and indirect prompt injections—backed by a reproducible red-team evaluation suite.

## Core Thesis

An AI agent cannot be its own security boundary. Because control plane (instructions) and data plane (untrusted tool outputs) collapse inside a probabilistic model, enforcement must live outside the model in a deterministic, protocol-aware Policy Enforcement Point (PEP).

## Current Status (Milestone 1)

- [x] **Milestone 1:** Transport-agnostic policy engine, default-deny YAML allowlists (`extra="forbid"`), `tools/list` filtering & SHA-256 schema rug-pull pinning, `stdio` proxy wrapper, and `filesystem` mock server.
- [ ] **Milestone 2:** Argument schema validation (path traversal & glob defense), hash-chained JSONL audit log, `verify-log`, `replay`, and `git` mock server.
- [ ] **Milestone 3:** Out-of-band human-approval gate (`127.0.0.1` IPC + CLI) and `email` mock server.
- [ ] **Milestone 4:** Tool-result prompt-injection & secret scanner + `--dry-run` mode.
- [ ] **Milestone 5:** 100+ case deterministic eval suite, live-agent E2E demo, p50/p99 latency benchmarks, and write-up.

## Architecture

```text
[AI Agent] <-- stdin/stdout --> [ stdio.py ] <-- stdin/stdout --> [Upstream MCP Server]
                                     |
                              (JSON-RPC dict)
                                     v
                            [ PolicyEvaluator ]
                            ├── policy.py   (default-deny YAML)
                            └── pinning.py  (SHA-256 schema pins)