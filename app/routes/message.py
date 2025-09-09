"""
Message Handling Route - A2A Message Processing Endpoint
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
import time
from app.models import JSONRPCRequest, JSONRPCError
from app.config import get_settings, Settings
from app.rpc import process_jsonrpc_message

router = APIRouter()


@router.post("/")
async def send_message(
    request: JSONRPCRequest,
    http_request: Request,
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """
    A2A Message Processing Endpoint with Intelligent Tool Dispatching

    Processes JSON-RPC 2.0 messages according to A2A protocol specifications.
    Uses intelligent tool dispatching to analyze message content and route to
    appropriate capabilities (QA, code execution, web browsing, image analysis,
    hashing, memory management).

    Handles both text and file message parts with automatic content analysis.
    """
    start_time = time.time()
    content_length = http_request.headers.get("content-length")
    if content_length and int(content_length) > settings.max_message_size:
        error_response = JSONRPCError(
            error={
                "code": -32700,
                "message": "Parse error",
                "data": f"Message too large (>{settings.max_message_size} bytes)",
            },
            id=request.id,
        )
        return JSONResponse(content=error_response.model_dump(), status_code=413)

    response = await process_jsonrpc_message(request, settings)

    processing_time = time.time() - start_time

    return JSONResponse(
        content=response.model_dump(),
        headers={
            "Content-Type": "application/json",
            "X-Processing-Time": str(processing_time),
        },
    )
    # try:
    #     content_length = http_request.headers.get("content-length")
    #     if content_length and int(content_length) > settings.max_message_size:
    #         error_response = JSONRPCError(
    #             error={
    #                 "code": -32700,
    #                 "message": "Parse error",
    #                 "data": f"Message too large (>{settings.max_message_size} bytes)"
    #             },
    #             id=request.id
    #         )
    #         return JSONResponse(
    #             content=error_response.model_dump(),
    #             status_code=413
    #         )

    #     response = await process_jsonrpc_message(request, settings)

    #     processing_time = time.time() - start_time

    #     return JSONResponse(
    #         content=response.model_dump(),
    #         headers={
    #             "Content-Type": "application/json",
    #             "X-Processing-Time": str(processing_time)
    #         }
    #     )

    # except ValueError as e:
    #     error_response = JSONRPCError(
    #         error={
    #             "code": -32700,
    #             "message": "Parse error",
    #             "data": str(e)
    #         },
    #         id=getattr(request, 'id', None)
    #     )
    #     return JSONResponse(
    #         content=error_response.model_dump(),
    #         status_code=400
    #     )

    # except HTTPException as e:
    #     error_response = JSONRPCError(
    #         error={
    #             "code": -32603,
    #             "message": "Internal error",
    #             "data": e.detail
    #         },
    #         id=getattr(request, 'id', None)
    #     )
    #     return JSONResponse(
    #         content=error_response.model_dump(),
    #         status_code=e.status_code
    #     )

    # except Exception as e:
    #     error_response = JSONRPCError(
    #         error={
    #             "code": -32603,
    #             "message": "Internal error",
    #             "data": str(e)
    #         },
    #         id=getattr(request, 'id', None)
    #     )
    #     return JSONResponse(
    #         content=error_response.model_dump(),
    #         status_code=500
    #     )


@router.get("/message/status")
async def get_message_status():
    """
    Health check endpoint for message processing capability
    """
    return {
        "status": "healthy",
        "endpoint": "/",
        "protocol": "json-rpc-2.0",
        "capabilities_available": True,
    }
