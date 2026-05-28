resource "aws_cloudwatch_event_rule" "document_uploaded" {
  name        = "${var.name_prefix}-document-uploaded"
  description = "Triggers document processing when file is uploaded to S3"

  event_pattern = jsonencode({
    source      = ["aws.s3"]
    detail-type = ["Object Created"]
    detail = {
      bucket = { name = [var.documents_bucket] }
      object = { key = [{ prefix = "documents/" }] }
    }
  })
}

resource "aws_cloudwatch_event_target" "processor_lambda" {
  rule      = aws_cloudwatch_event_rule.document_uploaded.name
  target_id = "DocumentProcessor"
  arn       = var.processor_lambda_arn
}

resource "aws_lambda_permission" "eventbridge_invoke" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = var.processor_lambda_arn
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.document_uploaded.arn
}

# Dead letter queue for failed EventBridge deliveries
resource "aws_sqs_queue" "eventbridge_dlq" {
  name = "${var.name_prefix}-eventbridge-dlq"
}
