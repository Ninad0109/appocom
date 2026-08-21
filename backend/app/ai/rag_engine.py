import json
import logging
from typing import Dict, Any, List, Optional
from openai import AsyncOpenAI
import traceback

from app.ai.knowledge_base import search_knowledge
from app.core.remediation_advisor import get_remediation

logger = logging.getLogger(__name__)

class RAGEngine:
    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        
        # Initialize OpenAI client only if api_key is provided
        self.client = None
        if self.api_key:
            self.client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            
    async def retrieve_context(self, violation_type: str, incident_details: dict) -> list[dict]:
        """Retrieve relevant context from the knowledge base."""
        # Build a search query from the violation type and details
        query = violation_type.replace('_', ' ')
        if incident_details:
            if "description" in incident_details:
                query += f" {incident_details['description']}"
            if "details" in incident_details:
                query += f" {incident_details['details']}"
                
        return search_knowledge(query, top_k=3)
        
    async def generate_explanation(self, violation_type: str, incident_details: dict, context: list[dict]) -> dict:
        """Generate explanation using the LLM and retrieved context."""
        if not self.client:
            raise ValueError("OpenAI client not initialized (API key missing)")
            
        system_prompt = """You are an expert DPDP (Digital Personal Data Protection) compliance AI for the Privacy Sentinel platform.
Your job is to explain why an incident is a violation of the DPDP Act and provide remediation steps.
Use the provided DPDP Act references (context) to support your explanation.
Return the result strictly as a JSON object with the following structure:
{
  "explanation": "Clear, natural language explanation of the violation",
  "dpdp_references": [
    {"section": "Section X / Rule Y", "title": "Title of section", "relevance": "Why it applies"}
  ],
  "remediation_steps": [
    "Step 1", "Step 2"
  ],
  "severity_assessment": "Low/Medium/High/Critical",
  "risk_score": 0
}"""

        context_str = "\n\n".join([f"{c['section']} - {c['title']}: {c['content']}" for c in context])
        
        user_prompt = f"""Analyze the following compliance incident based on the provided DPDP context.

Incident Type: {violation_type}
Incident Details: {json.dumps(incident_details or {})}

Relevant DPDP Context:
{context_str}
"""

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.1
        )
        
        content = response.choices[0].message.content
        return json.loads(content)
        
    async def explain_incident(self, violation_type: str, incident_details: dict = None) -> dict:
        """Full RAG pipeline to explain an incident."""
        try:
            if not self.client:
                raise ValueError("AI Agent not configured")
                
            context = await self.retrieve_context(violation_type, incident_details or {})
            result = await self.generate_explanation(violation_type, incident_details or {}, context)
            
            # Ensure AI flag is present
            result["is_ai_generated"] = True
            return result
            
        except Exception as e:
            logger.error(f"LLM explanation failed: {e}\n{traceback.format_exc()}")
            # Graceful fallback to deterministic templates
            fallback = get_remediation(violation_type)
            return {
                "explanation": fallback.get("title", violation_type),
                "dpdp_references": [{"section": fallback.get("dpdp_section", "N/A"), "title": fallback.get("title", ""), "relevance": "Deterministic match"}],
                "remediation_steps": fallback.get("steps", []),
                "severity_assessment": fallback.get("risk", "Unknown"),
                "risk_score": 75 if fallback.get("risk") == "High" else 50,
                "penalty": fallback.get("penalty", "Unknown"),
                "code_fix": fallback.get("code_fix", ""),
                "is_ai_generated": False,
                "ai_error": str(e)
            }

    async def chat(self, question: str, context: dict = None) -> dict:
        """Handle open-ended compliance questions."""
        if not self.client:
            return {"answer": "AI Agent is currently disabled or unconfigured.", "is_ai_generated": False}
            
        system_prompt = "You are a DPDP Act compliance expert assistant. Answer questions clearly and accurately."
        
        try:
            retrieved = search_knowledge(question, top_k=3)
            context_str = "\n\n".join([f"{c['section']} - {c['title']}: {c['content']}" for c in retrieved])
            
            user_prompt = f"Relevant DPDP Context:\n{context_str}\n\nQuestion: {question}"
            if context:
                user_prompt += f"\n\nAdditional Context: {json.dumps(context)}"
                
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3
            )
            
            return {
                "answer": response.choices[0].message.content,
                "references": retrieved,
                "is_ai_generated": True
            }
        except Exception as e:
            logger.error(f"Chat failed: {str(e)}")
            return {"answer": "Sorry, I am currently unable to process your request.", "is_ai_generated": False}
