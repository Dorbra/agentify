data "aws_iam_policy_document" "gateway_trust" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["bedrock-agentcore.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "gateway_permissions" {
  statement {
    actions   = ["lambda:InvokeFunction"]
    resources = [aws_lambda_function.ci_tool.arn]
  }
}

resource "aws_iam_role" "gateway" {
  name               = replace("${var.name_prefix}-gateway", "_", "-")
  assume_role_policy = data.aws_iam_policy_document.gateway_trust.json
}

resource "aws_iam_role_policy" "gateway" {
  name   = "gateway"
  role   = aws_iam_role.gateway.id
  policy = data.aws_iam_policy_document.gateway_permissions.json
}

data "aws_iam_policy_document" "tool_lambda_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "ci_tool" {
  name               = replace("${var.name_prefix}-ci-tool", "_", "-")
  assume_role_policy = data.aws_iam_policy_document.tool_lambda_trust.json
}

resource "aws_iam_role_policy_attachment" "ci_tool_logs" {
  role       = aws_iam_role.ci_tool.name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

data "archive_file" "ci_tool" {
  type        = "zip"
  source_file = "${path.module}/lambda/ci_tool.py"
  output_path = "${path.module}/build/ci_tool.zip"
}

resource "aws_lambda_function" "ci_tool" {
  function_name    = replace("${var.name_prefix}-ci-tool", "_", "-")
  role             = aws_iam_role.ci_tool.arn
  runtime          = "python3.12"
  handler          = "ci_tool.handler"
  filename         = data.archive_file.ci_tool.output_path
  source_code_hash = data.archive_file.ci_tool.output_base64sha256
  timeout          = 15
}

# Gateway with MCP and a JWT authorizer. The block shape is the registry example.
resource "aws_bedrockagentcore_gateway" "ops" {
  name            = replace(var.name_prefix, "_", "-")
  description     = "Example MCP gateway in front of one Lambda. Do not apply from this course."
  role_arn        = aws_iam_role.gateway.arn
  authorizer_type = "CUSTOM_JWT"
  protocol_type   = "MCP"

  authorizer_configuration {
    custom_jwt_authorizer {
      discovery_url    = var.jwt_discovery_url
      allowed_audience = var.jwt_audience
    }
  }
}

# Lambda target. credential_provider_configuration.gateway_iam_role and the
# inline tool schema are copied from the provider example.
resource "aws_bedrockagentcore_gateway_target" "ci" {
  name               = "ci-status"
  gateway_identifier = aws_bedrockagentcore_gateway.ops.gateway_id
  description        = "Read-only CI status tool."

  credential_provider_configuration {
    gateway_iam_role {}
  }

  target_configuration {
    mcp {
      lambda {
        lambda_arn = aws_lambda_function.ci_tool.arn
        tool_schema {
          inline_payload {
            name        = "latest_ci_runs"
            description = "Latest GitHub Actions runs for a public owner/name repository. Read-only."
            input_schema {
              type        = "object"
              description = "CI lookup"
              property {
                name        = "repo"
                type        = "string"
                description = "owner/name"
                required    = true
              }
            }
          }
        }
      }
    }
  }
}

# Workload identity exists as its own resource. It is not a Cognito user pool.
# Inbound callers still present a JWT to the gateway or runtime authorizer.
resource "aws_bedrockagentcore_workload_identity" "ops" {
  name = replace(var.name_prefix, "_", "-")
}
