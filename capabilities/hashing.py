"""
Hashing Operations Capability
"""

import hashlib
from typing import List
from langchain_core.tools import tool


@tool
def sequential_hash_operations(input_string: str, operations: List[str]) -> str:
    """Perform sequence of hash operations where each hash output is piped to the next.

    Args:
        input_string: Initial string to hash
        operations: List of hash algorithm names to apply sequentially

    Returns:
        Final hash result after all operations
    """
    try:
        if not operations:
            return "Error: No hash operations specified"

        current_value = input_string

        for i, algorithm in enumerate(operations):
            algorithm = algorithm.lower().strip()

            if algorithm == "sha256":
                hash_func = hashlib.sha256()
            elif algorithm == "sha512":
                hash_func = hashlib.sha512()
            elif algorithm == "md5":
                hash_func = hashlib.md5()
            elif algorithm == "sha1":
                hash_func = hashlib.sha1()
            elif algorithm == "sha224":
                hash_func = hashlib.sha224()
            elif algorithm == "sha384":
                hash_func = hashlib.sha384()
            elif algorithm == "blake2b":
                hash_func = hashlib.blake2b()
            elif algorithm == "blake2s":
                hash_func = hashlib.blake2s()
            else:
                try:
                    hash_func = hashlib.new(algorithm)
                except ValueError:
                    return (
                        f"Error at step {i+1}: Unsupported hash algorithm '{algorithm}'"
                    )

            hash_func.update(current_value.encode("utf-8"))
            current_value = hash_func.hexdigest()

        return current_value

    except Exception as e:
        return f"Error in sequential hash operations: {str(e)}"
