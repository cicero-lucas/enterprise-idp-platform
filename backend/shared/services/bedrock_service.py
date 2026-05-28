import json
import os
import boto3
from typing import Dict, Any, Optional


class BedrockService:
    MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0"

    def __init__(self):
        self._client = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION", "us-east-1"))

    def _invoke(self, prompt: str, max_tokens: int = 1024) -> str:
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        })
        response = self._client.invoke_model(modelId=self.MODEL_ID, body=body)
        result = json.loads(response["body"].read())
        return result["content"][0]["text"]

    def summarize_document(self, text: str, category: str) -> str:
        prompt = (
            f"Você é um assistente especializado em análise de documentos corporativos.\n"
            f"Documento do tipo: {category}\n\n"
            f"Texto extraído:\n{text[:4000]}\n\n"
            f"Gere um resumo executivo conciso em português com os principais pontos do documento."
        )
        return self._invoke(prompt, max_tokens=512)

    def extract_insights(self, text: str, category: str) -> Dict[str, Any]:
        prompt = (
            f"Analise este documento corporativo do tipo {category} e retorne um JSON com:\n"
            f"- key_points: lista dos pontos principais\n"
            f"- action_items: ações identificadas\n"
            f"- risk_indicators: indicadores de risco\n"
            f"- sentiment: positivo/neutro/negativo\n\n"
            f"Texto:\n{text[:4000]}\n\n"
            f"Retorne APENAS o JSON válido, sem texto adicional."
        )
        raw = self._invoke(prompt, max_tokens=1024)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"key_points": [], "action_items": [], "risk_indicators": [], "sentiment": "neutro"}

    def chat_with_document(self, text: str, question: str, history: list = None) -> str:
        context = f"Documento:\n{text[:3000]}\n\n"
        history_text = ""
        if history:
            for msg in history[-4:]:
                role = "Usuário" if msg["role"] == "user" else "Assistente"
                history_text += f"{role}: {msg['content']}\n"
        prompt = (
            f"{context}"
            f"Histórico da conversa:\n{history_text}\n"
            f"Usuário: {question}\n\n"
            f"Responda em português de forma precisa e baseada apenas no documento fornecido."
        )
        return self._invoke(prompt, max_tokens=512)

    def classify_document(self, text: str) -> Dict[str, Any]:
        prompt = (
            f"Classifique este documento corporativo. Retorne JSON com:\n"
            f"- category: uma de [INVOICE, CONTRACT, REPORT, RECEIPT, FORM, LETTER, OTHER]\n"
            f"- confidence: número entre 0 e 1\n"
            f"- reasoning: breve justificativa\n\n"
            f"Texto:\n{text[:2000]}\n\n"
            f"Retorne APENAS o JSON válido."
        )
        raw = self._invoke(prompt, max_tokens=256)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"category": "OTHER", "confidence": 0.5, "reasoning": "Classificação automática"}
