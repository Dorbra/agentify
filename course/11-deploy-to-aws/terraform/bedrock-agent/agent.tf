resource "aws_bedrock_guardrail" "ops" {
  name                      = "${var.name_prefix}-guardrail"
  description               = "Example guardrail for the read-only ops agent. Not applied by this course."
  blocked_input_messaging   = "This assistant cannot help with that request."
  blocked_outputs_messaging = "The response was blocked by the guardrail."

  # Filter type and strength values are from the resource docs.
  content_policy_config {
    filters_config {
      type            = "PROMPT_ATTACK"
      input_strength  = "MEDIUM"
      output_strength = "NONE"
    }
  }
}

resource "aws_bedrockagent_agent" "ops" {
  agent_name                  = "${var.name_prefix}-agent"
  agent_resource_role_arn     = aws_iam_role.agent.arn
  foundation_model            = var.foundation_model_id
  instruction                 = "You are a read-only operations assistant. Use the CI action group for GitHub Actions status and the runbook knowledge base for procedures. Do not invent commands and do not claim you changed anything."
  idle_session_ttl_in_seconds = 600
  prepare_agent               = true

  guardrail_configuration {
    guardrail_identifier = aws_bedrock_guardrail.ops.guardrail_id
    guardrail_version    = aws_bedrock_guardrail.ops.version
  }

  depends_on = [aws_iam_role_policy.agent]
}

resource "aws_bedrockagent_agent_action_group" "ci" {
  action_group_name = "ci-status"
  description       = "Read the latest GitHub Actions conclusion for a public owner/name repository."
  agent_id          = aws_bedrockagent_agent.ops.agent_id
  agent_version     = "DRAFT"

  action_group_executor {
    lambda = aws_lambda_function.action_group.arn
  }

  api_schema {
    payload = file("${path.module}/openapi.yaml")
  }

  depends_on = [aws_lambda_permission.bedrock_agent]
}

resource "aws_bedrockagent_agent_knowledge_base_association" "runbooks" {
  agent_id             = aws_bedrockagent_agent.ops.agent_id
  agent_version        = "DRAFT"
  knowledge_base_id    = aws_bedrockagent_knowledge_base.runbooks.id
  description          = "Procedures for fictional lab incidents such as CrashLoopBackOff. Read only."
  knowledge_base_state = "ENABLED"
}

resource "aws_bedrockagent_agent_alias" "live" {
  agent_alias_name = "live"
  agent_id         = aws_bedrockagent_agent.ops.agent_id
  description      = "Example alias. Do not apply this stack from the course."

  depends_on = [
    aws_bedrockagent_agent_action_group.ci,
    aws_bedrockagent_agent_knowledge_base_association.runbooks,
  ]
}
