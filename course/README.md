# Course

A hands-on path from "an LLM returns text" to a small ops agent you can trace, test, and map onto AWS. Plan on 3 to 5 hours a week for about 6 weeks. Week 1 is longer: it includes the from-scratch harness. Every lab stays on the laptop.

| Week | Modules | You end the week able to |
| --- | --- | --- |
| 1 | [00](00-setup-and-safety/README.md), [01](01-llm-fundamentals/README.md), [01b](01b-harness-from-scratch/README.md), [02](02-first-agent/README.md) | Write a tool-calling loop by hand, then run the same loop with `create_agent`, in a shell that cannot see work credentials |
| 2 | [03](03-langgraph/README.md) | Read a StateGraph, resume a thread, and stop a write for approval |
| 3 | [04](04-rag-and-memory/README.md) | Index runbooks and put only the relevant passages in the window |
| 4 | [05](05-tools-and-mcp/README.md) | Expose read-only tools over MCP and an allowlisted kubectl |
| 5 | [06](06-observability/README.md), [07](07-evals/README.md) | Read a trace and fail a change when the tool trajectory regresses |
| 6 | [08](08-production-llmops/README.md), [09](09-aws-mapping/README.md), [10](10-capstone/README.md) | Package the agent, name the AWS counterpart of each box, and walk the capstone |
| later | [11](11-deploy-to-aws/README.md) | Read a Bedrock Agent and an AgentCore deploy. Do not apply it. |

Start at [module 00](00-setup-and-safety/README.md). The code you build toward lives in [`ops-agent/`](../ops-agent/).

The [glossary](../docs/glossary.md) is worth keeping open. The root [README](../README.md) has the domain map and the AWS table.
