resource "aws_api_gateway_rest_api" "main" {
  name        = "${var.name_prefix}-api"
  description = "Enterprise IDP REST API"

  endpoint_configuration {
    types = ["REGIONAL"]
  }
}

resource "aws_api_gateway_authorizer" "cognito" {
  name                   = "cognito-authorizer"
  rest_api_id            = aws_api_gateway_rest_api.main.id
  type                   = "TOKEN"
  authorizer_uri         = "arn:aws:apigateway:${data.aws_region.current.name}:lambda:path/2015-03-31/functions/${var.authorizer_lambda_arn}/invocations"
  identity_source        = "method.request.header.Authorization"
  authorizer_result_ttl_in_seconds = 300
}

data "aws_region" "current" {}

# /documents resource
resource "aws_api_gateway_resource" "documents" {
  rest_api_id = aws_api_gateway_rest_api.main.id
  parent_id   = aws_api_gateway_rest_api.main.root_resource_id
  path_part   = "documents"
}

resource "aws_api_gateway_resource" "document_id" {
  rest_api_id = aws_api_gateway_rest_api.main.id
  parent_id   = aws_api_gateway_resource.documents.id
  path_part   = "{id}"
}

resource "aws_api_gateway_resource" "document_chat" {
  rest_api_id = aws_api_gateway_rest_api.main.id
  parent_id   = aws_api_gateway_resource.document_id.id
  path_part   = "chat"
}

# POST /documents - upload
module "post_documents" {
  source         = "./method"
  rest_api_id    = aws_api_gateway_rest_api.main.id
  resource_id    = aws_api_gateway_resource.documents.id
  http_method    = "POST"
  lambda_arn     = var.upload_lambda_arn
  authorizer_id  = aws_api_gateway_authorizer.cognito.id
}

# GET /documents - list
module "get_documents" {
  source         = "./method"
  rest_api_id    = aws_api_gateway_rest_api.main.id
  resource_id    = aws_api_gateway_resource.documents.id
  http_method    = "GET"
  lambda_arn     = var.upload_lambda_arn
  authorizer_id  = aws_api_gateway_authorizer.cognito.id
}

# GET /documents/{id} - get by id
module "get_document_by_id" {
  source         = "./method"
  rest_api_id    = aws_api_gateway_rest_api.main.id
  resource_id    = aws_api_gateway_resource.document_id.id
  http_method    = "GET"
  lambda_arn     = var.upload_lambda_arn
  authorizer_id  = aws_api_gateway_authorizer.cognito.id
}

# POST /documents/{id}/chat
module "post_document_chat" {
  source         = "./method"
  rest_api_id    = aws_api_gateway_rest_api.main.id
  resource_id    = aws_api_gateway_resource.document_chat.id
  http_method    = "POST"
  lambda_arn     = var.chat_lambda_arn
  authorizer_id  = aws_api_gateway_authorizer.cognito.id
}

resource "aws_api_gateway_deployment" "main" {
  rest_api_id = aws_api_gateway_rest_api.main.id
  depends_on  = [module.post_documents, module.get_documents, module.get_document_by_id, module.post_document_chat]

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_api_gateway_stage" "main" {
  deployment_id = aws_api_gateway_deployment.main.id
  rest_api_id   = aws_api_gateway_rest_api.main.id
  stage_name    = var.environment

  xray_tracing_enabled = true

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.api_gw.arn
    format = jsonencode({
      requestId      = "$context.requestId"
      ip             = "$context.identity.sourceIp"
      requestTime    = "$context.requestTime"
      httpMethod     = "$context.httpMethod"
      resourcePath   = "$context.resourcePath"
      status         = "$context.status"
      responseLength = "$context.responseLength"
      tenantId       = "$context.authorizer.custom:tenant_id"
    })
  }
}

resource "aws_api_gateway_method_settings" "main" {
  rest_api_id = aws_api_gateway_rest_api.main.id
  stage_name  = aws_api_gateway_stage.main.stage_name
  method_path = "*/*"

  settings {
    throttling_burst_limit = 500
    throttling_rate_limit  = 1000
    logging_level          = "INFO"
    metrics_enabled        = true
  }
}

resource "aws_cloudwatch_log_group" "api_gw" {
  name              = "/aws/apigateway/${var.name_prefix}"
  retention_in_days = 30
}

# WebSocket API for real-time notifications
resource "aws_apigatewayv2_api" "websocket" {
  name                       = "${var.name_prefix}-ws"
  protocol_type              = "WEBSOCKET"
  route_selection_expression = "$request.body.action"
}

resource "aws_apigatewayv2_stage" "websocket" {
  api_id      = aws_apigatewayv2_api.websocket.id
  name        = var.environment
  auto_deploy = true
}

resource "aws_apigatewayv2_integration" "notifications" {
  api_id             = aws_apigatewayv2_api.websocket.id
  integration_type   = "AWS_PROXY"
  integration_uri    = var.notifications_lambda_arn
}

resource "aws_apigatewayv2_route" "connect" {
  api_id    = aws_apigatewayv2_api.websocket.id
  route_key = "$connect"
  target    = "integrations/${aws_apigatewayv2_integration.notifications.id}"
}

resource "aws_apigatewayv2_route" "disconnect" {
  api_id    = aws_apigatewayv2_api.websocket.id
  route_key = "$disconnect"
  target    = "integrations/${aws_apigatewayv2_integration.notifications.id}"
}

output "rest_api_url"      { value = aws_api_gateway_stage.main.invoke_url }
output "websocket_url"     { value = aws_apigatewayv2_stage.websocket.invoke_url }
output "websocket_endpoint" { value = "https://${aws_apigatewayv2_api.websocket.id}.execute-api.${data.aws_region.current.name}.amazonaws.com/${var.environment}" }
