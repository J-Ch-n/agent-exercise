#!/usr/bin/env python3.11
import os
import sys
import subprocess
from dotenv import load_dotenv


def check_python_version():
    if sys.version_info < (3, 11):
        print("Python 3.11+ required")
        sys.exit(1)


def check_environment():
    load_dotenv()

    required_env = ["OPENAI_API_KEY"]
    missing = []

    for env_var in required_env:
        if not os.getenv(env_var):
            missing.append(env_var)

    if missing:
        print(f"Missing: {', '.join(missing)}")
        sys.exit(1)


def install_dependencies():
    print("Installing dependencies...")
    try:
        subprocess.run(
            ["python3.11", "-m", "pip", "install", "-r", "requirements.txt"],
            check=True,
            capture_output=True,
        )
        print("Dependencies installed")
    except subprocess.CalledProcessError as e:
        print(f"Failed to install dependencies: {e}")
        sys.exit(1)


def install_playwright():
    print("Installing Playwright...")
    try:
        subprocess.run(
            ["python3.11", "-m", "playwright", "install", "chromium"],
            check=True,
            capture_output=True,
        )
        print("Playwright installed")
    except subprocess.CalledProcessError as e:
        print(f"Failed to install Playwright: {e}")
        print("Run: python -m playwright install chromium")


def start_agent():
    print("Starting agent...")
    print("http://localhost:8000")

    try:
        subprocess.run(["python3.11", "-m", "app.main"])
    except KeyboardInterrupt:
        print("Agent stopped")


def main():
    check_python_version()
    check_environment()

    if "--install" in sys.argv:
        install_dependencies()
        install_playwright()

    start_agent()


if __name__ == "__main__":
    main()
