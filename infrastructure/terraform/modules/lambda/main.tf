locals {
  lambda_defaults = {
    runtime       = "python3.12"
    timeout       = 30
    memory_size   = 256
    architectures = ["arm64"]
    layers        = [var.lambda_layer_arn]
    environment_vars = {
      DOCUMENTS_TABLE      = var.documents_table
      CONNECTIONS_TABLE    = var.connections_table
      DOCUMENTS_BUCKET     = var.documents_bucket
      NOTIFICATIONS_TOPIC_ARN = var.notifications_topic_arn
      STATE_MACHINE_ARN    = var.state_machine_arn
      COGNITO_USER_POOL_ID = var.cognito_user_pool_id
      COGNITO_CLIENT_ID    = var.cognito_client_id
      WEBSOCKET_ENDPOINT   = var.websocket_endpoint
      POWERTOOLS_SERVICE_NAME = "enterprise-idp"
      LOG_LEVEL            = var.environment == "prod" ? "WARNING" : "INFO"
    }
  }
}

resource "aws_iam_role" "lambda_exec" {
  name = "${var.name_prefix}-lambda-exec"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "lambda_policy" {
  name = "${var.name_prefix}-lambda-policy"
  role = aws_iam_role.lambda_exec.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:*:*:*"
      },
      {
        Effect = "Allow"
        Action = ["xray:PutTraceSegments", "xray:PutTelemetryRecords"]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem", "dynamodb:Query", "dynamodb:Scan"]
        Resource = ["arn:aws:dynamodb:*:*:table/${var.name_prefix}-*"]
      },
      {
        Effect = "Allow"
        Action = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:HeadObject"]
        Resource = "arn:aws:s3:::${var.documents_bucket}/*"
      },
      {
        Effect = "Allow"
        Action = ["s3:GeneratePresignedUrl"]
        Resource = "arn:aws:s3:::${var.documents_bucket}/*"
      },
      {
        Effect = "Allow"
        Action = ["textract:DetectDocumentText", "textract:AnalyzeDocument", "textract:StartDocumentTextDetection", "textract:GetDocumentTextDetection"]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = ["bedrock:InvokeModel"]
        Resource = "arn:aws:bedrock:*::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0"
      },
      {
        Effect = "Allow"
        Action = ["comprehend:DetectEntities", "comprehend:DetectDominantLanguage", "comprehend:DetectSentiment", "comprehend:DetectKeyPhrases"]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = ["sns:Publish"]
        Resource = var.notifications_topic_arn
      },
      {
        Effect = "Allow"
        Action = ["states:StartExecution"]
        Resource = var.state_machine_arn
      },
      {
        Effect = "Allow"
        Action = ["execute-api:ManageConnections"]
        Resource = "arn:aws:execute-api:*:*:*/@connections/*"
      },
      {
        Effect = "Allow"
        Action = ["secretsmanager:GetSecretValue"]
        Resource = "arn:aws:secretsmanager:*:*:secret:${var.name_prefix}/*"
      }
    ]
  })
}

resource "aws_cloudwatch_log_group" "lambdas" {
  for_each          = toset(["document-upload", "document-processor", "ocr-extractor", "classifier", "ai-analyzer", "validator", "enrichment", "chat-document", "notifications", "auth-authorizer"])
  name              = "/aws/lambda/${var.name_prefix}-${each.key}"
  retention_in_days = var.environment == "prod" ? 90 : 14
}

module "fn_document_upload" {
  source        = "./function"
  function_name = "${var.name_prefix}-document-upload"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/document-upload"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 30
  memory_size   = 256
}

module "fn_document_processor" {
  source        = "./function"
  function_name = "${var.name_prefix}-document-processor"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/document-processor"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 60
  memory_size   = 256
}

module "fn_ocr_extractor" {
  source        = "./function"
  function_name = "${var.name_prefix}-ocr-extractor"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/ocr-extractor"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 300
  memory_size   = 512
}

module "fn_classifier" {
  source        = "./function"
  function_name = "${var.name_prefix}-classifier"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/classifier"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 120
  memory_size   = 256
}

module "fn_ai_analyzer" {
  source        = "./function"
  function_name = "${var.name_prefix}-ai-analyzer"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/ai-analyzer"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 180
  memory_size   = 512
}

module "fn_validator" {
  source        = "./function"
  function_name = "${var.name_prefix}-validator"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/validator"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 60
  memory_size   = 256
}

module "fn_enrichment" {
  source        = "./function"
  function_name = "${var.name_prefix}-enrichment"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/enrichment"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 60
  memory_size   = 256
}

module "fn_chat_document" {
  source        = "./function"
  function_name = "${var.name_prefix}-chat-document"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/chat-document"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 60
  memory_size   = 256
}

module "fn_notifications" {
  source        = "./function"
  function_name = "${var.name_prefix}-notifications"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/notifications"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 30
  memory_size   = 256
}

module "fn_auth_authorizer" {
  source        = "./function"
  function_name = "${var.name_prefix}-auth-authorizer"
  handler       = "handler.handler"
  source_dir    = "${path.root}/../../backend/lambdas/auth-authorizer"
  role_arn      = aws_iam_role.lambda_exec.arn
  environment   = local.lambda_defaults.environment_vars
  layers        = local.lambda_defaults.layers
  timeout       = 10
  memory_size   = 128
}

output "document_upload_arn"    { value = module.fn_document_upload.function_arn }
output "document_processor_arn" { value = module.fn_document_processor.function_arn }
output "ocr_extractor_arn"      { value = module.fn_ocr_extractor.function_arn }
output "classifier_arn"         { value = module.fn_classifier.function_arn }
output "ai_analyzer_arn"        { value = module.fn_ai_analyzer.function_arn }
output "validator_arn"          { value = module.fn_validator.function_arn }
output "enrichment_arn"         { value = module.fn_enrichment.function_arn }
output "chat_document_arn"      { value = module.fn_chat_document.function_arn }
output "notifications_arn"      { value = module.fn_notifications.function_arn }
output "auth_authorizer_arn"    { value = module.fn_auth_authorizer.function_arn }
