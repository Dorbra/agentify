data "aws_caller_identity" "current" {}

data "aws_partition" "current" {}

data "aws_region" "current" {}

resource "aws_ecr_repository" "ops_agent" {
  name                 = replace(var.name_prefix, "_", "-")
  image_tag_mutability = "MUTABLE"
}

# Trust principal from the aws_bedrockagentcore_agent_runtime registry example.
data "aws_iam_policy_document" "runtime_trust" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["bedrock-agentcore.amazonaws.com"]
    }
  }
}

# ECR actions from that same registry example. Model invoke is separate and
# is not in that example. Add bedrock:InvokeModel for the model you actually
# call, scoped to its ARN, before any real apply. This example only includes
# the documented ECR statements plus logs so a container can write CloudWatch.
data "aws_iam_policy_document" "runtime_permissions" {
  statement {
    actions   = ["ecr:GetAuthorizationToken"]
    effect    = "Allow"
    resources = ["*"]
  }

  statement {
    actions = [
      "ecr:BatchGetImage",
      "ecr:GetDownloadUrlForLayer",
    ]
    effect    = "Allow"
    resources = [aws_ecr_repository.ops_agent.arn]
  }

  # CloudWatch log group names for AgentCore are not hardcoded here.
  # The observability guide describes delivery to CloudWatch. Add the
  # logs actions for the log group you actually use, after you read that page.
  # https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability.html

  statement {
    sid     = "InvokeModel"
    actions = ["bedrock:InvokeModel"]
    resources = [
      "arn:${data.aws_partition.current.partition}:bedrock:${data.aws_region.current.region}::foundation-model/${var.foundation_model_id}",
    ]
  }
}

resource "aws_iam_role" "runtime" {
  name               = replace("${var.name_prefix}-runtime", "_", "-")
  assume_role_policy = data.aws_iam_policy_document.runtime_trust.json
}

resource "aws_iam_role_policy" "runtime" {
  name   = "runtime"
  role   = aws_iam_role.runtime.id
  policy = data.aws_iam_policy_document.runtime_permissions.json
}

resource "aws_bedrockagentcore_agent_runtime" "ops" {
  agent_runtime_name = var.name_prefix
  description        = "Example runtime for the ops-agent container. Do not apply from this course."
  role_arn           = aws_iam_role.runtime.arn

  agent_runtime_artifact {
    container_configuration {
      container_uri = "${aws_ecr_repository.ops_agent.repository_url}:${var.image_tag}"
    }
  }

  # Both fields are set. Leaving idle_runtime_session_timeout unset has
  # produced an inconsistent-plan error because AWS fills the default.
  # https://github.com/hashicorp/terraform-provider-aws/issues/45290
  # Values are the AWS defaults from the lifecycle settings page: 900 and 28800.
  lifecycle_configuration {
    idle_runtime_session_timeout = 900
    max_lifetime                 = 28800
  }

  environment_variables = {
    OPS_AGENT_MODEL_ID = var.foundation_model_id
    AWS_REGION         = data.aws_region.current.region
    MEMORY_NAME        = aws_bedrockagentcore_memory.ops.name
  }

  # Inbound JWT. discovery_url must end with .well-known/openid-configuration.
  authorizer_configuration {
    custom_jwt_authorizer {
      discovery_url    = var.jwt_discovery_url
      allowed_audience = var.jwt_audience
    }
  }

  network_configuration {
    network_mode = "PUBLIC"
  }
}
