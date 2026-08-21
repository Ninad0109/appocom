from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Body
from pydantic import BaseModel
from app.ai.agent import agent

router = APIRouter(prefix="/ai", tags=["AI"])

class ChatRequest(BaseModel):
    question: str
    context: Optional[Dict[str, Any]] = None

@router.get("/explain/{violation_type}")
async def explain_violation(violation_type: str, details: Optional[str] = None):
    """
    Get AI-powered explanation and remediation for a specific violation type.
    Falls back to deterministic results if AI is disabled or fails.
    """
    import json
    
    parsed_details = {}
    if details:
        try:
            parsed_details = json.loads(details)
        except json.JSONDecodeError:
            pass
            
    result = await agent.explain_violation(violation_type, parsed_details)
    return result

@router.post("/chat")
async def chat(request: ChatRequest):
    """
    Chat with the DPDP compliance AI agent.
    """
    result = await agent.chat(request.question, request.context)
    return result

@router.get("/health")
async def health_check():
    """
    Check the health of the AI Agent.
    """
    status = "healthy" if agent.enabled else "disabled"
    return {
        "status": status,
        "is_enabled": agent.enabled
    }
