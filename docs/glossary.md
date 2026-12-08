# Glossary

Terms used in this course. Definitions match how the late-2026 libraries in this repo actually behave.

| Term | Meaning |
| --- | --- |
| Agent | A model in a loop. Each turn it may return a tool call. Your code runs the tool, appends the result, and calls the model again until it stops. |
| Harness | The program around the model: the system prompt, the tool menu, the loop that calls the model and runs tools, and the stop. `create_agent` is a harness. Module 01b writes a small one by hand. |
| Workflow | A path your code chooses in advance. More predictable than an agent, because the model does not pick the next step. |
| Tool calling | The model returns a function name and JSON arguments. Your process executes them. The model does not run the function itself. |
| ReAct | The reason, act, observe cycle behind most tool-calling agents. |
| LangChain | The integration layer: chat models, tools, vector stores, and `create_agent`. |
| `create_agent` | The current LangChain 1.x function that builds an agent graph. `create_react_agent` from `langgraph.prebuilt` is the older entry point still copied in old tutorials. |
| LangGraph | The runtime under that agent: state, nodes, edges, checkpoints, interrupts. |
| StateGraph | A graph you assemble yourself. Nodes are functions. Edges say what runs next. |
| Checkpointer | Saves graph state after steps, keyed by `thread_id`. `InMemorySaver` dies with the process. `SqliteSaver` survives a restart on one machine. |
| Thread | One conversation's checkpoint history. Pass `{"configurable": {"thread_id": "..."}}` when you invoke a graph that has a checkpointer. |
| Interrupt | A pause. State is saved. You resume with `Command(resume=...)`. |
| Human-in-the-loop | A person approves, edits, or rejects a tool call before it runs. This repo uses `HumanInTheLoopMiddleware` on `rollout_restart`. |
| LangSmith | LangChain's hosted tracing, eval, and deployment product. The Developer plan includes 5,000 base traces a month. Do not add a payment method, and do not send work data. |
| Studio | The graph debugger at smith.langchain.com. `langgraph dev` serves your graph locally and Studio connects to it. Sign-in is a LangSmith account. |
| MCP | Model Context Protocol. An open protocol for tools and data. A host starts a server, lists tools, and calls them. |
| MCP server | The process that exposes tools. This repo's server is `ops_agent/mcp_server.py`, built with the MCP Python SDK's `MCPServer`. |
| MCPAdapter | LangChain's beta client (`langchain.mcp`) that turns an MCP server into LangChain tools. It needs `langchain[mcp]`. |
| `langchain-mcp-adapters` | The previous client package. Version 0.3 pins the MCP SDK below 2, so this repo does not install it. |
| RAG | Retrieval-augmented generation. Fetch passages and put them in the prompt instead of hoping the model memorized them. |
| Embedding | A list of numbers that represents a piece of text so you can compare it with other pieces. |
| Lexical embeddings | The default in this lab. Each dimension counts a token. Free and deterministic. No synonyms. |
| Vector store | An index searched by those numbers. This lab uses Chroma in-process. |
| Chunking | Splitting a document before embedding it, so a hit is a passage and not the whole file. |
| Context window | How much text the model can see in one call, measured in tokens. |
| Token | A piece of text the model reads or writes. Not a word. English is often around 4 characters per token. That ratio is a rough estimate, not the model's tokenizer. |
| Context engineering | Choosing what is allowed into the window: instructions, history, retrieved text, tool output. |
| Sampling | How the model picks the next token. Temperature 0 is the stable setting for tool calls in this lab. |
| Structured output | Asking the model for a value that matches a schema, such as a Pydantic model, instead of free prose. |
| Trace | One run, made of spans. The same idea as a distributed trace. |
| Span | One step in a trace: a model call, a tool call, a retrieval. |
| Phoenix | Arize's open-source tracing UI. This lab runs it in Docker on localhost. |
| Eval | A check over a dataset. It can be pass/fail or a score. |
| Trajectory eval | Did the agent call the expected tools, in an acceptable order? |
| LLM-as-judge | A second model grades an answer. This repo also ships a rubric judge that only checks whether expected phrases appear. |
| Guardrails | Filters on the way in and the way out: denied tools, secret redaction, untrusted-document wrapping. |
| Prompt injection | Instructions hidden in content the model reads: a runbook, a web page, a tool result. |
| Allowlist | The short list of verbs and resources a tool will actually run. Everything else is refused before the process starts. |
| Ollama | A local model server. On a Mac, the native app uses Metal. A container on macOS does not. |
| kind | Kubernetes in Docker, for a disposable cluster. This lab's cluster is named `agent-lab`. Its context is `kind-agent-lab`. |
| MLOps | Versioning, evaluation, and deployment for trained models: data, training runs, a registry, an endpoint. |
| LLMOps | The same discipline for LLM applications: prompts, tools, traces, evals, cost, and safety. The model is usually one you did not train. |
| Bedrock | AWS's managed model API. In this course it is a diagram, not an account. |
| Converse API | Bedrock's chat API. The LangChain class is `ChatBedrockConverse` in `langchain-aws`. |
| Inference profile | A Bedrock id that routes a model call across regions. |
| Knowledge Bases | Bedrock's managed retrieval. The local stand-in is Chroma. |
| Guardrails (Bedrock) | A Bedrock policy for content and PII. The local stand-in is the code in `guardrails.py` plus the tool allowlist. |
| AgentCore | AWS's runtime for agents you bring in your own framework. Runtime, memory, gateway, identity, observability. Nothing here creates it. |
| AgentCore Gateway | Turns APIs into MCP tools with auth. The local stand-in is a stdio MCP server. Terraform: `aws_bedrockagentcore_gateway` and `aws_bedrockagentcore_gateway_target`. |
| AgentCore Runtime | The managed process that runs your container. Terraform: `aws_bedrockagentcore_agent_runtime`. The attributes are `agent_runtime_id` and `agent_runtime_arn`, not `id`. |
| Workload identity | An AgentCore identity object (`aws_bedrockagentcore_workload_identity`). It is not a Cognito user pool. Inbound callers still use IAM or a JWT authorizer. |
| Bedrock Agent | A managed agent: AWS runs the loop. You attach action groups, a knowledge base, and a guardrail. Terraform: `aws_bedrockagent_agent`. |
| Action group | A Bedrock Agent tool, usually a Lambda plus an OpenAPI schema. Terraform: `aws_bedrockagent_agent_action_group`. `agent_version` is `DRAFT` until you alias it. |
| Agent alias | A stable id for a prepared agent version. Terraform: `aws_bedrockagent_agent_alias`. Invoke with `bedrock-agent-runtime` `invoke_agent`. |
| Knowledge base association | The link from an agent to a knowledge base. The resource is `aws_bedrockagent_agent_knowledge_base_association`, not `aws_bedrockagent_agent_knowledge_base`. |
| S3 Vectors | A vector index in S3. Terraform: `aws_s3vectors_vector_bucket` and `aws_s3vectors_index`. A Knowledge Base selects it with `storage_configuration.type = "S3_VECTORS"`. |
| SageMaker | AWS training and hosting for models you train. Classic MLOps. Agents in this course call a ready-made model, so SageMaker stays background knowledge. |
| MLflow | Open-source experiment tracking and a model registry. Useful when you train or fine-tune. Not required to run this agent. |

## Versions this glossary was written against

Checked on 30 November 2026 against PyPI:

| Package | Version in this repo's lock |
| --- | --- |
| langchain | 1.5.2 |
| langgraph | 1.2.24 |
| langchain-ollama | 1.2.0 |
| langchain-chroma | 1.2.0 |
| langgraph-cli | 0.4.44 |
| langgraph-checkpoint-sqlite | 3.1.3 |
| mcp (Python SDK) | 2.3.0 |
| fastmcp (pulled by `langchain[mcp]`) | 4.2.6 |
| arize-phoenix-otel | 0.17.3 |
| openinference-instrumentation-langchain | 0.1.90 |

`langchain` 1.5 requires Python 3.11 or newer.
