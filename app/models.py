"""
A2A Protocol and Internal Data Models
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Union, Literal, Dict, Any
from datetime import datetime
import uuid


class FilePart(BaseModel):
    bytes: str = Field(..., description="Base64 encoded file data")


class MessagePart(BaseModel):
    kind: Literal["text", "file"] = Field(..., description="Type of message part")
    text: Optional[str] = Field(None, description="Text content for text parts")
    file: Optional[FilePart] = Field(None, description="File data for file parts")


class Message(BaseModel):
    messageId: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique message identifier",
    )
    role: Literal["user", "assistant", "agent"] = Field(..., description="Message role")
    parts: List[MessagePart] = Field(..., description="Message parts")


class MessageParams(BaseModel):
    message: Message = Field(..., description="Message to process")


class JSONRPCRequest(BaseModel):
    jsonrpc: Literal["2.0"] = Field(..., description="JSON-RPC version")
    method: Literal["message/send"] = Field(..., description="RPC method")
    params: MessageParams = Field(..., description="Method parameters")
    id: str = Field(..., description="Request identifier")


class JSONRPCResponse(BaseModel):
    jsonrpc: Literal["2.0"] = Field("2.0", description="JSON-RPC version")
    result: Union[str, Dict[str, Any]] = Field(
        ..., description="Response payload; may be a string or an object"
    )
    id: str = Field(..., description="Request identifier")


class JSONRPCError(BaseModel):
    jsonrpc: Literal["2.0"] = Field("2.0", description="JSON-RPC version")
    error: Dict[str, Any] = Field(..., description="Error details")
    id: Optional[str] = Field(None, description="Request identifier")


class AgentCard(BaseModel):
    agent_id: str = Field("ape-agent-v1", description="Agent identifier")
    name: str = Field("APE Multi-Capability Agent", description="Agent name")
    description: str = Field(
        "A2A-compliant agent with QA, code execution, web browsing, image understanding, hashing, and memory capabilities",
        description="Agent description",
    )
    version: str = Field("1.0.0", description="Agent version")
    capabilities: List[str] = Field(
        default=[
            "qa_and_math",
            "code_execution",
            "web_browsing",
            "image_understanding",
            "hashing_operations",
            "conversational_memory",
        ],
        description="List of agent capabilities",
    )
    supported_formats: List[str] = Field(
        ["text", "file"], description="Supported message formats"
    )
    max_message_size: int = Field(10485760, description="Maximum message size in bytes")
    communication_protocol: str = Field(
        "json-rpc-2.0", description="Communication protocol"
    )
    endpoints: Dict[str, str] = Field(
        default={"message": ""}, description="Available endpoints"
    )


class ConversationThread(BaseModel):
    thread_id: str = Field(..., description="Thread identifier")
    messages: List[Message] = Field(
        default_factory=list, description="Messages in thread"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Last update timestamp"
    )


class ToolResult(BaseModel):
    tool_name: str = Field(..., description="Name of the tool used")
    result: str = Field(..., description="Tool execution result")
    success: bool = Field(..., description="Whether execution was successful")
    error: Optional[str] = Field(None, description="Error message if any")
    execution_time: Optional[float] = Field(
        None, description="Execution time in seconds"
    )


class AgentResponse(BaseModel):
    content: str = Field(..., description="Response content")
    tools_used: List[str] = Field(
        default_factory=list, description="List of tools used"
    )
    execution_time: float = Field(..., description="Total execution time")
    memory_operations: List[str] = Field(
        default_factory=list, description="Memory operations performed"
    )


class ConversationRecord(BaseModel):
    id: Optional[int] = None
    thread_id: str
    message_id: str
    role: str
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[str] = None
