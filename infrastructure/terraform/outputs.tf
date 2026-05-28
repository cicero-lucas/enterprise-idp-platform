output "api_gateway_url" {
  description = "REST API Gateway URL"
  value       = module.api_gateway.rest_api_url
}

output "websocket_url" {
  description = "WebSocket API Gateway URL"
  value       = module.api_gateway.websocket_url
}

output "cognito_user_pool_id" {
  description = "Cognito User Pool ID"
  value       = module.cognito.user_pool_id
}

output "cognito_client_id" {
  description = "Cognito App Client ID"
  value       = module.cognito.client_id
}

output "documents_bucket" {
  description = "S3 Documents Bucket"
  value       = module.s3.documents_bucket_name
}

output "cloudwatch_dashboard_url" {
  description = "CloudWatch Dashboard URL"
  value       = module.monitoring.dashboard_url
}
