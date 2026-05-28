resource "aws_iam_role" "sfn_exec" {
  name = "${var.name_prefix}-sfn-exec"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "states.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "sfn_policy" {
  name = "${var.name_prefix}-sfn-policy"
  role = aws_iam_role.sfn_exec.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["lambda:InvokeFunction"]
        Resource = [
          var.ocr_lambda_arn,
          var.classifier_lambda_arn,
          var.ai_analyzer_lambda_arn,
          var.validator_lambda_arn,
          var.enrichment_lambda_arn,
        ]
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogDelivery", "logs:GetLogDelivery", "logs:UpdateLogDelivery", "logs:DeleteLogDelivery", "logs:ListLogDeliveries", "logs:PutResourcePolicy", "logs:DescribeResourcePolicies", "logs:DescribeLogGroups"]
        Resource = "*"
      },
      {
        Effect   = "Allow"
        Action   = ["xray:PutTraceSegments", "xray:PutTelemetryRecords", "xray:GetSamplingRules", "xray:GetSamplingTargets"]
        Resource = "*"
      }
    ]
  })
}

resource "aws_cloudwatch_log_group" "sfn" {
  name              = "/aws/states/${var.name_prefix}-document-pipeline"
  retention_in_days = 30
}

resource "aws_sfn_state_machine" "document_pipeline" {
  name     = "${var.name_prefix}-document-pipeline"
  role_arn = aws_iam_role.sfn_exec.arn

  definition = templatefile("${path.root}/../../backend/step-functions/document-pipeline.json", {
    OcrExtractorLambdaArn  = var.ocr_lambda_arn
    ClassifierLambdaArn    = var.classifier_lambda_arn
    AiAnalyzerLambdaArn    = var.ai_analyzer_lambda_arn
    ValidatorLambdaArn     = var.validator_lambda_arn
    EnrichmentLambdaArn    = var.enrichment_lambda_arn
  })

  logging_configuration {
    log_destination        = "${aws_cloudwatch_log_group.sfn.arn}:*"
    include_execution_data = true
    level                  = "ERROR"
  }

  tracing_configuration {
    enabled = true
  }
}

output "state_machine_arn"  { value = aws_sfn_state_machine.document_pipeline.arn }
output "state_machine_name" { value = aws_sfn_state_machine.document_pipeline.name }
