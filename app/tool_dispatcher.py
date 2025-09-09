"""
Intelligent Tool Dispatcher for Message Routing
"""

import re
import base64
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum

from capabilities.qa import answer_question
from capabilities.code_exec import (
    execute_python_code,
    check_code_syntax,
    quick_execute,
    reset_code_environment,
)
from capabilities.browsing import (
    browse_website,
    play_tic_tac_toe,
    extract_links,
    check_browser_status,
)
from capabilities.image_understanding import analyze_image, classify_animal
from capabilities.hashing import sequential_hash_operations
from capabilities.memory import store_memory, recall_memory, get_conversation_history


class ToolCategory(Enum):
    """Categories of available tools"""

    QA_MATH = "qa_math"
    CODE_EXECUTION = "code_execution"
    WEB_BROWSING = "web_browsing"
    IMAGE_ANALYSIS = "image_analysis"
    HASHING = "hashing"
    MEMORY = "memory"
    GENERAL = "general"


class ToolDispatcher:
    """Intelligent dispatcher that routes messages to appropriate tools"""

    def __init__(self):
        self.tool_patterns = {
            ToolCategory.QA_MATH: [
                r"\b(what|how|why|when|where|who|explain|describe|calculate|compute|solve)\b",
                r"\b(math|mathematical|equation|formula|calculation|problem)\b",
                r"\b(question|answer|help|assist)\b",
                r"\b(digits?|numbers?|numeric|arithmetic)\b",
                r"\b(plus|minus|times|divided|add|subtract|multiply|divide)\b",
                r"\b(sum|total|average|mean|median|mode)\b",
            ],
            ToolCategory.CODE_EXECUTION: [
                r"\b(code|program|script|python|function|class|variable)\b",
                r"\b(execute|run|debug|compile|syntax)\b",
                r"\b(algorithm|data structure|array|list|dictionary)\b",
                r"\b(loop|iteration|recursion|optimization)\b",
                r"\b(import|module|library|package)\b",
                r"\b(print|output|result|return)\b",
            ],
            ToolCategory.WEB_BROWSING: [
                r"\b(website|web|url|browse|navigate|visit)\b",
                r"\b(http|https|www\.|\.com|\.org|\.net)\b",
                r"\b(link|extract|scrape|download)\b",
                r"\b(game|play|tic.?tac.?toe|tic.?tac.?toe)\b",
                r"\b(screenshot|page|content|html)\b",
                r"\b(search|find|look up|google)\b",
            ],
            ToolCategory.IMAGE_ANALYSIS: [
                r"\b(image|picture|photo|screenshot|visual)\b",
                r"\b(analyze|describe|classify|identify|recognize)\b",
                r"\b(cat|dog|animal|object|scene)\b",
                r"\b(text|ocr|extract|read|transcribe)\b",
                r"\b(color|shape|size|position)\b",
                r"\b(base64|encoded|image data)\b",
            ],
            ToolCategory.HASHING: [
                r"\b(hash|hash(ing)?|md5|sha1|sha256|sha512)\b",
                r"\b(encrypt|encryption|cryptographic|crypto)\b",
                r"\b(verify|compare|check|validate)\b",
                r"\b(algorithm|sequential|chain|digest)\b",
                r"\b(hex|hexadecimal|base64)\b",
                r"\b(blake2|sha224|sha384)\b",
            ],
            ToolCategory.MEMORY: [
                r"\b(remember|recall|store|save|memory)\b",
                r"\b(conversation|history|previous|earlier)\b",
                r"\b(context|contextual|continuation)\b",
                r"\b(forget|delete|clear|remove)\b",
                r"\b(search|find|look for|retrieve)\b",
                r"\b(thread|session|chat)\b",
            ],
        }

    def analyze_message(
        self, message: str, has_image: bool = False
    ) -> List[ToolCategory]:
        """Analyze message content to determine which tools are needed

        Args:
            message: User message text
            has_image: Whether the message contains image data

        Returns:
            List of tool categories that should be used
        """
        message_lower = message.lower()
        detected_categories = []

        if has_image:
            detected_categories.append(ToolCategory.IMAGE_ANALYSIS)

        for category, patterns in self.tool_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower, re.IGNORECASE):
                    if category not in detected_categories:
                        detected_categories.append(category)
                    break

        if not detected_categories:
            detected_categories.append(ToolCategory.GENERAL)

        return detected_categories

    def get_tools_for_categories(self, categories: List[ToolCategory]) -> List[Any]:
        """Get the actual tool functions for the given categories

        Args:
            categories: List of tool categories

        Returns:
            List of tool functions
        """
        tools = []

        for category in categories:
            if category == ToolCategory.QA_MATH:
                tools.append(answer_question)
            elif category == ToolCategory.CODE_EXECUTION:
                tools.extend(
                    [
                        execute_python_code,
                        check_code_syntax,
                        quick_execute,
                        reset_code_environment,
                    ]
                )
            elif category == ToolCategory.WEB_BROWSING:
                tools.extend(
                    [
                        browse_website,
                        play_tic_tac_toe,
                        extract_links,
                        check_browser_status,
                    ]
                )
            elif category == ToolCategory.IMAGE_ANALYSIS:
                tools.extend([analyze_image, classify_animal])
            elif category == ToolCategory.HASHING:
                tools.extend([sequential_hash_operations])
            elif category == ToolCategory.MEMORY:
                tools.extend([store_memory, recall_memory, get_conversation_history])
            elif category == ToolCategory.GENERAL:
                tools.append(answer_question)

        return tools

    def create_enhanced_prompt(
        self, message: str, categories: List[ToolCategory], has_image: bool = False
    ) -> str:
        """Create an enhanced prompt based on detected tool categories

        Args:
            message: Original user message
            categories: Detected tool categories
            has_image: Whether image data is present

        Returns:
            Enhanced prompt for the agent
        """
        base_prompt = f"User message: {message}\n\n"

        if has_image:
            base_prompt += "Note: This message contains image data. Use image analysis tools to process it.\n\n"

        if ToolCategory.QA_MATH in categories:
            base_prompt += "This appears to be a question or mathematical problem. Use the answer_question tool.\n"

        if ToolCategory.CODE_EXECUTION in categories:
            base_prompt += (
                "This involves code or programming. Use code execution tools.\n"
            )

        if ToolCategory.WEB_BROWSING in categories:
            base_prompt += (
                "This involves web browsing or online content. Use browsing tools.\n"
            )

        if ToolCategory.IMAGE_ANALYSIS in categories:
            base_prompt += (
                "This involves image analysis. Use image understanding tools.\n"
            )

        if ToolCategory.HASHING in categories:
            base_prompt += "This involves hashing or cryptographic operations. Use hashing tools.\n"

        if ToolCategory.MEMORY in categories:
            base_prompt += (
                "This involves memory operations. Use memory management tools.\n"
            )

        return base_prompt

    def extract_urls(self, message: str) -> List[str]:
        """Extract URLs from the message

        Args:
            message: User message text

        Returns:
            List of URLs found in the message
        """
        url_pattern = r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        return re.findall(url_pattern, message)

    def extract_code_blocks(self, message: str) -> List[str]:
        """Extract code blocks from the message

        Args:
            message: User message text

        Returns:
            List of code blocks found in the message
        """
        code_patterns = [
            r"```(?:python|py)?\n(.*?)\n```",  # Markdown code blocks
            r"```(?:python|py)?\n(.*?)(?=\n```|$)",  # Code blocks without closing
            r"^    .*$",  # Indented lines (4 spaces)
            r"^\t.*$",  # Tab-indented lines
        ]

        code_blocks = []
        for pattern in code_patterns:
            matches = re.findall(pattern, message, re.MULTILINE | re.DOTALL)
            code_blocks.extend(matches)

        return [block.strip() for block in code_blocks if block.strip()]

    def extract_hash_values(self, message: str) -> List[str]:
        """Extract potential hash values from the message

        Args:
            message: User message text

        Returns:
            List of potential hash values
        """
        hash_patterns = [
            r"\b[a-fA-F0-9]{32}\b",  # MD5
            r"\b[a-fA-F0-9]{40}\b",  # SHA1
            r"\b[a-fA-F0-9]{56}\b",  # SHA224
            r"\b[a-fA-F0-9]{64}\b",  # SHA256
            r"\b[a-fA-F0-9]{96}\b",  # SHA384
            r"\b[a-fA-F0-9]{128}\b",  # SHA512
        ]

        hashes = []
        for pattern in hash_patterns:
            matches = re.findall(pattern, message)
            hashes.extend(matches)

        return hashes

    def should_use_memory(self, message: str) -> bool:
        """Determine if memory tools should be used

        Args:
            message: User message text

        Returns:
            True if memory tools should be used
        """
        memory_indicators = [
            r"\b(remember|recall|store|save|memory)\b",
            r"\b(conversation|history|previous|earlier)\b",
            r"\b(context|contextual|continuation)\b",
            r"\b(what did|what was|earlier|before)\b",
            r"\b(thread|session|chat)\b",
        ]

        message_lower = message.lower()
        for pattern in memory_indicators:
            if re.search(pattern, message_lower):
                return True

        return False

    def get_dispatch_metadata(
        self, message: str, categories: List[ToolCategory], has_image: bool = False
    ) -> Dict[str, Any]:
        """Get metadata about the dispatch decision

        Args:
            message: User message text
            categories: Detected tool categories
            has_image: Whether image data is present

        Returns:
            Dictionary with dispatch metadata
        """
        return {
            "detected_categories": [cat.value for cat in categories],
            "has_image": has_image,
            "urls_found": self.extract_urls(message),
            "code_blocks_found": len(self.extract_code_blocks(message)),
            "hash_values_found": len(self.extract_hash_values(message)),
            "should_use_memory": self.should_use_memory(message),
            "message_length": len(message),
            "word_count": len(message.split()),
        }


_dispatcher: Optional[ToolDispatcher] = None


def get_tool_dispatcher() -> ToolDispatcher:
    """Get or create the tool dispatcher instance"""
    global _dispatcher
    if _dispatcher is None:
        _dispatcher = ToolDispatcher()
    return _dispatcher


def analyze_and_dispatch(
    message: str, has_image: bool = False
) -> Tuple[List[ToolCategory], List[Any], str, Dict[str, Any]]:
    """Analyze message and return dispatch information

    Args:
        message: User message text
        has_image: Whether the message contains image data

    Returns:
        Tuple of (categories, tools, enhanced_prompt, metadata)
    """
    dispatcher = get_tool_dispatcher()

    categories = dispatcher.analyze_message(message, has_image)

    tools = dispatcher.get_tools_for_categories(categories)

    enhanced_prompt = dispatcher.create_enhanced_prompt(message, categories, has_image)

    metadata = dispatcher.get_dispatch_metadata(message, categories, has_image)

    return categories, tools, enhanced_prompt, metadata
