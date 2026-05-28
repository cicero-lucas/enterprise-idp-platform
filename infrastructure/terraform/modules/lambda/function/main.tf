variable "function_name" { type = string }
variable "handler"       { type = string }
variable "source_dir"    { type = string }
variable "role_arn"      { type = string }
variable "environment"   { type = map(string) }
variable "layers"        { type = list(string) default = [] }
variable "timeout"       { type = number default = 30 }
variable "memory_size"   { type = number default = 256 }

data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = var.source_dir
  output_path = "${path.module}/zips/${var.function_name}.zip"
}

resource "aws_lambda_function" "this" {
  function_name    = var.function_name
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  handler          = var.handler
  runtime          = "python3.12"
  role             = var.role_arn
  timeout          = var.timeout
  memory_size      = var.memory_size
  architectures    = ["arm64"]
  layers           = var.layers

  environment {
    variables = var.environment
  }

  tracing_config {
    mode = "Active"
  }

  reserved_concurrent_executions = -1
}

output "function_arn"  { value = aws_lambda_function.this.arn }
output "function_name" { value = aws_lambda_function.this.function_name }
