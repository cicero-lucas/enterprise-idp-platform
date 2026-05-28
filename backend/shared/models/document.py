from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
import uuid


class DocumentStatus(str, Enum):
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    OCR_COMPLETED = "OCR_COMPLETED"
    CLASSIFIED = "CLASSIFIED"
    EXTRACTED = "EXTRACTED"
    VALIDATED = "VALIDATED"
    ENRICHED = "ENRICHED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class DocumentType(str, Enum):
    PDF = "PDF"
    IMAGE = "IMAGE"
    SPREADSHEET = "SPREADSHEET"
    UNKNOWN = "UNKNOWN"


class DocumentCategory(str, Enum):
    INVOICE = "INVOICE"
    CONTRACT = "CONTRACT"
    REPORT = "REPORT"
    RECEIPT = "RECEIPT"
    FORM = "FORM"
    LETTER = "LETTER"
    OTHER = "OTHER"


@dataclass
class ExtractedEntity:
    type: str
    value: str
    confidence: float
    page: Optional[int] = None


@dataclass
class DocumentMetadata:
    page_count: int = 0
    file_size_bytes: int = 0
    language: str = "pt"
    has_tables: bool = False
    has_forms: bool = False


@dataclass
class Document:
    tenant_id: str
    user_id: str
    file_name: str
    file_type: DocumentType
    s3_key: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: DocumentStatus = DocumentStatus.UPLOADED
    category: DocumentCategory = DocumentCategory.OTHER
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    extracted_text: Optional[str] = None
    extracted_entities: List[ExtractedEntity] = field(default_factory=list)
    ai_summary: Optional[str] = None
    ai_insights: Optional[Dict[str, Any]] = None
    confidence_score: float = 0.0
    error_message: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    processing_duration_ms: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "user_id": self.user_id,
            "file_name": self.file_name,
            "file_type": self.file_type.value,
            "s3_key": self.s3_key,
            "status": self.status.value,
            "category": self.category.value,
            "metadata": {
                "page_count": self.metadata.page_count,
                "file_size_bytes": self.metadata.file_size_bytes,
                "language": self.metadata.language,
                "has_tables": self.metadata.has_tables,
                "has_forms": self.metadata.has_forms,
            },
            "extracted_text": self.extracted_text,
            "extracted_entities": [
                {"type": e.type, "value": e.value, "confidence": e.confidence, "page": e.page}
                for e in self.extracted_entities
            ],
            "ai_summary": self.ai_summary,
            "ai_insights": self.ai_insights,
            "confidence_score": self.confidence_score,
            "error_message": self.error_message,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "processing_duration_ms": self.processing_duration_ms,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Document":
        metadata = DocumentMetadata(**data.get("metadata", {}))
        entities = [ExtractedEntity(**e) for e in data.get("extracted_entities", [])]
        doc = cls(
            id=data["id"],
            tenant_id=data["tenant_id"],
            user_id=data["user_id"],
            file_name=data["file_name"],
            file_type=DocumentType(data["file_type"]),
            s3_key=data["s3_key"],
            status=DocumentStatus(data["status"]),
            category=DocumentCategory(data.get("category", "OTHER")),
            metadata=metadata,
            extracted_entities=entities,
        )
        doc.extracted_text = data.get("extracted_text")
        doc.ai_summary = data.get("ai_summary")
        doc.ai_insights = data.get("ai_insights")
        doc.confidence_score = data.get("confidence_score", 0.0)
        doc.error_message = data.get("error_message")
        doc.created_at = data.get("created_at", doc.created_at)
        doc.updated_at = data.get("updated_at", doc.updated_at)
        doc.processing_duration_ms = data.get("processing_duration_ms")
        return doc
