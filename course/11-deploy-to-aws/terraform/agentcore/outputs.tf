output "ecr_repository_url" {
  value = aws_ecr_repository.ops_agent.repository_url
}

output "runtime_id" {
  value = aws_bedrockagentcore_agent_runtime.ops.agent_runtime_id
}

output "runtime_arn" {
  value = aws_bedrockagentcore_agent_runtime.ops.agent_runtime_arn
}

output "memory_id" {
  value = aws_bedrockagentcore_memory.ops.id
}

output "gateway_id" {
  value = aws_bedrockagentcore_gateway.ops.gateway_id
}

output "workload_identity_arn" {
  value = aws_bedrockagentcore_workload_identity.ops.workload_identity_arn
}
