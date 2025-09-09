"""
Conversational Memory Capability
"""

import json
from typing import List, Optional, Dict, Any
from datetime import datetime
from langchain_core.tools import tool
from langchain_core.stores import InMemoryStore
from app.models import ConversationRecord


class MemoryManager:
    """Manages conversation memory using InMemoryStore"""

    def __init__(self):
        self.memory_store = InMemoryStore()

    def store_conversation(
        self,
        thread_id: str,
        message_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Store a conversation message"""
        try:
            return self._store_in_memory(thread_id, message_id, role, content, metadata)
        except Exception as e:
            print(f"Error storing conversation: {e}")
            return False

    def _store_in_memory(
        self,
        thread_id: str,
        message_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Store conversation in memory"""
        try:
            key = f"conversation:{thread_id}:{message_id}"
            value = {
                "thread_id": thread_id,
                "message_id": message_id,
                "role": role,
                "content": content,
                "timestamp": datetime.utcnow().isoformat(),
                "metadata": metadata,
            }

            self.memory_store.mset([(key, json.dumps(value))])
            return True

        except Exception as e:
            print(f"Memory storage error: {e}")
            return False

    def retrieve_conversation_history(
        self, thread_id: str, limit: int = 50
    ) -> List[ConversationRecord]:
        """Retrieve conversation history for a thread"""
        try:
            return self._retrieve_from_memory(thread_id, limit)
        except Exception as e:
            print(f"Error retrieving conversation: {e}")
            return []

    def _retrieve_from_memory(
        self, thread_id: str, limit: int
    ) -> List[ConversationRecord]:
        """Retrieve conversation from memory"""
        try:
            # Get all keys for this thread
            all_keys = []
            for key in self.memory_store.yield_keys():
                if key.startswith(f"conversation:{thread_id}:"):
                    all_keys.append(key)

            # Get values and sort by timestamp
            records = []
            for key in all_keys:
                value_json = self.memory_store.mget([key])[0]
                if value_json:
                    value = json.loads(value_json)
                    record = ConversationRecord(
                        id=0,  # No database ID in memory store
                        thread_id=value["thread_id"],
                        message_id=value["message_id"],
                        role=value["role"],
                        content=value["content"],
                        timestamp=datetime.fromisoformat(value["timestamp"]),
                        metadata=(
                            json.dumps(value.get("metadata"))
                            if value.get("metadata")
                            else None
                        ),
                    )
                    records.append(record)

            # Sort by timestamp and limit
            records.sort(key=lambda x: x.timestamp)
            return records[-limit:] if len(records) > limit else records

        except Exception as e:
            print(f"Memory retrieval error: {e}")
            return []

    def search_conversations(
        self, query: str, thread_id: Optional[str] = None, limit: int = 10
    ) -> List[ConversationRecord]:
        """Search conversations by content"""
        try:
            return self._search_memory(query, thread_id, limit)
        except Exception as e:
            print(f"Error searching conversations: {e}")
            return []

    def _search_memory(
        self, query: str, thread_id: Optional[str], limit: int
    ) -> List[ConversationRecord]:
        """Search conversations in memory"""
        try:
            records = []
            query_lower = query.lower()

            for key in self.memory_store.yield_keys():
                if key.startswith("conversation:"):
                    if thread_id and not key.startswith(f"conversation:{thread_id}:"):
                        continue

                    value_json = self.memory_store.mget([key])[0]
                    if value_json:
                        value = json.loads(value_json)
                        if query_lower in value["content"].lower():
                            record = ConversationRecord(
                                id=0,  # No database ID in memory store
                                thread_id=value["thread_id"],
                                message_id=value["message_id"],
                                role=value["role"],
                                content=value["content"],
                                timestamp=datetime.fromisoformat(value["timestamp"]),
                                metadata=(
                                    json.dumps(value.get("metadata"))
                                    if value.get("metadata")
                                    else None
                                ),
                            )
                            records.append(record)

            # Sort by timestamp (most recent first) and limit
            records.sort(key=lambda x: x.timestamp, reverse=True)
            return records[:limit]

        except Exception as e:
            print(f"Memory search error: {e}")
            return []


_memory_manager: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """Get or create memory manager instance"""
    global _memory_manager
    if _memory_manager is None:
        _memory_manager = MemoryManager()
    return _memory_manager


@tool
def store_memory(content: str, context: Optional[str] = None) -> str:
    """Store information in conversational memory.

    Args:
        content: Information to store
        context: Additional context for the memory

    Returns:
        Confirmation of storage
    """
    try:
        memory_manager = get_memory_manager()

        thread_id = "default"
        message_id = f"memory_{datetime.utcnow().isoformat()}"

        metadata = {"context": context} if context else None

        success = memory_manager.store_conversation(
            thread_id=thread_id,
            message_id=message_id,
            role="memory",
            content=content,
            metadata=metadata,
        )

        if success:
            return f"Memory stored successfully: {content[:100]}..."
        else:
            return "Failed to store memory"

    except Exception as e:
        return f"Error storing memory: {str(e)}"


@tool
def recall_memory(query: str, thread_id: Optional[str] = None) -> str:
    """Retrieve information from conversational memory.

    Args:
        query: Search query for memory retrieval
        thread_id: Optional thread ID to limit search scope

    Returns:
        Retrieved information or "not found"
    """
    try:
        memory_manager = get_memory_manager()

        records = memory_manager.search_conversations(query, thread_id, limit=5)

        if not records:
            return "No relevant memories found"

        results = []
        for record in records:
            timestamp = record.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            results.append(f"[{timestamp}] {record.content}")

        return "\n\n".join(results)

    except Exception as e:
        return f"Error recalling memory: {str(e)}"


@tool
def get_conversation_history(thread_id: str, limit: int = 10) -> str:
    """Get recent conversation history for a thread.

    Args:
        thread_id: Thread identifier
        limit: Maximum number of messages to retrieve

    Returns:
        Formatted conversation history
    """
    try:
        memory_manager = get_memory_manager()

        records = memory_manager.retrieve_conversation_history(thread_id, limit)

        if not records:
            return "No conversation history found"

        results = []
        for record in records:
            timestamp = record.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            results.append(f"[{timestamp}] {record.role}: {record.content}")

        return "\n".join(results)

    except Exception as e:
        return f"Error retrieving conversation history: {str(e)}"
