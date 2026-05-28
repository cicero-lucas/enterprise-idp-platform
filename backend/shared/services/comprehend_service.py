import os
import boto3
from typing import List, Dict, Any
from ..models.document import ExtractedEntity


class ComprehendService:
    def __init__(self):
        self._client = boto3.client("comprehend")

    def extract_entities(self, text: str) -> List[ExtractedEntity]:
        if not text or len(text.strip()) < 10:
            return []
        # Comprehend has 5000 byte limit per request
        chunk = text[:4900]
        response = self._client.detect_entities(Text=chunk, LanguageCode="pt")
        entities = []
        seen = set()
        for entity in response.get("Entities", []):
            key = (entity["Type"], entity["Text"])
            if key not in seen and entity["Score"] >= 0.7:
                seen.add(key)
                entities.append(ExtractedEntity(
                    type=entity["Type"],
                    value=entity["Text"],
                    confidence=entity["Score"],
                ))
        return entities

    def detect_language(self, text: str) -> str:
        if not text or len(text.strip()) < 10:
            return "pt"
        response = self._client.detect_dominant_language(Text=text[:300])
        languages = response.get("Languages", [])
        if languages:
            return languages[0]["LanguageCode"]
        return "pt"

    def detect_sentiment(self, text: str, language: str = "pt") -> Dict[str, Any]:
        if not text or len(text.strip()) < 10:
            return {"sentiment": "NEUTRAL", "scores": {}}
        response = self._client.detect_sentiment(Text=text[:4900], LanguageCode=language)
        return {
            "sentiment": response["Sentiment"],
            "scores": response.get("SentimentScore", {}),
        }

    def detect_key_phrases(self, text: str, language: str = "pt") -> List[str]:
        if not text or len(text.strip()) < 10:
            return []
        response = self._client.detect_key_phrases(Text=text[:4900], LanguageCode=language)
        return [
            p["Text"] for p in response.get("KeyPhrases", [])
            if p["Score"] >= 0.8
        ][:20]
