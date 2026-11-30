output "agent_id" {
  value = aws_bedrockagent_agent.ops.agent_id
}

output "agent_alias_id" {
  value = aws_bedrockagent_agent_alias.live.agent_alias_id
}

output "knowledge_base_id" {
  value = aws_bedrockagent_knowledge_base.runbooks.id
}

output "guardrail_id" {
  value = aws_bedrock_guardrail.ops.guardrail_id
}

output "runbooks_bucket" {
  value = aws_s3_bucket.runbooks.bucket
}
