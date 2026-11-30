data "archive_file" "action_group" {
  type        = "zip"
  source_file = "${path.module}/lambda/handler.py"
  output_path = "${path.module}/build/handler.zip"
}

resource "aws_lambda_function" "action_group" {
  function_name    = "${var.name_prefix}-ci-status"
  role             = aws_iam_role.action_group.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.action_group.output_path
  source_code_hash = data.archive_file.action_group.output_base64sha256
  timeout          = 15

  # The function is an example. It does not receive a GitHub token.
}

# Resource policy. Principal and source ARN shape are from
# https://docs.aws.amazon.com/bedrock/latest/userguide/agents-permissions.html
resource "aws_lambda_permission" "bedrock_agent" {
  statement_id  = "AllowBedrockAgentInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.action_group.function_name
  principal     = "bedrock.amazonaws.com"
  source_arn    = aws_bedrockagent_agent.ops.agent_arn
}
