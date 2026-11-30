# 11 — Deploy to AWS, read only

**Time:** 3 to 4 hours of reading. Nothing is applied.
**You finish with:** a concrete picture of a classic Bedrock Agent and of the same ops assistant on AgentCore, including the Terraform resource names you would review in a work account.

> **Do not apply this module.** There is no AWS account in the lab, and this course does not create one. The Terraform and YAML files are examples. `terraform validate` checks that they parse against provider 6.74.0. It does not call AWS. The GitHub Actions file in `examples/` is not registered under `.github/workflows`. CI on this repo runs pytest only. It does not run `terraform apply` or `terraform destroy`.

## Why this matters

Module 09 named the boxes. This module is the change request you would hand a platform team: the role, the resource, the argument, and the thing that bills you if someone applies it. You already review Terraform for ECS services and IAM. An agent stack is the same review with a new service prefix.

Two products get mixed up in conversation. Bedrock Agents is a managed agent you configure, closer to Elastic Beanstalk: AWS owns the loop, you supply a model, a role, and hooks (a Lambda, a knowledge base, a guardrail). AgentCore is a runtime for code you wrote, closer to ECS or EKS: you bring the container and the framework, and AWS runs it, isolates sessions, and offers memory, a gateway, identity, and traces. You can use Bedrock models, Knowledge Bases, and Guardrails from either place. AgentCore does not replace those. It is where your LangGraph process would live.

## What you'll learn

- When a Bedrock Agent is enough, and when you want AgentCore.
- Every resource in a classic agent: IAM, Lambda, OpenAPI, the agent, the action group, a Knowledge Base on S3 Vectors, a guardrail, an alias, and invoke.
- The code and Terraform for putting `ops-agent` on AgentCore Runtime, plus Memory, Gateway, and inbound JWT.
- Which names exist in AWS provider 6.74.0, and which details this repo did not verify.
- What it costs to leave running, and how you would tear it down.

## Prerequisites

- [Module 09](../09-aws-mapping/README.md) and [module 10](../10-capstone/README.md).
- You can read Terraform. You do not need credentials.
- Optional, on your machine: Terraform 1.5 or newer, to repeat `terraform validate`. This repo's check used Terraform 1.14.3. Current Terraform may be newer. The provider pin is what matters.

## The idea

```mermaid
flowchart TB
  subgraph bedrock [Bedrock, shared]
    models[Models and Converse]
    kb[Knowledge Bases]
    rails[Guardrails]
  end
  subgraph agents [Bedrock Agents, managed loop]
    agent[Agent plus alias]
    action[Action group Lambda]
  end
  subgraph core [AgentCore, your code]
    runtime[Runtime]
    memory[Memory]
    gateway[Gateway, MCP]
    identity[Inbound JWT and workload identity]
  end
  agent --> models
  agent --> kb
  agent --> rails
  action --> agent
  runtime --> models
  runtime --> rails
  gateway --> runtime
  identity --> runtime
  identity --> gateway
```

Beanstalk versus ECS is the useful analogy. Beanstalk (Bedrock Agents) is the right first deploy when the tool is one Lambda and the corpus is a knowledge base. ECS (AgentCore) is the right deploy when the loop, the allowlist, and the evals are already code you want to keep, which is this repo.

```mermaid
flowchart LR
  user[Caller] --> alias[Agent alias]
  alias --> agent[Bedrock Agent]
  agent --> model[Foundation model]
  agent --> kb[Knowledge Base]
  agent --> lambda[Action group Lambda]
  agent --> rail[Guardrail]
```

## Path A — a classic Bedrock Agent

Files: `terraform/bedrock-agent/`. Provider `hashicorp/aws` **6.74.0**, checked on the registry on 30 November 2026. Docs pages cited below were the `latest` pages for that version, published 23 November 2026.

### 1. The agent role

The trust policy is the one in the [`aws_bedrockagent_agent` example](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent): principal `bedrock.amazonaws.com`, `aws:SourceAccount`, and `AWS:SourceArn` like `arn:partition:bedrock:region:account:agent/*`. The same shape is in the [agent service role guide](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-permissions.html).

```hcl
principals {
  type        = "Service"
  identifiers = ["bedrock.amazonaws.com"]
}
```

The permissions in `iam.tf` allow `bedrock:InvokeModel` on the foundation-model ARN and `lambda:InvokeFunction` on the action-group function. `InvokeModel` is the registry example. The Lambda permission on the role is what the agent needs in addition to the resource policy on the function. If you switch `foundation_model` to an inference profile, the IAM resource ARN changes. The variable comment says so. This file does not guess that ARN.

### 2. The action group Lambda

`lambda/handler.py` returns `messageVersion` `1.0` and a `response` object. That shape is the one on [Configure Lambda functions for action groups](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-lambda.html). The handler does not call GitHub. It exists so the contract is visible.

The resource policy is `aws_lambda_permission` with principal `bedrock.amazonaws.com` and `source_arn` set to the agent ARN. That matches the resource-based policy in the [agent permissions guide](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-permissions.html).

### 3. The OpenAPI schema

`openapi.yaml` is one GET, `operationId: getCiStatus`, parameter `repo`. The action group loads it with `api_schema.payload`, which the [action group resource](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent_action_group) documents as a JSON or YAML payload. `agent_version` must be `DRAFT`.

```hcl
action_group_executor {
  lambda = aws_lambda_function.action_group.arn
}
api_schema {
  payload = file("${path.module}/openapi.yaml")
}
```

### 4. The agent

`aws_bedrockagent_agent` requires `agent_name`, `agent_resource_role_arn`, and `foundation_model`. `instruction` is required when `prepare_agent` is true, which is the default, and it must be 40 to 20000 characters. The instruction in `agent.tf` is inside that range. `prepare_agent = true` asks the provider to prepare the draft after create or update.

`foundation_model` defaults to `anthropic.claude-v2` because that is the string in the provider example. It is not a recommendation. List models in the account you eventually use, and replace the variable. Many accounts must pass an inference profile id instead. This module was not applied, so that default was never sent to AWS.

### 5. The Knowledge Base

The vector store in the Terraform is **S3 Vectors**, because the provider documents it as `storage_configuration.type = "S3_VECTORS"` with `s3_vectors_configuration.index_arn`, plus `aws_s3vectors_vector_bucket` and `aws_s3vectors_index`. The embedding id in that example is `amazon.titan-embed-text-v2:0`, dimensions `256`, data type `FLOAT32`. The index uses `data_type = "float32"` and `distance_metric = "euclidean"`, which are the values the index resource allows. Dimension 256 matches the embedding configuration in the same example.

OpenSearch Serverless is the other option in the same doc, `type = "OPENSEARCH_SERVERLESS"`, with `collection_arn`, `vector_index_name`, and a `field_mapping`. A real collection also needs encryption, network, and data access policies. Those resources are not in this stack. Copying only the storage block would not be a working collection. Use the provider example if you choose that store, and read the collection docs before you add it.

The Knowledge Base role can be assumed by `bedrock.amazonaws.com` for `knowledge-base/*`, which is the trust on the [service role page](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-permissions.html). The S3 Vectors actions in `iam.tf` are the five actions that page lists for the index: `PutVectors`, `GetVectors`, `DeleteVectors`, `QueryVectors`, `GetIndex`. Source documents use `s3:ListBucket` and `s3:GetObject` on the runbooks bucket.

The data source is the basic S3 example from [`aws_bedrockagent_data_source`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_data_source): `type = "S3"` and `bucket_arn`. Chunking and parsing settings exist on that resource. They are not set here, so you are not looking at an invented chunk size.

There is no resource named `aws_bedrockagent_agent_knowledge_base` in provider 6.74.0. The association resource is [`aws_bedrockagent_agent_knowledge_base_association`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent_knowledge_base_association). Required arguments: `agent_id`, `description`, `knowledge_base_id`, `knowledge_base_state` (`ENABLED` or `DISABLED`). `agent_version` defaults to `DRAFT`.

### 6. The guardrail

`aws_bedrock_guardrail` requires `name`, `blocked_input_messaging`, and `blocked_outputs_messaging`. The example adds one content filter, type `PROMPT_ATTACK`, which is one of the documented filter types. Strengths are `NONE`, `LOW`, `MEDIUM`, or `HIGH`.

It is attached on the agent:

```hcl
guardrail_configuration {
  guardrail_identifier = aws_bedrock_guardrail.ops.guardrail_id
  guardrail_version    = aws_bedrock_guardrail.ops.version
}
```

Those two arguments are the `guardrail_configuration` block on `aws_bedrockagent_agent`. The guardrail resource exports `guardrail_id` and `version`.

### 7. Prepare and the alias

Preparing is `prepare_agent` on the agent and on the action group (the action group defaults it to true). The alias is [`aws_bedrockagent_agent_alias`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent_alias): required `agent_alias_name` and `agent_id`. The example depends on the action group and the knowledge base association so the draft exists before the alias. The provider example does not show that `depends_on`. It is ordering, not a new argument.

`template.yaml` is a short CloudFormation sketch of the agent, the alias, and the Lambda permission. It was not submitted to CloudFormation and was not linted. Treat the Terraform, which `validate` accepted, as the source of truth.

### 8. Invoke

The data plane client is `bedrock-agent-runtime`. The API call in the [getting started sample](https://docs.aws.amazon.com/bedrock/latest/userguide/bedrock-agent_example_bedrock-agent_GettingStartedWithBedrockAgents_section.html) is `invoke_agent` with `agentId`, `agentAliasId`, `sessionId`, and `inputText`. The test alias id people use before a real alias exists is `TSTALIASID` in that sample's surrounding code. This stack's alias is named `live`. You would pass its id.

```bash
aws bedrock-agent-runtime invoke-agent \
  --agent-id "$AGENT_ID" \
  --agent-alias-id "$ALIAS_ID" \
  --session-id "$SESSION_ID" \
  --input-text "What is the CI status of example/repo?" \
  --region us-east-1 \
  outfile.json
```

```python
import boto3

client = boto3.client("bedrock-agent-runtime", region_name="us-east-1")
response = client.invoke_agent(
    agentId="AGENT_ID",
    agentAliasId="ALIAS_ID",
    sessionId="session-1",
    inputText="What is the CI status of example/repo?",
)
```

Do not run either one from the lab shell. `lab.env` points AWS config at `/dev/null` on purpose.

## Path B — the ops agent on AgentCore

Files: `terraform/agentcore/`. Same provider pin.

```mermaid
flowchart LR
  caller[Caller with JWT or IAM] --> runtime[AgentCore Runtime]
  runtime --> image[ECR image, ARM64]
  image --> model[ChatBedrockConverse]
  caller --> gateway[Gateway, protocol MCP]
  gateway --> tool[Lambda tool]
  runtime --> memory[Memory]
  runtime -. spans .-> cw[CloudWatch]
```

### 1. The model line

`entrypoint.py` is the swap from `ChatOllama` to `ChatBedrockConverse`. The class is `langchain_aws.ChatBedrockConverse`. This file is not imported by pytest. The import of `bedrock_agentcore` was not executed in this environment.

Two docs import that app class differently. The [starter toolkit quickstart](https://github.com/aws/bedrock-agentcore-starter-toolkit/blob/main/documentation/docs/user-guide/runtime/quickstart.md) uses `from bedrock_agentcore import BedrockAgentCoreApp`. The [Strands deploy guide](https://strandsagents.com/docs/user-guide/sdk/deploy/deploy_to_bedrock_agentcore/python/) uses `from bedrock_agentcore.runtime import BedrockAgentCoreApp`. The file uses the first and says so. Check the package you install.

The entrypoint reads `prompt`, or `input.prompt`. The [InvokeAgentRuntime example](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-invoke-agent.html) sends `{"prompt": prompt}`.

### 2. The image

`Dockerfile` is `linux/arm64`, which the Strands guide requires for the container path. It exposes 8080, the port in that guide's container example. The starter-toolkit Dockerfile template also exposes 8000 and 9000 and runs `python -m <module>`. This file runs `python entrypoint.py` as a non-root user. It is not built here. `requirements.txt` lists `bedrock-agentcore` and `langchain-aws` for that image only.

### 3. ECR, the execution role, the runtime

`aws_ecr_repository` holds the image. The runtime role trusts `bedrock-agentcore.amazonaws.com`, which is the principal in the [`aws_bedrockagentcore_agent_runtime` example](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_agent_runtime). The ECR statements are that example: `ecr:GetAuthorizationToken` on `*`, and `ecr:BatchGetImage` plus `ecr:GetDownloadUrlForLayer` on the repository. `bedrock:InvokeModel` is added for the foundation-model ARN, same action the agent role uses. A log-group ARN is not invented here. [Observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability.html) is CloudWatch and OpenTelemetry. Add `logs:*` for the group you actually get, after you see it.

The runtime resource requires `agent_runtime_artifact`, `agent_runtime_name`, `network_configuration`, and `role_arn`. The artifact block is `container_configuration.container_uri`. `network_mode` is `PUBLIC`, the value in the example. Other modes are in the resource docs. They are not copied here.

`lifecycle_configuration` sets both `idle_runtime_session_timeout` (900) and `max_lifetime` (28800). Those numbers are the defaults on the [lifecycle settings page](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-lifecycle-settings.html). Setting only one of them has produced an inconsistent plan ([provider issue 45290](https://github.com/hashicorp/terraform-provider-aws/issues/45290)). The resource does not export `id`. The attributes validate accepted are `agent_runtime_id` and `agent_runtime_arn`.

Inbound auth is `authorizer_configuration.custom_jwt_authorizer`. `discovery_url` is required and must end in `.well-known/openid-configuration`. A Cognito user pool's discovery URL has the form `https://cognito-idp.REGION.amazonaws.com/POOL_ID/.well-known/openid-configuration`. The variable default is a placeholder pool id. `allowed_audience` is optional on that block.

### 4. Memory

[`aws_bedrockagentcore_memory`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_memory) requires `name` and `event_expiry_duration` in days, from 7 to 365. The registry example uses 30. The runtime does not take a memory id argument in the schema this validate used, so the memory name is passed as an environment variable. Wiring it inside the process is application code. The deprecated CLI also documents `BEDROCK_AGENTCORE_MEMORY_ID`. This stack uses `MEMORY_NAME` and does not claim the runtime reads that name by itself.

### 5. Gateway

[`aws_bedrockagentcore_gateway`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_gateway) requires `name`, `role_arn`, and `authorizer_type` (`CUSTOM_JWT`, `AWS_IAM`, `NONE`, or `AUTHENTICATE_ONLY`). `CUSTOM_JWT` requires `authorizer_configuration`. `protocol_type = "MCP"` is the documented value. Omit it only when you want the direct HTTP route the docs describe.

The target is [`aws_bedrockagentcore_gateway_target`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_gateway_target). Required: `gateway_identifier`, `name`, `target_configuration`. The Lambda tool uses `credential_provider_configuration.gateway_iam_role` and `target_configuration.mcp.lambda.tool_schema.inline_payload`, which is the shape in the provider example. The tool is named `latest_ci_runs` and takes `repo`. The Lambda does not call GitHub.

### 6. Identity

[`aws_bedrockagentcore_workload_identity`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_workload_identity) is a separate object. Required argument: `name`. It is not a Cognito user pool. Callers of the runtime and the gateway still present a JWT to `custom_jwt_authorizer`, or they use IAM when you choose `AWS_IAM` and omit the JWT block. The example creates the workload identity and does not attach it to the authorizer. The optional `allowed_workload_configuration.workload_identities` list exists on the JWT block. It is left unset so this file does not claim a wiring that was not in the basic example.

### 7. Observability

There is no observability argument on `aws_bedrockagentcore_agent_runtime` in the schema validated here. Traces and logs are the [observability guide](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability.html): CloudWatch, and OpenTelemetry as the span format. The deprecated toolkit's Dockerfile template runs `opentelemetry-instrument` when observability is enabled. This image does not, because the exact distro version and environment variables were not re-checked against a running runtime. Add them from that guide when you build for real.

Invoke the runtime with `bedrock-agentcore` `invoke_agent_runtime`, not `invoke_agent`. The [invoke page](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-invoke-agent.html) shows `agentRuntimeArn`, `runtimeSessionId`, and `payload`. Session ids are how you keep a conversation. IAM callers need `bedrock-agentcore:InvokeAgentRuntime`.

### 8. The CLI, instead of Terraform

The repository [aws/bedrock-agentcore-starter-toolkit](https://github.com/aws/bedrock-agentcore-starter-toolkit/) says the starter toolkit CLI is no longer the supported path and points at the AgentCore CLI, `@aws/agentcore`. If you still read the old quickstart, `agentcore configure -e my_agent.py` writes `.bedrock_agentcore.yaml`, and the agent ARN is under the `bedrock_agentcore:` section. A bug report on that repo shows a fragment with `name`, `entrypoint`, `deployment_type`, and `runtime_type`. That is a user's file, not a schema this course generated, so it is not copied in as a complete config. Memory flags the old CLI documents include `--disable-memory` and `--event-expiry-days` (their help text says the default is 90, which is inside the 7 to 365 range the Terraform resource enforces).

The current CLI's breaking-changes page says project files live in `agentcore/agentcore.json`, with a `version` field, and that `agentcore add runtime` plus a `Dockerfile` in the runtime directory selects a container build. Read [the migration page](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-cli-migration-breaking-changes.html) rather than a reconstructed JSON file. This course does not include a full `agentcore.json` because one was not generated here.

### 9. A pipeline, as an example only

`examples/deploy.yml` is a workflow_dispatch pipeline: OIDC via `aws-actions/configure-aws-credentials`, an ARM64 build that does not push, then `terraform apply` only in a second job whose `environment` is `production-approval`. GitHub environment reviewers are the approval gate. `-auto-approve` only skips Terraform's own prompt after that gate. The role ARN is `123456789012`, obviously fake.

Action tags in that file were the latest GitHub releases on 30 November 2026: `configure-aws-credentials` v6.3.1, `setup-terraform` v4.0.1, `setup-buildx-action` v4.4.1, `build-push-action` v7.4.0, `checkout` v7.0.1. Re-pin them if you ever copy the file. Do not move it to `.github/workflows`.

## Side-by-side

| Local piece | AWS service | Terraform resource in this module |
| --- | --- | --- |
| `ChatOllama` | Bedrock Converse | Not a Terraform resource. `ChatBedrockConverse` in `entrypoint.py`. The classic agent sets `foundation_model` on `aws_bedrockagent_agent`. |
| `langgraph dev` / the lab process | AgentCore Runtime | `aws_bedrockagentcore_agent_runtime` |
| Container image | ECR | `aws_ecr_repository` |
| SQLite checkpointer | AgentCore Memory | `aws_bedrockagentcore_memory` |
| `mcp_server.py` | AgentCore Gateway | `aws_bedrockagentcore_gateway` and `aws_bedrockagentcore_gateway_target` |
| Python tool function | Lambda | `aws_lambda_function` |
| Tool schema | OpenAPI, or a Gateway tool schema | `openapi.yaml`, or `tool_schema.inline_payload` |
| Chroma index | Knowledge Base on S3 Vectors | `aws_bedrockagent_knowledge_base`, `aws_s3vectors_vector_bucket`, `aws_s3vectors_index`, `aws_bedrockagent_data_source` |
| Runbook files | S3 bucket | `aws_s3_bucket` |
| Linking retrieval to the managed agent | Association API | `aws_bedrockagent_agent_knowledge_base_association` |
| `guardrails.py` | Bedrock Guardrail | `aws_bedrock_guardrail`, attached with `guardrail_configuration` |
| Human approval in the graph | Not the same as a guardrail | Still your code. A guardrail filters text. It does not replace the kubectl allowlist. |
| Personal token in `.env` | Inbound JWT, workload identity | `authorizer_configuration.custom_jwt_authorizer`, `aws_bedrockagentcore_workload_identity` |
| Phoenix | AgentCore Observability, CloudWatch | No resource argument on the runtime in the schema validated here. |
| `pytest` | Still pytest, plus anything you add | Not created by these stacks. |
| One conversation | Agent alias, or a runtime session id | `aws_bedrockagent_agent_alias`. Runtime sessions are `runtimeSessionId` on invoke, not a Terraform resource. |

OpenSearch Serverless would be `storage_configuration.type = "OPENSEARCH_SERVERLESS"` on the same knowledge base resource. It is not a resource in these files.

## Cost and safety

These stacks were not applied, so they cost nothing in this repo. If someone applies them later, the bill is model tokens, Knowledge Base ingestion and storage, S3 and S3 Vectors, Lambda, ECR storage, and AgentCore runtime time while sessions exist. OpenSearch Serverless, if you add it, bills while the collection exists. This page does not quote prices. Read [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) and the S3 Vectors and OpenSearch pages in the account's region before you create anything.

Put a budget alarm on the account first. The console path is [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-create.html). A budget is not a hard stop unless you also attach an action. Treat it as a page, not a lock.

Least privilege in these files means: the agent role invokes one model ARN and one function, the knowledge base role reads one bucket and one vector index, the gateway role invokes one function, and the Lambda resource policy names the agent ARN. Widen that only when a real call fails, and then widen one action.

Cleanup, if you ever apply a copy of this in a sandbox account:

```bash
terraform destroy
```

Destroy the alias and the runtime before you delete roles they still use. Empty the S3 bucket or Terraform cannot delete it. Delete ECR images or the repository delete fails. Revoke any JWT client you created for the placeholder audience. None of that is wired to this repo's CI.

## Verify it works

From each stack directory, with no AWS credentials:

```bash
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
```

Both stacks in this repo returned `Success! The configuration is valid.` against provider 6.74.0. `fmt -check` is clean after the files were formatted.

Confirm CI did not grow a Terraform job:

```bash
uv run pytest tests/test_no_terraform_apply_in_ci.py -q
```

from `ops-agent/`. That test fails if a file under `.github/workflows` contains `terraform apply` or `terraform destroy`.

## Pitfalls

- Applying this module because validate succeeded. Validate does not mean the account, the model id, or the IAM ARN shapes are right.
- Leaving `anthropic.claude-v2` in place. It is the provider doc's sample string.
- Looking for `aws_bedrockagent_agent_knowledge_base`. The resource name has `_association` on the end.
- Reading `aws_bedrockagentcore_agent_runtime.id`. The schema has `agent_runtime_id` and `agent_runtime_arn`.
- Setting only `max_lifetime` on the runtime. Set the idle timeout as well.
- Treating a guardrail as the kubectl allowlist. It is a text filter.
- Putting `examples/deploy.yml` into `.github/workflows` without a reviewer environment and a real role.
- Using the starter toolkit as if it were current. Its own README says to use the AgentCore CLI.

## Check yourself

1. Which product owns the agent loop, Bedrock Agents or AgentCore?
2. What is the Terraform resource that attaches a Knowledge Base to an agent?
3. Why is the runtime image ARM64?
4. What does `terraform validate` not prove?

<details>
<summary>Answers</summary>

1. Bedrock Agents owns the loop. AgentCore runs a container you built. The loop inside that container is still your LangGraph code.
2. `aws_bedrockagent_agent_knowledge_base_association`.
3. Because the container contract in the AgentCore deploy guides this module used is `linux/arm64`.
4. It proves the configuration type-checks against provider 6.74.0. It does not call AWS, create resources, or prove a model id exists.

</details>

## Further reading

Checked as live documentation pages unless noted as a registry or GitHub page:

- [`aws_bedrockagent_agent`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent)
- [`aws_bedrockagent_agent_action_group`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent_action_group)
- [`aws_bedrockagent_agent_alias`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent_alias)
- [`aws_bedrockagent_agent_knowledge_base_association`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent_knowledge_base_association)
- [`aws_bedrockagent_knowledge_base`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_knowledge_base)
- [`aws_bedrockagent_data_source`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_data_source)
- [`aws_bedrock_guardrail`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrock_guardrail)
- [`aws_s3vectors_index`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/s3vectors_index)
- [`aws_bedrockagentcore_agent_runtime`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_agent_runtime)
- [`aws_bedrockagentcore_memory`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_memory)
- [`aws_bedrockagentcore_gateway`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_gateway)
- [`aws_bedrockagentcore_gateway_target`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_gateway_target)
- [`aws_bedrockagentcore_workload_identity`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagentcore_workload_identity)
- [Agent service role](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-permissions.html)
- [Knowledge Base service role](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-permissions.html)
- [Action group Lambda](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-lambda.html)
- [What is AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [Invoke an AgentCore runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-invoke-agent.html)
- [Runtime lifecycle settings](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-lifecycle-settings.html)
- [AgentCore observability](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability.html)
- [AgentCore CLI migration](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/agentcore-cli-migration-breaking-changes.html)
- [Starter toolkit, deprecated](https://github.com/aws/bedrock-agentcore-starter-toolkit/)
- [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-create.html)
- [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)

## What comes next

You are done with the course. The next step is a design review in a sandbox account that is not this laptop, with a budget alarm already in place, and with the model id replaced. The lab on the Mac stays the place you change the agent. AWS is where that container would run after the review.
