resource "aws_s3_bucket" "runbooks" {
  bucket = "${var.name_prefix}-runbooks-${data.aws_caller_identity.current.account_id}"
}

# S3 Vectors resources as used by the provider's Knowledge Base example.
# https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/bedrockagent_knowledge_base
resource "aws_s3vectors_vector_bucket" "runbooks" {
  vector_bucket_name = "${var.name_prefix}-vectors-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3vectors_index" "runbooks" {
  index_name         = "${var.name_prefix}-runbooks"
  vector_bucket_name = aws_s3vectors_vector_bucket.runbooks.vector_bucket_name
  data_type          = "float32"
  dimension          = var.embedding_dimensions
  distance_metric    = "euclidean"
}

resource "aws_bedrockagent_knowledge_base" "runbooks" {
  name     = "${var.name_prefix}-runbooks"
  role_arn = aws_iam_role.knowledge_base.arn

  knowledge_base_configuration {
    type = "VECTOR"
    vector_knowledge_base_configuration {
      embedding_model_arn = "arn:${data.aws_partition.current.partition}:bedrock:${data.aws_region.current.region}::foundation-model/${var.embedding_model_id}"
      embedding_model_configuration {
        bedrock_embedding_model_configuration {
          dimensions          = var.embedding_dimensions
          embedding_data_type = "FLOAT32"
        }
      }
    }
  }

  storage_configuration {
    type = "S3_VECTORS"
    s3_vectors_configuration {
      index_arn = aws_s3vectors_index.runbooks.index_arn
    }
  }

  depends_on = [aws_iam_role_policy.knowledge_base]
}

# Basic S3 data source from the aws_bedrockagent_data_source example.
resource "aws_bedrockagent_data_source" "runbooks" {
  knowledge_base_id = aws_bedrockagent_knowledge_base.runbooks.id
  name              = "runbooks"
  data_source_configuration {
    type = "S3"
    s3_configuration {
      bucket_arn = aws_s3_bucket.runbooks.arn
    }
  }
}
