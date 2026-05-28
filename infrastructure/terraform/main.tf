terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.0"
    }
  }
  backend "s3" {
    bucket         = "idp-terraform-state"
    key            = "terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "idp-terraform-locks"
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "enterprise-idp"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

locals {
  name_prefix = "idp-${var.environment}"
}

module "s3" {
  source      = "./modules/s3"
  name_prefix = local.name_prefix
  environment = var.environment
}

module "dynamodb" {
  source      = "./modules/dynamodb"
  name_prefix = local.name_prefix
  environment = var.environment
}

module "rds" {
  source         = "./modules/rds"
  name_prefix    = local.name_prefix
  environment    = var.environment
  vpc_id         = var.vpc_id
  subnet_ids     = var.private_subnet_ids
  db_password    = var.db_password
}

module "cognito" {
  source      = "./modules/cognito"
  name_prefix = local.name_prefix
  environment = var.environment
  app_domain  = var.app_domain
}

module "sqs_sns" {
  source      = "./modules/sqs-sns"
  name_prefix = local.name_prefix
  environment = var.environment
}

module "lambda" {
  source                   = "./modules/lambda"
  name_prefix              = local.name_prefix
  environment              = var.environment
  documents_bucket         = module.s3.documents_bucket_name
  documents_table          = module.dynamodb.documents_table_name
  connections_table        = module.dynamodb.connections_table_name
  notifications_topic_arn  = module.sqs_sns.notifications_topic_arn
  state_machine_arn        = module.step_functions.state_machine_arn
  cognito_user_pool_id     = module.cognito.user_pool_id
  cognito_client_id        = module.cognito.client_id
  websocket_endpoint       = module.api_gateway.websocket_endpoint
  lambda_layer_arn         = aws_lambda_layer_version.shared_layer.arn
}

module "step_functions" {
  source              = "./modules/step-functions"
  name_prefix         = local.name_prefix
  environment         = var.environment
  ocr_lambda_arn      = module.lambda.ocr_extractor_arn
  classifier_lambda_arn = module.lambda.classifier_arn
  ai_analyzer_lambda_arn = module.lambda.ai_analyzer_arn
  validator_lambda_arn = module.lambda.validator_arn
  enrichment_lambda_arn = module.lambda.enrichment_arn
}

module "api_gateway" {
  source                  = "./modules/api-gateway"
  name_prefix             = local.name_prefix
  environment             = var.environment
  upload_lambda_arn       = module.lambda.document_upload_arn
  chat_lambda_arn         = module.lambda.chat_document_arn
  authorizer_lambda_arn   = module.lambda.auth_authorizer_arn
  cognito_user_pool_arn   = module.cognito.user_pool_arn
  notifications_lambda_arn = module.lambda.notifications_arn
}

module "eventbridge" {
  source              = "./modules/eventbridge"
  name_prefix         = local.name_prefix
  environment         = var.environment
  documents_bucket    = module.s3.documents_bucket_name
  processor_lambda_arn = module.lambda.document_processor_arn
}

module "monitoring" {
  source              = "./modules/monitoring"
  name_prefix         = local.name_prefix
  environment         = var.environment
  alert_email         = var.alert_email
  state_machine_arn   = module.step_functions.state_machine_arn
  documents_table     = module.dynamodb.documents_table_name
}

resource "aws_lambda_layer_version" "shared_layer" {
  filename            = "${path.module}/../../backend/shared/layer.zip"
  layer_name          = "${local.name_prefix}-shared-layer"
  compatible_runtimes = ["python3.12"]
  description         = "Shared utilities, models, and services"
}
