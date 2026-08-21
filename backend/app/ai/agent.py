from typing import Dict, Any, Optional
from app.config import settings
from app.ai.rag_engine import RAGEngine

class ComplianceAgent:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ComplianceAgent, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
        
    def __init__(self):
        if not self._initialized:
            self.enabled = settings.AI_AGENT_ENABLED
            if self.enabled:
                self.rag = RAGEngine(
                    api_key=settings.OPENAI_API_KEY,
                    base_url=settings.OPENAI_BASE_URL,
                    model=settings.OPENAI_MODEL
                )
            else:
                self.rag = None
            self._initialized = True
            
    async def explain_violation(self, violation_type: str, details: dict = None) -> dict:
        if not self.enabled or not self.rag:
            from app.core.remediation_advisor import get_remediation
            fallback = get_remediation(violation_type)
            return {
                "explanation": fallback.get("title", violation_type),
                "dpdp_references": [{"section": fallback.get("dpdp_section", "N/A"), "title": fallback.get("title", ""), "relevance": "Deterministic match"}],
                "remediation_steps": fallback.get("steps", []),
                "severity_assessment": fallback.get("risk", "Unknown"),
                "risk_score": 75 if fallback.get("risk") == "High" else 50,
                "is_ai_generated": False,
            }
            
        return await self.rag.explain_incident(violation_type, details)
        
    async def chat(self, question: str, context: dict = None) -> dict:
        if not self.enabled or not self.rag:
            return {"answer": "AI Agent is currently disabled.", "is_ai_generated": False}
            
        return await self.rag.chat(question, context)
        
    async def analyze_incident(self, incident_data: dict) -> dict:
        violation_type = incident_data.get("type", "unknown")
        details = incident_data.get("details", {})
        return await self.explain_violation(violation_type, details)

# Global instance
agent = ComplianceAgent()
