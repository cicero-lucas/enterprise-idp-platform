# Architecture Diagrams

## System Overview

```mermaid
graph TB
    subgraph Client["Client Layer"]
        Browser["Browser\nNext.js App"]
    end

    subgraph CDN["Edge / CDN"]
        CF["CloudFront"]
    end

    subgraph Auth["Authentication"]
        Cognito["Amazon Cognito\nUser Pools + RBAC"]
    end

    subgraph API["API Layer"]
        APIGW["API Gateway REST\n+ Custom Authorizer"]
        WSGW["API Gateway\nWebSocket"]
    end

    subgraph Processing["Processing Pipeline"]
        EB["EventBridge\nS3 Object Created"]
        SFN["Step Functions\nDocument Pipeline"]
        
        subgraph Lambdas["Lambda Functions"]
            L1["document-processor\nTrigger SFN"]
            L2["ocr-extractor\nTextract"]
            L3["classifier\nBedrock Claude"]
            L4["ai-analyzer\nBedrock + Comprehend"]
            L5["validator\nQuality Check"]
            L6["enrichment\nComplete + Notify"]
        end
    end

    subgraph Storage["Storage Layer"]
        S3["S3\nDocuments + Versioning\nKMS Encrypted"]
        DDB["DynamoDB\nDocuments Table\nMulti-tenant GSIs"]
        RDS["RDS PostgreSQL\nAudit + Analytics"]
    end

    subgraph AI["AI / ML Services"]
        Textract["Amazon Textract\nOCR + Forms + Tables"]
        Bedrock["Amazon Bedrock\nClaude 3 Sonnet"]
        Comprehend["Amazon Comprehend\nNLP + Entities"]
    end

    subgraph Messaging["Async Messaging"]
        SNS["SNS\nNotifications Topic"]
        SQS["SQS\nDocument Queue + DLQ"]
    end

    subgraph Observability["Observability"]
        CW["CloudWatch\nLogs + Metrics + Alarms"]
        XRay["X-Ray\nDistributed Tracing"]
        Dashboard["CloudWatch Dashboard\nOperational View"]
    end

    Browser --> CF
    CF --> APIGW
    CF --> WSGW
    Browser --> Cognito
    Cognito --> APIGW

    APIGW --> L1
    APIGW --> L2
    S3 --> EB
    EB --> L1
    L1 --> SFN
    SFN --> L2
    SFN --> L3
    SFN --> L4
    SFN --> L5
    SFN --> L6

    L2 --> Textract
    L3 --> Bedrock
    L4 --> Bedrock
    L4 --> Comprehend

    L2 --> DDB
    L3 --> DDB
    L4 --> DDB
    L5 --> DDB
    L6 --> DDB
    L6 --> SNS

    SNS --> SQS
    SNS --> WSGW

    L1 --> S3
    APIGW --> S3

    L2 --> CW
    L3 --> CW
    SFN --> CW
    CW --> Dashboard
    L2 --> XRay
```

## Document Processing Pipeline (Step Functions)

```mermaid
stateDiagram-v2
    [*] --> OCR_Extraction
    OCR_Extraction --> Classify_Document : Success
    OCR_Extraction --> Handle_Failure : Error (3 retries)
    
    Classify_Document --> AI_Analysis : Success
    Classify_Document --> Handle_Failure : Error (2 retries)
    
    AI_Analysis --> Validate_Document : Success
    AI_Analysis --> Handle_Failure : Error (2 retries)
    
    Validate_Document --> Check_Validation
    
    Check_Validation --> Enrich_Complete : Valid
    Check_Validation --> Enrich_Complete : Invalid (with warnings)
    
    Enrich_Complete --> [*] : COMPLETED
    Handle_Failure --> [*] : FAILED
```

## Multi-Tenant Data Model

```mermaid
erDiagram
    TENANT {
        string tenant_id PK
        string name
        string plan
        datetime created_at
    }
    
    DOCUMENT {
        string id PK
        string tenant_id FK
        string user_id FK
        string file_name
        string file_type
        string s3_key
        string status
        string category
        json metadata
        string extracted_text
        json extracted_entities
        string ai_summary
        json ai_insights
        float confidence_score
        datetime created_at
        datetime updated_at
        int processing_duration_ms
    }
    
    USER {
        string id PK
        string tenant_id FK
        string email
        string role
        datetime created_at
    }
    
    AUDIT_LOG {
        string id PK
        string tenant_id FK
        string user_id FK
        string action
        string resource_id
        json metadata
        datetime timestamp
    }

    TENANT ||--o{ DOCUMENT : "owns"
    TENANT ||--o{ USER : "has"
    USER ||--o{ DOCUMENT : "uploads"
    USER ||--o{ AUDIT_LOG : "generates"
```

## Security Architecture

```mermaid
graph LR
    subgraph Internet
        User["User"]
    end

    subgraph AWS_Edge["AWS Edge"]
        WAF["AWS WAF\nRate Limiting\nSQL Injection Protection"]
        CF["CloudFront\nHTTPS Only\nOAC"]
    end

    subgraph Auth_Layer["Auth Layer"]
        Cognito["Cognito\nJWT + MFA\nAdvanced Security"]
        Authorizer["Lambda Authorizer\nJWT Validation\nRBAC Check"]
    end

    subgraph API_Layer["API Layer"]
        APIGW["API Gateway\nThrottling\nUsage Plans"]
    end

    subgraph Compute["Compute"]
        Lambda["Lambda\nMinimal IAM\nVPC Optional"]
    end

    subgraph Data["Data at Rest"]
        S3["S3\nKMS Encryption\nVersioning"]
        DDB["DynamoDB\nEncryption at Rest"]
        SM["Secrets Manager\nDB Credentials\nAPI Keys"]
    end

    User --> WAF
    WAF --> CF
    CF --> APIGW
    User --> Cognito
    Cognito --> APIGW
    APIGW --> Authorizer
    Authorizer --> APIGW
    APIGW --> Lambda
    Lambda --> S3
    Lambda --> DDB
    Lambda --> SM
```
