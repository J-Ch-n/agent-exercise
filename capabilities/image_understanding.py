"""
Image Understanding Capability using OpenAI Vision API
"""

import base64
from typing import Optional
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from app.config import get_settings


def _validate_base64_image(image_data: str) -> bool:
    """Validate base64 image data"""
    try:
        decoded = base64.b64decode(image_data)

        image_signatures = [
            b"\xFF\xD8\xFF",  # JPEG
            b"\x89PNG\r\n\x1a\n",  # PNG
            b"GIF87a",  # GIF87a
            b"GIF89a",  # GIF89a
            b"RIFF",  # WebP (starts with RIFF)
        ]

        for signature in image_signatures:
            if decoded.startswith(signature):
                return True

        if decoded.startswith(b"RIFF") and b"WEBP" in decoded[:20]:
            return True

        return False

    except Exception:
        return False


@tool
def analyze_image(image_data: str, question: Optional[str] = None) -> str:
    """Analyze an image and answer questions about it.

    Args:
        image_data: Base64 encoded image data
        question: Specific question about the image (optional)

    Returns:
        Image analysis result
    """
    settings = get_settings()

    try:
        if not _validate_base64_image(image_data):
            return "Error: Invalid image data. Please provide a valid base64 encoded image."

        llm = ChatOpenAI(
            model=settings.openai_vision_model,
            api_key=settings.openai_api_key,
            temperature=0,
        )

        if question:
            prompt = f"Please analyze this image and answer the following question: {question}"
        else:
            prompt = "Please analyze this image and describe what you see."

        message = HumanMessage(
            content=[
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{image_data}"},
                },
            ]
        )

        response = llm.invoke([message])
        return response.content.strip()

    except Exception as e:
        return f"Error analyzing image: {str(e)}"


@tool
def classify_animal(image_data: str) -> str:
    """Classify if the animal in the image is a cat or dog.

    Args:
        image_data: Base64 encoded image data

    Returns:
        'cat' or 'dog' classification
    """
    try:
        result = analyze_image(
            image_data,
            "What animal is in this image? Please answer with just 'cat' or 'dog'.",
        )

        result_lower = result.lower().strip()

        if "cat" in result_lower and "dog" not in result_lower:
            return "cat"
        elif "dog" in result_lower and "cat" not in result_lower:
            return "dog"
        elif "cat" in result_lower:
            return "cat"
        elif "dog" in result_lower:
            return "dog"
        else:
            return f"Could not classify animal: {result}"

    except Exception as e:
        return f"Error classifying animal: {str(e)}"
