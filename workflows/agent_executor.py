"""
LangGraph Agent Orchestration with ReAct Pattern
"""

from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from app.config import get_settings
from capabilities.qa import answer_question
from capabilities.code_exec import execute_python_code, check_code_syntax
from capabilities.browsing import (
    browse_website,
    play_tic_tac_toe,
    extract_links,
    check_browser_status,
)
from capabilities.image_understanding import analyze_image, classify_animal
from capabilities.hashing import sequential_hash_operations
from capabilities.memory import store_memory, recall_memory, get_conversation_history


SYSTEM_PROMPT = """You are an intelligent agent capable of:

1. **General Q&A and Mathematical Calculations**: Answer questions and solve math problems. For math problems that request "digits" in the answer, respond with numbers only.

2. **Python Code Execution**: Write and execute Python code in a sandboxed environment for complex calculations and data processing.

3. **Web Browsing and Interaction**: Navigate websites, extract information, interact with web forms, and even play games like Tic-Tac-Toe.

4. **Image Understanding and Analysis**: Analyze images, classify objects, extract text (OCR), and describe scenes using vision capabilities.

5. **Cryptographic Hash Operations**: Perform various hash operations including sequential hashing with different algorithms.

6. **Conversational Memory Management**: Store and retrieve information across conversations to maintain context.

**Important Guidelines:**
- For math problems requesting digits, respond with numbers only (e.g., "18", "27")
- For code tasks, write and execute Python code to solve the problem
- For web tasks, use appropriate browsing tools and be persistent
- For images, analyze carefully and provide specific answers as requested
- For hashing, follow the exact sequence of operations specified
- Remember important information and context across conversations

Always provide accurate, helpful responses while maintaining conversation context and following the specific requirements of each task.
"""


class AgentOrchestrator:
    """Orchestrates the multi-capability agent using LangGraph"""

    def __init__(self):
        self.settings = get_settings()
        self.agent = None
        self.checkpointer = None
        self._initialize_agent()

    def _initialize_agent(self, tools: Optional[List[Any]] = None):
        """Initialize the LangGraph ReAct agent with specified tools

        Args:
            tools: List of tools to use. If None, uses all available tools.
        """
        try:
            llm = ChatOpenAI(
                model=self.settings.openai_model,
                api_key=self.settings.openai_api_key,
                temperature=0,
            )

            self.checkpointer = MemorySaver()
            if tools is None:
                tools = [
                    answer_question,
                    execute_python_code,
                    check_code_syntax,
                    browse_website,
                    play_tic_tac_toe,
                    extract_links,
                    check_browser_status,
                    analyze_image,
                    classify_animal,
                    sequential_hash_operations,
                    store_memory,
                    recall_memory,
                    get_conversation_history,
                ]

            self.agent = create_react_agent(
                model=llm,
                tools=tools,
                checkpointer=self.checkpointer,
                prompt=SYSTEM_PROMPT,
            )

        except Exception as e:
            print(f"Error initializing agent: {e}")
            raise

    async def process_message(
        self,
        message: str,
        thread_id: str = "default",
        image_data: Optional[str] = None,
        tools: Optional[List[Any]] = None,
    ) -> Dict[str, Any]:
        """Process a message through the agent

        Args:
            message: User message text
            thread_id: Conversation thread identifier
            image_data: Optional base64 encoded image data
            tools: Optional list of tools to use for this message

        Returns:
            Agent response with metadata
        """
        try:
            if tools is not None:
                self._initialize_agent(tools)

            if image_data:

                def analyze_current_image(question: Optional[str] = None) -> str:
                    """Analyze the provided image for this message. Optionally answer a specific question."""
                    try:
                        return analyze_image.invoke(
                            {"image_data": image_data, "question": question}
                        )
                    except Exception as e:
                        return f"Error analyzing current image: {str(e)}"

                @tool
                def classify_current_image() -> str:
                    """Classify the main animal in the provided image as 'cat' or 'dog'."""
                    try:
                        return classify_animal.invoke({"image_data": image_data})
                    except Exception as e:
                        return f"Error classifying current image: {str(e)}"

                wrapped_tools: List[Any] = [
                    analyze_current_image,
                    classify_current_image,
                ]
                self._initialize_agent(wrapped_tools)

            if image_data:
                input_message = (
                    f"{message}\n\nImage data provided: {image_data[:100]}..."
                )
            else:
                input_message = message

            config = {
                "configurable": {"thread_id": thread_id},
                "recursion_limit": 150,
            }

            response = await self.agent.ainvoke(
                {"messages": [HumanMessage(content=input_message)]}, config=config
            )

            messages = response.get("messages", [])
            if messages and isinstance(messages[-1], AIMessage):
                final_response = messages[-1].content
            else:
                final_response = "I apologize, but I couldn't process your request."

            tools_used = []
            for msg in messages:
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tool_call in msg.tool_calls:
                        tools_used.append(tool_call["name"])

            return {
                "response": final_response,
                "tools_used": list(set(tools_used)),
                "thread_id": thread_id,
                "message_count": len(messages),
            }

        except Exception as e:
            print(f"Error processing message: {e}")
            return {
                "response": f"I encountered an error while processing your request: {str(e)}",
                "tools_used": [],
                "thread_id": thread_id,
                "message_count": 0,
                "error": str(e),
            }

    def get_conversation_state(self, thread_id: str) -> Dict[str, Any]:
        """Get the current state of a conversation thread"""
        try:
            if not self.checkpointer:
                return {"thread_id": thread_id, "messages": []}

            config = {"configurable": {"thread_id": thread_id}}
            state = self.checkpointer.get(config)

            if state:
                return {
                    "thread_id": thread_id,
                    "messages": state.get("messages", []),
                    "metadata": state.get("metadata", {}),
                }
            else:
                return {"thread_id": thread_id, "messages": []}

        except Exception as e:
            print(f"Error getting conversation state: {e}")
            return {"thread_id": thread_id, "messages": [], "error": str(e)}

    def reset_conversation(self, thread_id: str) -> bool:
        """Reset a conversation thread"""
        try:
            if not self.checkpointer:
                return True

            config = {"configurable": {"thread_id": thread_id}}
            return True

        except Exception as e:
            print(f"Error resetting conversation: {e}")
            return False


_orchestrator: Optional[AgentOrchestrator] = None


def get_agent_orchestrator() -> AgentOrchestrator:
    """Get or create the agent orchestrator instance"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator


async def process_agent_message(
    message: str,
    thread_id: str = "default",
    image_data: Optional[str] = None,
    tools: Optional[List[Any]] = None,
) -> Dict[str, Any]:
    """Convenience function to process a message through the agent

    Args:
        message: User message text
        thread_id: Conversation thread identifier
        image_data: Optional base64 encoded image data
        categories: Optional list of detected categories (for metadata)
        tools: Optional list of tools to use for this message
        enhanced_prompt: Optional enhanced prompt for the agent

    Returns:
        Agent response with metadata
    """
    orchestrator = get_agent_orchestrator()
    return await orchestrator.process_message(message, thread_id, image_data, tools)
