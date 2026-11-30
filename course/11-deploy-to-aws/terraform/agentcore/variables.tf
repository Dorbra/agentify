variable "aws_region" {
  type        = string
  description = "Region for this example. Nothing is applied by CI."
  default     = "us-east-1"
}

variable "name_prefix" {
  type        = string
  description = "Prefix for example names. Agent runtime names in the provider examples use underscores."
  default     = "agentify_example"
}

variable "image_tag" {
  type        = string
  description = "Tag you would push to ECR. The image is not built by terraform validate."
  default     = "local"
}

variable "foundation_model_id" {
  type        = string
  description = "Passed to the container as an environment variable. Replace with a model or inference profile your account can invoke. The default is the string in the Bedrock Agent provider example, not a recommendation."
  default     = "anthropic.claude-v2"
}

variable "jwt_discovery_url" {
  type        = string
  description = "OIDC discovery URL. Must end with .well-known/openid-configuration, which is what custom_jwt_authorizer.discovery_url requires. A Cognito user pool uses https://cognito-idp.REGION.amazonaws.com/POOL_ID/.well-known/openid-configuration. This default is a placeholder."
  default     = "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_example/.well-known/openid-configuration"
}

variable "jwt_audience" {
  type        = list(string)
  description = "allowed_audience on the runtime and gateway JWT authorizers."
  default     = ["agentify-example"]
}
