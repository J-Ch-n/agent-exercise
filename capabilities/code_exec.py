import subprocess
import tempfile
import os
import signal
import sys
import time
import io
import logging
import re
import textwrap
from typing import List
from langchain_core.tools import tool
from app.config import get_settings

logger = logging.getLogger(__name__)

_PY_SESSION = {}


def extract_code(text: str) -> str:
    m = re.search(r"```(?:python)?\s*([\s\S]*?)```", text)
    code = m.group(1) if m else text

    for q in ("'''", '"""', "'", '"'):
        s = code.strip()
        if s.startswith(q) and s.endswith(q):
            code = s[len(q) : -len(q)]
            break

    return textwrap.dedent(code).strip()


def run_python(code_text: str):
    code = extract_code(code_text)
    compiled = compile(code, "<user>", "exec")
    exec(compiled, _PY_SESSION, _PY_SESSION)
    return _PY_SESSION.get("result")


def reset_python_session():
    """Reset the Python session to clear all variables and functions"""
    global _PY_SESSION
    _PY_SESSION.clear()
    logger.info("Python session reset - all variables and functions cleared")


def _is_import_allowed(line: str, allowed_imports: List[str]) -> bool:
    line = line.strip()

    if not line.startswith(("import ", "from ")):
        return True

    if line.startswith("import "):
        module = line.split()[1].split(".")[0]
    elif line.startswith("from "):
        module = line.split()[1].split(".")[0]
    else:
        return True

    return module in allowed_imports


def _validate_code(code: str, allowed_imports: List[str]) -> None:
    lines = code.split("\n")

    for line_num, line in enumerate(lines, 1):
        line = line.strip()

        if line.startswith(("import ", "from ")) and not _is_import_allowed(
            line, allowed_imports
        ):
            raise CodeExecutionError(f"Line {line_num}: Import not allowed: {line}")

        dangerous_patterns = [
            "exec(",
            "eval(",
            "__import__",
            "open(",
            "file(",
            "input(",
            "raw_input(",
            "compile(",
            "globals(",
            "locals(",
            "vars(",
            "dir(",
            "help(",
            "exit(",
            "quit(",
            "reload(",
            "memoryview(",
            "buffer(",
        ]

        for pattern in dangerous_patterns:
            if pattern in line.lower():
                raise CodeExecutionError(
                    f"Line {line_num}: Dangerous function not allowed: {pattern}"
                )


@tool
def execute_python_code(code: str) -> str:
    """Execute Python code with persistent state."""
    settings = get_settings()

    try:
        logger.info(f"Executing Python code:\n{code}")

        _validate_code(code, settings.allowed_imports)

        start_time = time.time()

        # Capture stdout
        old_stdout = sys.stdout
        stdout_capture = io.StringIO()
        sys.stdout = stdout_capture

        try:
            result = run_python(code)
            stdout_output = stdout_capture.getvalue()
        finally:
            sys.stdout = old_stdout

        execution_time = time.time() - start_time

        # Combine stdout output and result variable
        output_parts = []
        if stdout_output.strip():
            output_parts.append(stdout_output.strip())
        if result is not None:
            output_parts.append(str(result))

        final_output = "\n".join(output_parts) if output_parts else "No output"

        logger.info(f"Code execution completed in {execution_time:.3f}s")
        logger.info(f"Execution result: {final_output}")

        return f"{final_output}\n[Execution time: {execution_time:.3f}s]"

    except Exception as e:
        logger.error(f"Execution error: {str(e)}")
        return f"Execution error: {str(e)}"


@tool
def quick_execute(code: str) -> str:
    """Quickly execute simple Python code without validation."""
    try:
        logger.info(f"Quick executing Python code:\n{code}")

        if any(
            keyword in code.lower()
            for keyword in ["import", "exec", "eval", "open", "file", "input"]
        ):
            logger.warning("Quick execution blocked due to restricted keywords")
            return "Quick execution not allowed for code with imports or I/O operations. Use execute_python_code instead."

        start_time = time.time()

        # Capture stdout
        old_stdout = sys.stdout
        stdout_capture = io.StringIO()
        sys.stdout = stdout_capture

        try:
            result = run_python(code)
            stdout_output = stdout_capture.getvalue()
        finally:
            sys.stdout = old_stdout

        execution_time = time.time() - start_time

        # Combine stdout output and result variable
        output_parts = []
        if stdout_output.strip():
            output_parts.append(stdout_output.strip())
        if result is not None:
            output_parts.append(str(result))

        final_output = "\n".join(output_parts) if output_parts else "No output"

        logger.info(f"Quick execution completed in {execution_time:.3f}s")
        logger.info(f"Quick execution result: {final_output}")

        return f"{final_output}\n[Execution time: {execution_time:.3f}s]"

    except Exception as e:
        logger.error(f"Quick execution error: {str(e)}")
        return f"Quick execution error: {str(e)}"


@tool
def check_code_syntax(code: str) -> str:
    """Check Python code syntax without executing it."""
    try:
        logger.info(f"Checking syntax for code:\n{code}")

        compile(code, "<string>", "exec")

        logger.info("Syntax check passed")
        return "Syntax is valid"
    except SyntaxError as e:
        logger.error(f"Syntax error: {e.msg} at line {e.lineno}")
        return f"Syntax error: {e.msg} at line {e.lineno}"
    except Exception as e:
        logger.error(f"Error checking syntax: {str(e)}")
        return f"Error checking syntax: {str(e)}"


@tool
def reset_code_environment() -> str:
    """Reset the Python code execution environment to clear all variables and functions."""
    try:
        reset_python_session()
        return "Code execution environment reset successfully. All variables and functions have been cleared."
    except Exception as e:
        logger.error(f"Error resetting code environment: {str(e)}")
        return f"Error resetting code environment: {str(e)}"
