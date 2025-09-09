"""
JSON-RPC 2.0 Message Processing for A2A Protocol
"""

import base64
import uuid
from typing import Optional, List, Dict, Any
import asyncio

from app.models import JSONRPCRequest, JSONRPCResponse, JSONRPCError, MessagePart
from app.config import Settings
from workflows.agent_executor import process_agent_message
from capabilities.memory import get_memory_manager
from app.tool_dispatcher import analyze_and_dispatch


async def process_jsonrpc_message(
    request: JSONRPCRequest, settings: Settings
) -> JSONRPCResponse:
    """
    Process a JSON-RPC 2.0 message according to A2A protocol

    Args:
        request: JSON-RPC request with A2A message
        settings: Application settings

    Returns:
        JSON-RPC response with agent's reply
    """
    try:
        user_message = request.params.message

        text_content, image_data = _parse_message_parts(user_message.parts)

        if not text_content and not image_data:
            raise ValueError("Message must contain at least text or image content")

        thread_id = f"thread_{user_message.messageId}"

        has_image = image_data is not None
        if text_content:
            categories, tools, enhanced_prompt, dispatch_metadata = (
                analyze_and_dispatch(text_content, has_image)
            )
        else:
            categories = ["image_analysis"]
            tools = []
            enhanced_prompt = "Please analyze the provided image."
            dispatch_metadata = {
                "detected_categories": ["image_analysis"],
                "has_image": True,
            }

        memory_manager = get_memory_manager()
        if text_content:
            memory_manager.store_conversation(
                thread_id=thread_id,
                message_id=user_message.messageId,
                role="user",
                content=text_content,
                metadata={
                    "has_image": has_image,
                    "dispatch_analysis": dispatch_metadata,
                    "detected_categories": (
                        [cat.value for cat in categories]
                        if text_content
                        else ["image_analysis"]
                    ),
                },
            )

        agent_result = await process_agent_message(
            message=text_content or "Please analyze the provided image.",
            thread_id=thread_id,
            image_data=image_data,
            tools=tools,
        )

        response_content = agent_result.get(
            "response", "I apologize, but I couldn't process your request."
        )

        response_message_id = str(uuid.uuid4())
        memory_manager.store_conversation(
            thread_id=thread_id,
            message_id=response_message_id,
            role="agent",
            content=response_content,
            metadata={
                "tools_used": agent_result.get("tools_used", []),
                "processing_error": agent_result.get("error"),
                "dispatch_analysis": (
                    dispatch_metadata
                    if text_content
                    else {"detected_categories": ["image_analysis"]}
                ),
                "detected_categories": (
                    [cat.value for cat in categories]
                    if text_content
                    else ["image_analysis"]
                ),
            },
        )

        response_history = [
            {
                "messageId": response_message_id,
                "role": "agent",
                "parts": [{"kind": "text", "text": response_content}],
            }
        ]

        return JSONRPCResponse(result={"history": response_history}, id=request.id)

    except Exception as e:
        raise ValueError(f"Error processing message: {str(e)}")


def _parse_message_parts(parts: List[MessagePart]) -> tuple:
    """
    Parse message parts to extract text content and image data

    Args:
        parts: List of message parts

    Returns:
        Tuple of (text_content, image_data) where both are Optional[str]
    """
    text_content = None
    image_data = None

    for part in parts:
        if part.kind == "text" and part.text:
            if text_content is None:
                text_content = part.text
            else:
                text_content += "\n" + part.text

        elif part.kind == "file" and part.file:
            try:
                base64.b64decode(part.file.bytes)
                image_data = part.file.bytes
            except Exception as e:
                raise ValueError(f"Invalid base64 file data: {str(e)}")

    return text_content, image_data


async def create_error_response(
    error_code: int,
    error_message: str,
    request_id: Optional[str] = None,
    error_data: Optional[Any] = None,
) -> JSONRPCError:
    """
    Create a JSON-RPC error response

    Args:
        error_code: Error code (standard JSON-RPC codes)
        error_message: Error message
        request_id: Original request ID
        error_data: Additional error data

    Returns:
        JSON-RPC error response
    """
    return JSONRPCError(
        error={"code": error_code, "message": error_message, "data": error_data},
        id=request_id,
    )


class JSONRPCErrorCodes:
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
