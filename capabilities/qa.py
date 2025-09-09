"""
Q&A and Mathematical Calculation Capability
"""

import re
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from app.config import get_settings


@tool
def answer_question(question: str) -> str:
    """Answer general questions and perform mathematical calculations.

    Args:
        question: The question to answer

    Returns:
        The answer, with digits only for math problems requesting numeric answers
    """
    settings = get_settings()

    try:
        llm = ChatOpenAI(
            model=settings.openai_model, api_key=settings.openai_api_key, temperature=0
        )

        is_digit_request = "(answer with digits)" in question.lower()

        if is_digit_request:
            prompt = f"""
            {question}
            
            Provide only the numerical answer as digits, no explanation or additional text.
            """
        else:
            prompt = question

        response = llm.invoke([HumanMessage(content=prompt)])
        answer = response.content.strip()

        if is_digit_request:
            digits = re.findall(r"\d+", answer)
            if digits:
                answer = digits[0]
            else:
                numbers = re.findall(r"\b\d+\b", answer)
                if numbers:
                    answer = numbers[0]

        return answer

    except Exception as e:
        return f"Error answering question: {str(e)}"
