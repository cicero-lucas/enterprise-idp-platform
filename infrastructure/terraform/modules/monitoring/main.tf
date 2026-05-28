resource "aws_sns_topic" "alerts" {
  name = "${var.name_prefix}-alerts"
}

resource "aws_sns_topic_subscription" "email_alert" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# Alarms
resource "aws_cloudwatch_metric_alarm" "sfn_failures" {
  alarm_name          = "${var.name_prefix}-sfn-failures"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "ExecutionsFailed"
  namespace           = "AWS/States"
  period              = 300
  statistic           = "Sum"
  threshold           = 5
  alarm_description   = "Step Functions execution failures exceeded threshold"
  alarm_actions       = [aws_sns_topic.alerts.arn]
  dimensions = {
    StateMachineArn = var.state_machine_arn
  }
}

resource "aws_cloudwatch_metric_alarm" "dynamodb_throttles" {
  alarm_name          = "${var.name_prefix}-dynamodb-throttles"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "ThrottledRequests"
  namespace           = "AWS/DynamoDB"
  period              = 60
  statistic           = "Sum"
  threshold           = 10
  alarm_actions       = [aws_sns_topic.alerts.arn]
  dimensions = {
    TableName = var.documents_table
  }
}

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  for_each            = toset(["document-upload", "ocr-extractor", "ai-analyzer"])
  alarm_name          = "${var.name_prefix}-lambda-${each.key}-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 300
  statistic           = "Sum"
  threshold           = 10
  alarm_actions       = [aws_sns_topic.alerts.arn]
  dimensions = {
    FunctionName = "${var.name_prefix}-${each.key}"
  }
}

# CloudWatch Dashboard
resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = "${var.name_prefix}-operations"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0; y = 0; width = 12; height = 6
        properties = {
          title  = "Document Processing Pipeline"
          period = 300
          metrics = [
            ["AWS/States", "ExecutionsStarted", "StateMachineArn", var.state_machine_arn],
            ["AWS/States", "ExecutionsSucceeded", "StateMachineArn", var.state_machine_arn],
            ["AWS/States", "ExecutionsFailed", "StateMachineArn", var.state_machine_arn],
          ]
          view = "timeSeries"
          stat = "Sum"
        }
      },
      {
        type   = "metric"
        x      = 12; y = 0; width = 12; height = 6
        properties = {
          title  = "Lambda Performance"
          period = 300
          metrics = [
            ["AWS/Lambda", "Duration", "FunctionName", "${var.name_prefix}-ocr-extractor", { stat = "p99" }],
            ["AWS/Lambda", "Duration", "FunctionName", "${var.name_prefix}-ai-analyzer", { stat = "p99" }],
            ["AWS/Lambda", "Errors", "FunctionName", "${var.name_prefix}-document-upload", { stat = "Sum" }],
          ]
          view = "timeSeries"
        }
      },
      {
        type   = "metric"
        x      = 0; y = 6; width = 8; height = 6
        properties = {
          title  = "DynamoDB Operations"
          period = 60
          metrics = [
            ["AWS/DynamoDB", "SuccessfulRequestLatency", "TableName", var.documents_table, "Operation", "PutItem"],
            ["AWS/DynamoDB", "SuccessfulRequestLatency", "TableName", var.documents_table, "Operation", "Query"],
            ["AWS/DynamoDB", "ThrottledRequests", "TableName", var.documents_table],
          ]
          view = "timeSeries"
          stat = "Average"
        }
      },
      {
        type   = "metric"
        x      = 8; y = 6; width = 8; height = 6
        properties = {
          title  = "API Gateway"
          period = 60
          metrics = [
            ["AWS/ApiGateway", "Count", "ApiName", "${var.name_prefix}-api"],
            ["AWS/ApiGateway", "4XXError", "ApiName", "${var.name_prefix}-api"],
            ["AWS/ApiGateway", "5XXError", "ApiName", "${var.name_prefix}-api"],
          ]
          view = "timeSeries"
          stat = "Sum"
        }
      },
      {
        type   = "alarm"
        x      = 16; y = 6; width = 8; height = 6
        properties = {
          title  = "Active Alarms"
          alarms = [
            aws_cloudwatch_metric_alarm.sfn_failures.arn,
            aws_cloudwatch_metric_alarm.dynamodb_throttles.arn,
          ]
        }
      }
    ]
  })
}

output "dashboard_url" {
  value = "https://console.aws.amazon.com/cloudwatch/home#dashboards:name=${aws_cloudwatch_dashboard.main.dashboard_name}"
}

output "alerts_topic_arn" { value = aws_sns_topic.alerts.arn }
