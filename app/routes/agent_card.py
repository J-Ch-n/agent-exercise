"""
Agent Card Route - A2A Discovery Endpoint
"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.models import AgentCard
from app.config import get_settings, Settings

router = APIRouter()


@router.get("/.well-known/agent-card.json")
async def get_agent_card(settings: Settings = Depends(get_settings)) -> JSONResponse:
    """
    A2A Agent Discovery Endpoint

    Returns the agent card with capabilities and metadata
    according to A2A protocol specifications.
    """
    agent_card = AgentCard(
        agent_id="ape-agent-v1",
        name="APE Multi-Capability Agent",
        description="A2A-compliant agent with QA, code execution, web browsing, image understanding, hashing, and memory capabilities",
        version="1.0.0",
        capabilities=[
            "llm_qa_and_math",
            "code_execution",
            "web_browsing",
            "image_understanding",
            "hashing_operations",
            "conversational_memory",
        ],
        supported_formats=["text", "file"],
        max_message_size=settings.max_message_size,
        communication_protocol="json-rpc-2.0",
        endpoints={"message": "/"},
    )

    return JSONResponse(
        content=agent_card.model_dump(),
        headers={
            "Content-Type": "application/json",
            "Cache-Control": "public, max-age=3600",  # Cache for 1 hour
        },
    )
