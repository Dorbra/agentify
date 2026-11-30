data "aws_caller_identity" "current" {}

data "aws_partition" "current" {}

data "aws_region" "current" {}

# Trust policy copied from the aws_bedrockagent_agent registry example:
# bedrock.amazonaws.com, restricted to this account and to agent ARNs.
# https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_agent
data "aws_iam_policy_document" "agent_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["bedrock.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
    condition {
      test     = "ArnLike"
      variable = "AWS:SourceArn"
      values   = ["arn:${data.aws_partition.current.partition}:bedrock:${data.aws_region.current.region}:${data.aws_caller_identity.current.account_id}:agent/*"]
    }
  }
}

# InvokeModel is the registry example. lambda:InvokeFunction is what the
# agent role needs so Bedrock can call the action group function. The
# Lambda resource policy (aws_lambda_permission) is still required.
# https://docs.aws.amazon.com/bedrock/latest/userguide/agents-permissions.html
data "aws_iam_policy_document" "agent_permissions" {
  statement {
    sid     = "InvokeFoundationModel"
    actions = ["bedrock:InvokeModel"]
    resources = [
      "arn:${data.aws_partition.current.partition}:bedrock:${data.aws_region.current.region}::foundation-model/${var.foundation_model_id}",
    ]
  }

  statement {
    sid       = "InvokeActionGroup"
    actions   = ["lambda:InvokeFunction"]
    resources = [aws_lambda_function.action_group.arn]
  }
}

resource "aws_iam_role" "agent" {
  name               = "${var.name_prefix}-bedrock-agent"
  assume_role_policy = data.aws_iam_policy_document.agent_trust.json
}

resource "aws_iam_role_policy" "agent" {
  name   = "${var.name_prefix}-bedrock-agent"
  role   = aws_iam_role.agent.id
  policy = data.aws_iam_policy_document.agent_permissions.json
}

# Knowledge base role. Trust conditions follow the service-role guide:
# https://docs.aws.amazon.com/bedrock/latest/userguide/kb-permissions.html
data "aws_iam_policy_document" "kb_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["bedrock.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
    condition {
      test     = "ArnLike"
      variable = "AWS:SourceArn"
      values   = ["arn:${data.aws_partition.current.partition}:bedrock:${data.aws_region.current.region}:${data.aws_caller_identity.current.account_id}:knowledge-base/*"]
    }
  }
}

data "aws_iam_policy_document" "kb_permissions" {
  statement {
    sid     = "InvokeEmbeddingModel"
    actions = ["bedrock:InvokeModel"]
    resources = [
      "arn:${data.aws_partition.current.partition}:bedrock:${data.aws_region.current.region}::foundation-model/${var.embedding_model_id}",
    ]
  }

  statement {
    sid     = "ReadSourceDocuments"
    actions = ["s3:ListBucket"]
    resources = [
      aws_s3_bucket.runbooks.arn,
    ]
  }

  statement {
    sid     = "ReadSourceObjects"
    actions = ["s3:GetObject"]
    resources = [
      "${aws_s3_bucket.runbooks.arn}/*",
    ]
  }

  # Action list from "Permissions to access your vector store in Amazon S3 Vectors"
  # on the Knowledge Bases service-role page.
  statement {
    sid = "UseS3VectorsIndex"
    actions = [
      "s3vectors:PutVectors",
      "s3vectors:GetVectors",
      "s3vectors:DeleteVectors",
      "s3vectors:QueryVectors",
      "s3vectors:GetIndex",
    ]
    resources = [aws_s3vectors_index.runbooks.index_arn]
  }
}

resource "aws_iam_role" "knowledge_base" {
  name               = "${var.name_prefix}-bedrock-kb"
  assume_role_policy = data.aws_iam_policy_document.kb_trust.json
}

resource "aws_iam_role_policy" "knowledge_base" {
  name   = "${var.name_prefix}-bedrock-kb"
  role   = aws_iam_role.knowledge_base.id
  policy = data.aws_iam_policy_document.kb_permissions.json
}

data "aws_iam_policy_document" "lambda_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "action_group" {
  name               = "${var.name_prefix}-action-group"
  assume_role_policy = data.aws_iam_policy_document.lambda_trust.json
}

resource "aws_iam_role_policy_attachment" "action_group_logs" {
  role       = aws_iam_role.action_group.name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}
