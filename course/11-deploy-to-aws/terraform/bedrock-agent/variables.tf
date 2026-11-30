variable "aws_region" {
  description = "Region for this example. Nothing is applied by CI."
  type        = string
  default     = "us-east-1"
}

variable "name_prefix" {
  description = "Prefix for example resource names. S3 bucket names are global, so change this before any real apply."
  type        = string
  default     = "agentify-example"
}

variable "foundation_model_id" {
  description = "Value for aws_bedrockagent_agent.foundation_model. The provider docs example (published with 6.74.0) still shows anthropic.claude-v2. Replace it with a model or inference profile your account can invoke. This default is that documented example string, not a recommendation."
  type        = string
  default     = "anthropic.claude-v2"
}

variable "embedding_model_id" {
  description = "Embedding model id used by the Knowledge Base example. amazon.titan-embed-text-v2:0 is the id in the provider's S3 Vectors example."
  type        = string
  default     = "amazon.titan-embed-text-v2:0"
}

variable "embedding_dimensions" {
  description = "Must match the embedding model and the S3 Vectors index. The provider's S3 Vectors example uses 256."
  type        = number
  default     = 256
}
