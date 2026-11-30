# 09 — Mapping the lab to AWS

**Time:** 1.5 to 2 hours.
**You finish with:** a one-page map you could explain to another engineer, and a model-construction function that refuses to open Bedrock.

Nothing in this module creates an AWS resource. Do not add credentials to make the diagrams "real."

## Why this matters

You already know how to land a design in an AWS account: a service, an IAM policy, a Terraform resource, a bill. The agent stack feels new until you notice it is the same drawing with different product names. The point of the local lab was to make each box concrete. The point of this module is to be able to point at a box and say what you would ask your platform team for, and what would stay in your code.

If the table is easy to retell, you understand the domain. That was the week-6 exercise in the original plan. It is this module.

## What you'll learn

- The local component, the AWS service, and what actually changes in code or config.
- Bedrock Agents versus AgentCore, in one paragraph each.
- Where SageMaker and MLflow sit, and why they are not the critical path for this agent.
- The one-line model swap, and why this repo will not execute it.

## Prerequisites

- [Module 08](../08-production-llmops/README.md). You know what each local process does.

## The idea

```mermaid
flowchart TB
  user[User] --> runtime[Runtime<br/>langgraph dev or a container]
  runtime --> graph[LangGraph loop]
  graph --> model[Model API<br/>Ollama or Bedrock Converse]
  graph --> tools[Tools and MCP]
  tools --> data[Retrieval<br/>Chroma or Knowledge Bases]
  graph -. spans .-> obs[Traces<br/>Phoenix or CloudWatch]
```

| Local | On AWS | What changes |
| --- | --- | --- |
| Ollama | Bedrock, Converse API | `ChatBedrockConverse`, IAM, an inference profile id. The messages and tools stay. |
| `langgraph dev` or the lab container | AgentCore Runtime, or a container on ECS or Lambda | The same code, a different place it runs, with session isolation you no longer operate by hand. |
| SQLite checkpointer | AgentCore Memory | Managed short-term and long-term memory. You stop backing up a `.sqlite` file. |
| Local MCP servers | AgentCore Gateway | APIs and Lambda functions presented as MCP tools, with auth. |
| `GITHUB_TOKEN` in `.env` | AgentCore Identity, Secrets Manager | A credential per user, not a token in a file. |
| Chroma | Bedrock Knowledge Bases | Ingestion from S3, a managed vector store. Your chunking choices still matter. |
| System prompt plus the allowlist | Bedrock Guardrails plus IAM | Content filters at the platform, authorization still in IAM and in the tools. |
| Phoenix or LangSmith | AgentCore Observability and CloudWatch | OpenTelemetry either way. You change the exporter, not the habit of reading spans. |
| pytest dataset | Bedrock model evaluation jobs, plus the tests you already have | The CI tests stay. Managed evals are an extra place to score models you did not download. |

### Three AWS agent phrases that get mixed up

**Bedrock** is the model API. The [Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) is the chat call. In LangChain the class is `ChatBedrockConverse` in the `langchain-aws` package. You pass a model id or an inference profile id and a region. An inference profile is how Bedrock routes a model across regions. That is the entire code change if the tools stay.

**Bedrock Agents** are a managed agent you configure with action groups and knowledge bases. Fast to start, less of your own loop. The [Agents user guide](https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html) is the overview.

**AgentCore** is the newer runtime for agents you build in your own framework, including LangGraph. The overview is [What is Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html). Bringing your own framework is documented in [Use any agent framework](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/using-any-agent-framework.html). Samples moved to [awslabs/agentcore-samples](https://github.com/awslabs/agentcore-samples). The older `amazon-bedrock-agentcore-samples` URL redirects there.

Gateway, identity, memory, and observability are separate AgentCore capabilities. [Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html) and [Observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability.html) are the two that match MCP and Phoenix most directly.

The Terraform AWS provider has `aws_bedrockagentcore_agent_runtime`. The registry page is [aws_bedrockagentcore_agent_runtime](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_agent_runtime). When this moves to a work account, that is the resource you review the way you review any other runtime. You do not apply it from this lab.

### Knowledge bases and guardrails

[Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html) are the managed index. Your chunking and your citation habit transfer. The ingest pipeline does not: S3 and a data source replace `ingest.py`.

[Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html) filter content and PII at the platform. They do not replace the kubectl allowlist. A filter that blocks a sentence is not authorization. Keep both, the way you keep a WAF and an IAM policy.

### SageMaker and MLflow

[SageMaker MLOps](https://docs.aws.amazon.com/sagemaker/latest/dg/mlops.html) is the training world: experiments, a registry, endpoints for models you trained. This agent calls a model someone else trained. SageMaker becomes relevant if you fine-tune or if you host a custom model. [MLflow](https://mlflow.org/docs/latest/) is the open-source version of the experiment log and the registry, and it runs locally if you want to see the UI. It is not on the critical path of `ops-agent`.

The [Amazon Bedrock workshop](https://github.com/aws-samples/amazon-bedrock-workshop) is a notebook tour of the service. Read it when you have an account. Do not run it as part of this course.

## Hands-on

Read `ops-agent/src/ops_agent/models.py`. `build_chat_model` accepts `ollama` and `scripted`. `bedrock` raises before any client is constructed.

```bash
cd ~/agent-lab/ops-agent
uv run python ../course/09-aws-mapping/lab/show_swap.py
```

The swap, for a future work account, is this and nothing else in the agent loop:

```python
# pip install langchain-aws
# from langchain_aws import ChatBedrockConverse
# model = ChatBedrockConverse(model_id="<inference-profile-id>", region_name="us-east-1")
```

`init_chat_model` is the provider-string form LangChain documents, for example `init_chat_model("ollama:qwen3:8b")`. The Bedrock string is a different provider id and it needs credentials. This lab does not call it. `show_swap.py` prints the Ollama string and the Bedrock line as text.

Write the mapping table in your own words, on paper or in a scratch file you do not commit if it includes account names. If you can do it without looking, stop. You are done with the module.

## Verify it works

`show_swap.py` prints:

```text
lab provider: ollama
example: init_chat_model("ollama:qwen3:8b")
bedrock: refused in this lab
```

```bash
OPS_AGENT_PROVIDER=bedrock uv run python -c "from ops_agent.models import build_chat_model; build_chat_model()"
```

That process exits with an error whose message says Bedrock is not enabled and points at this module. No AWS call is made. `AWS_CONFIG_FILE` should still be `/dev/null` if you sourced `lab.env`.

## Pitfalls

- "Just to see" with a work profile. The error is the feature.
- Assuming Guardrails replace IAM. They do not.
- Assuming AgentCore means you must throw away LangGraph. The service is how AWS runs a framework you already use.
- Copying a notebook from the workshop into this repo. Those notebooks are written for an account.
- Treating SageMaker as mandatory because the word MLOps appeared in a diagram. This agent does not train.

## Check yourself

1. What is the code change from Ollama to Bedrock if the tools stay?
2. What is the difference between Bedrock Agents and AgentCore?
3. Which local file is the stand-in for Knowledge Bases?
4. Why can Guardrails not replace `kubectl_readonly`'s allowlist?

<details>
<summary>Answers</summary>

1. Construct `ChatBedrockConverse` (or `init_chat_model` with the Bedrock provider) instead of `ChatOllama`. Add IAM and an inference profile. The tools and the graph stay.
2. Bedrock Agents are a managed agent you configure. AgentCore runs agent code you wrote, in a framework you chose, and adds runtime, memory, gateway, identity, and observability.
3. The Chroma index built by `ops_agent/rag/ingest.py` from `runbooks/`.
4. Guardrails filter content. The allowlist decides which process is allowed to start. A sentence filter cannot prevent `kubectl delete` if your code is willing to run it.

</details>

## Further reading

- [What is Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [Use any agent framework](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/using-any-agent-framework.html)
- [AgentCore samples](https://github.com/awslabs/agentcore-samples)
- [AgentCore Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html)
- [AgentCore Observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability.html)
- [Converse API](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html)
- [Bedrock Agents](https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html)
- [Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)
- [Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)
- [Terraform aws_bedrockagentcore_agent_runtime](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_agent_runtime)
- [SageMaker MLOps](https://docs.aws.amazon.com/sagemaker/latest/dg/mlops.html)
- [MLflow](https://mlflow.org/docs/latest/)
- [Amazon Bedrock workshop](https://github.com/aws-samples/amazon-bedrock-workshop)

## What comes next

[Module 10](../10-capstone/README.md) walks the seven milestones in order and tells you what "done" looks like on the laptop. It is a checklist, not a new framework. [Module 11](../11-deploy-to-aws/README.md) is the same map with Terraform resource names. It is read-only. Do not apply it from this repo.
