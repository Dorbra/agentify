# aws_bedrockagentcore_memory. event_expiry_duration is days, 7 to 365.
# The registry example uses 30 and no extra strategy block.
resource "aws_bedrockagentcore_memory" "ops" {
  name                  = var.name_prefix
  description           = "Example short-term memory. Do not apply from this course."
  event_expiry_duration = 30
}
