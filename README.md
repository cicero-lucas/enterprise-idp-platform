# Enterprise Intelligent Document Processing Platform

A cloud-native, serverless, multi-tenant platform for intelligent document processing at enterprise scale, built on AWS.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         ENTERPRISE IDP                               │
├──────────────┬──────────────────────────────┬───────────────────────┤
│   Frontend   │         Backend              │    AI / ML            │
│  Next.js 14  │  Lambda + Step Functions     │  Bedrock Claude 3     │
│  Amplify UI  │  API Gateway + EventBridge   │  Textract + Comprehend│
│  WebSocket   │  DynamoDB + RDS + S3         │  Generative AI        │
└──────────────┴──────────────────────────────┴───────────────────────┘
```

## Features

- **Document Upload** — Presigned S3 URLs, drag-and-drop, multi-format support (PDF, JPEG, PNG, TIFF, XLSX, CSV)
- **Async Processing Pipeline** — Step Functions orchestrating OCR → Classification → AI Analysis → Validation → Enrichment
- **Generative AI** — Summaries, insights, entity extraction, and contextual chat powered by Claude 3 Sonnet
- **Real-time Dashboard** — WebSocket-based live status updates, processing metrics, charts
- **Multi-tenant** — Tenant isolation at DynamoDB partition key level, Cognito custom attributes
- **RBAC** — Admin / Manager / Analyst / Viewer roles via Cognito groups + Lambda authorizer
- **Observability** — CloudWatch dashboards, X-Ray tracing, automated alarms, SNS alerts
- **IaC** — Full Terraform with modular architecture, 3 environments (dev/staging/prod)
- **CI/CD** — GitHub Actions with blue/green deployment, automated rollback, security scanning

## Project Structure

```
.
├── frontend/                    # Next.js 14 application
│   ├── src/
│   │   ├── app/                 # App Router pages
│   │   │   ├── (auth)/login/    # Cognito login page
│   │   │   ├── dashboard/       # Main operational dashboard
│   │   │   └── documents/[id]/  # Document detail + AI chat
│   │   ├── components/
│   │   │   ├── dashboard/       # StatsCards, ProcessingChart
│   │   │   ├── documents/       # DocumentUploader, DocumentTable
│   │   │   └── providers/       # Auth, Query providers
│   │   ├── hooks/               # useDocuments, useWebSocket
│   │   ├── store/               # Zustand document store
│   │   └── types/               # TypeScript interfaces
│   └── Dockerfile
│
├── backend/
│   ├── lambdas/
│   │   ├── document-upload/     # POST /documents → presigned URL
│   │   ├── document-processor/  # S3 event → start Step Functions
│   │   ├── ocr-extractor/       # Textract OCR
│   │   ├── classifier/          # Bedrock document classification
│   │   ├── ai-analyzer/         # Bedrock summary + Comprehend entities
│   │   ├── validator/           # Quality validation
│   │   ├── enrichment/          # Complete + SNS notification
│   │   ├── chat-document/       # POST /documents/{id}/chat
│   │   ├── notifications/       # WebSocket broadcast
│   │   └── auth-authorizer/     # JWT + RBAC Lambda authorizer
│   ├── shared/
│   │   ├── models/document.py   # Domain model (DDD)
│   │   ├── repositories/        # Repository Pattern (DynamoDB)
│   │   ├── services/            # S3, Bedrock, Textract, Comprehend
│   │   └── utils/lambda_utils.py
│   ├── step-functions/
│   │   └── document-pipeline.json
│   └── tests/
│       ├── unit/
│       └── integration/
│
├── infrastructure/
│   ├── terraform/
│   │   ├── main.tf              # Root module
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   ├── modules/
│   │   │   ├── api-gateway/     # REST + WebSocket APIs
│   │   │   ├── cognito/         # User Pool + Groups + MFA
│   │   │   ├── dynamodb/        # Documents + Connections tables
│   │   │   ├── eventbridge/     # S3 → Lambda trigger
│   │   │   ├── lambda/          # All Lambda functions + IAM
│   │   │   ├── monitoring/      # CloudWatch dashboards + alarms
│   │   │   ├── rds/             # PostgreSQL for analytics
│   │   │   ├── s3/              # Documents bucket + lifecycle
│   │   │   ├── sqs-sns/         # Queues + topics
│   │   │   └── step-functions/  # State machine
│   │   └── envs/
│   │       ├── dev/
│   │       ├── staging/
│   │       └── prod/
│   └── docker/
│
├── .github/
│   ├── workflows/ci-cd.yml      # Full CI/CD pipeline
│   └── actions/deploy/          # Reusable deploy action
│
└── docs/
    └── diagrams/architecture.md
```

## Quick Start

### Prerequisites

- AWS CLI configured with appropriate permissions
- Terraform >= 1.6.0
- Node.js >= 20
- Python >= 3.12
- Docker

### 1. Infrastructure Setup

```bash
# Bootstrap Terraform state backend (one-time)
aws s3 mb s3://idp-terraform-state --region us-east-1
aws dynamodb create-table \
  --table-name idp-terraform-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST

# Deploy dev environment
cd infrastructure/terraform
terraform init
terraform apply -var-file=envs/dev/terraform.tfvars \
  -var="db_password=YourSecurePassword123!"
```

### 2. Frontend Setup

```bash
cd frontend
cp .env.example .env.local
# Fill in values from Terraform outputs
npm install
npm run dev
```

### 3. Backend Layer Build

```bash
cd backend/shared
pip install -r requirements.txt -t layer/python --no-cache-dir
mkdir -p layer/python/shared
cp -r models repositories services utils __init__.py layer/python/shared/
cd layer && zip -r ../layer.zip python/
```

### 4. Run Tests

```bash
# Backend
pip install -r backend/shared/requirements-dev.txt
pytest backend/tests/ -v --cov=backend

# Frontend
cd frontend && npm test
```

## Document Processing Flow

```
User uploads file
      │
      ▼
POST /documents ──► Lambda generates presigned S3 URL
      │
      ▼
Browser PUT to S3 presigned URL
      │
      ▼
S3 Object Created ──► EventBridge Rule
      │
      ▼
document-processor Lambda ──► Start Step Functions execution
      │
      ▼
┌─────────────────────────────────────────┐
│           Step Functions Pipeline        │
│                                          │
│  ocr-extractor (Textract)               │
│       ↓                                  │
│  classifier (Bedrock Claude 3)          │
│       ↓                                  │
│  ai-analyzer (Bedrock + Comprehend)     │
│       ↓                                  │
│  validator (quality check)              │
│       ↓                                  │
│  enrichment (complete + SNS notify)     │
└─────────────────────────────────────────┘
      │
      ▼
SNS ──► WebSocket Lambda ──► Browser real-time update
```

## AWS Services Used

| Service | Purpose |
|---|---|
| Lambda | All compute (10 functions, arm64, Python 3.12) |
| API Gateway REST | HTTP API with Cognito authorizer |
| API Gateway WebSocket | Real-time notifications |
| Step Functions | Document processing orchestration |
| EventBridge | S3 → Lambda event routing |
| SQS | Async queue + DLQ |
| SNS | Fan-out notifications |
| S3 | Document storage (KMS, versioning, lifecycle) |
| DynamoDB | Primary document store (multi-tenant GSIs) |
| RDS PostgreSQL | Analytics and audit logs |
| Cognito | Authentication, MFA, RBAC groups |
| Textract | OCR, forms, tables extraction |
| Bedrock (Claude 3) | Summarization, classification, chat, insights |
| Comprehend | Entity extraction, sentiment, key phrases |
| CloudWatch | Logs, metrics, dashboards, alarms |
| X-Ray | Distributed tracing |
| Secrets Manager | DB credentials, API keys |
| IAM | Least-privilege roles per Lambda |

## Security

- **Authentication**: Cognito with MFA (TOTP), advanced security mode
- **Authorization**: Lambda authorizer with JWT validation + RBAC
- **Encryption**: KMS for S3, DynamoDB, SQS, SNS; TLS in transit
- **Network**: Private subnets for RDS, security groups
- **Secrets**: Secrets Manager for all credentials (never in env vars)
- **Audit**: CloudWatch access logs on API Gateway with tenant context
- **File validation**: Content-type allowlist, 50MB size limit
- **Rate limiting**: API Gateway throttling (1000 RPS burst, 500 steady)

## Scalability Strategy

| Component | Scaling Mechanism |
|---|---|
| Lambda | Automatic concurrency scaling (reserved: -1) |
| DynamoDB | PAY_PER_REQUEST (on-demand) |
| Step Functions | Unlimited parallel executions |
| API Gateway | Managed, auto-scales |
| S3 | Unlimited storage, automatic partitioning |
| SQS | Unlimited throughput, DLQ for failures |

**Estimated capacity**: 10,000+ documents/hour with zero configuration changes.

## Cost Estimate (Monthly)

| Environment | Estimated Cost |
|---|---|
| Dev | ~$50–80/month |
| Staging | ~$150–200/month |
| Production (10K docs/day) | ~$800–1,200/month |

Key cost drivers: Bedrock inference (~60%), RDS (~20%), Lambda/Step Functions (~15%).

Use [AWS Pricing Calculator](https://calculator.aws) for precise estimates based on your volume.

## CI/CD Pipeline

```
Push to develop  ──► Test → Security Scan → Deploy Dev
Push to staging  ──► Test → Security Scan → Deploy Staging
Push to main     ──► Test → Security Scan → Deploy Prod (blue/green)
                                                    │
                                              Auto-rollback on failure
```

## Engineering Patterns Applied

- **Clean Architecture** — Domain models isolated from infrastructure
- **Repository Pattern** — `DocumentRepository` abstracts DynamoDB
- **DDD** — `Document` aggregate with value objects (`DocumentStatus`, `DocumentCategory`)
- **Event-Driven Architecture** — S3 → EventBridge → Lambda → Step Functions → SNS
- **CQRS** — Separate read (GET /documents) and write (POST /documents) paths
- **SOLID** — Single responsibility per Lambda, dependency injection via constructor

## Environment Variables

### Backend (Lambda)
| Variable | Description |
|---|---|
| `DOCUMENTS_TABLE` | DynamoDB table name |
| `DOCUMENTS_BUCKET` | S3 bucket name |
| `STATE_MACHINE_ARN` | Step Functions ARN |
| `NOTIFICATIONS_TOPIC_ARN` | SNS topic ARN |
| `COGNITO_USER_POOL_ID` | Cognito pool ID |
| `COGNITO_CLIENT_ID` | Cognito app client ID |
| `WEBSOCKET_ENDPOINT` | WebSocket API endpoint |

### Frontend
| Variable | Description |
|---|---|
| `NEXT_PUBLIC_API_URL` | REST API Gateway URL |
| `NEXT_PUBLIC_WS_URL` | WebSocket API URL |
| `NEXT_PUBLIC_COGNITO_USER_POOL_ID` | Cognito pool ID |
| `NEXT_PUBLIC_COGNITO_CLIENT_ID` | Cognito client ID |
| `NEXT_PUBLIC_COGNITO_DOMAIN` | Cognito hosted UI domain |

## License

MIT
