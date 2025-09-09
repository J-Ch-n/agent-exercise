"""
Web Browsing Capability using Playwright and requests
"""

import asyncio
import re
import time
import logging
import platform
import subprocess
from typing import Optional, Dict, Any
from urllib.parse import urljoin
import base64

import requests
from selectolax.parser import HTMLParser
from playwright.async_api import async_playwright, Page, Browser, Playwright
from langchain_core.tools import tool

from app.config import get_settings

logger = logging.getLogger(__name__)


class BrowsingSession:
    """Manages browsing session state"""

    def __init__(self):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright: Optional[Playwright] = None
        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )
        self._initialization_attempts = 0
        self._max_retries = 3

    def _log_system_info(self):
        """Log system information for debugging"""
        try:
            system_info = {
                "platform": platform.platform(),
                "python_version": platform.python_version(),
                "architecture": platform.architecture(),
                "machine": platform.machine(),
                "processor": platform.processor(),
            }
            logger.info(f"System information: {system_info}")
        except Exception as e:
            logger.warning(f"Could not gather system info: {e}")

    def _check_playwright_installation(self) -> bool:
        """Check if Playwright is properly installed"""
        try:
            result = subprocess.run(
                ["python", "-m", "playwright", "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                logger.info(f"Playwright version: {result.stdout.strip()}")
                return True
            else:
                logger.error(f"Playwright check failed: {result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            logger.error("Playwright version check timed out")
            return False
        except FileNotFoundError:
            logger.error("Playwright not found in PATH")
            return False
        except Exception as e:
            logger.error(f"Error checking Playwright installation: {e}")
            return False

    def _check_browser_installation(self) -> bool:
        """Check if Chromium browser is installed"""
        try:
            result = subprocess.run(
                ["python", "-m", "playwright", "install", "--dry-run", "chromium"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                logger.info("Chromium browser is properly installed")
                return True
            else:
                logger.error(f"Chromium browser check failed: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Error checking browser installation: {e}")
            return False

    async def init_playwright(self):
        """Initialize Playwright browser with comprehensive error handling"""
        if self.playwright and self.browser and self.page:
            try:
                await self.page.evaluate(
                    "() => document.title"
                )  # Simple test to check if page is responsive
                logger.info("Playwright already initialized, reusing session")
                return
            except Exception as e:
                logger.warning(
                    f"Existing session is not responsive, reinitializing: {e}"
                )
                await self._cleanup_on_error()

        self._initialization_attempts += 1
        logger.info(
            f"Initializing Playwright (attempt {self._initialization_attempts}/{self._max_retries})"
        )

        try:
            self._log_system_info()

            # Check Playwright installation
            if not self._check_playwright_installation():
                raise RuntimeError(
                    "Playwright is not properly installed. Please run: python -m playwright install chromium"
                )

            # Check browser installation
            if not self._check_browser_installation():
                raise RuntimeError(
                    "Chromium browser is not installed. Please run: python -m playwright install chromium"
                )

            # Initialize Playwright
            logger.info("Starting Playwright...")
            self.playwright = await async_playwright().start()
            logger.info("Playwright started successfully")

            # Launch browser with detailed options
            logger.info("Launching Chromium browser...")
            browser_options = {
                "headless": True,
                "args": [
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-web-security",
                    "--disable-features=VizDisplayCompositor",
                ],
            }

            self.browser = await self.playwright.chromium.launch(**browser_options)
            logger.info("Chromium browser launched successfully")

            # Create new page
            logger.info("Creating new page...")
            self.page = await self.browser.new_page()
            logger.info("New page created successfully")

            # Set viewport and user agent
            await self.page.set_viewport_size({"width": 1280, "height": 720})
            await self.page.set_extra_http_headers(
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                }
            )
            logger.info("Page configured successfully")

        except Exception as e:
            error_type = type(e).__name__
            error_msg = str(e)

            logger.error(
                f"Playwright initialization failed (attempt {self._initialization_attempts}): {error_type}: {error_msg}"
            )

            # Clean up on failure
            await self._cleanup_on_error()

            # Provide specific error messages based on error type
            if "not properly installed" in error_msg:
                raise RuntimeError(
                    "Playwright installation issue. Please run: python -m playwright install chromium"
                )
            elif "not installed" in error_msg:
                raise RuntimeError(
                    "Browser installation issue. Please run: python -m playwright install chromium"
                )
            elif "timeout" in error_msg.lower():
                raise RuntimeError(
                    f"Browser initialization timeout. This may be due to system resource constraints. Error: {error_msg}"
                )
            elif "permission" in error_msg.lower():
                raise RuntimeError(
                    f"Permission denied during browser initialization. Please check file permissions. Error: {error_msg}"
                )
            elif "ENOENT" in error_msg or "not found" in error_msg.lower():
                raise RuntimeError(
                    f"Required browser files not found. Please reinstall Playwright browsers. Error: {error_msg}"
                )
            else:
                raise RuntimeError(
                    f"Browser initialization failed: {error_type}: {error_msg}"
                )

    async def _cleanup_on_error(self):
        """Clean up resources when initialization fails"""
        try:
            if self.page:
                try:
                    await self.page.close()
                except Exception:
                    pass  # Ignore errors when closing page
                self.page = None
            if self.browser:
                try:
                    await self.browser.close()
                except Exception:
                    pass  # Ignore errors when closing browser
                self.browser = None
            if self.playwright:
                try:
                    await self.playwright.stop()
                except Exception:
                    pass  # Ignore errors when stopping playwright
                self.playwright = None
            logger.info("Cleaned up resources after initialization error")
        except Exception as cleanup_error:
            logger.warning(f"Error during cleanup: {cleanup_error}")

    async def reset_session(self):
        """Reset the browser session completely"""
        logger.info("Resetting browser session...")
        await self._cleanup_on_error()
        self._initialization_attempts = 0
        logger.info("Browser session reset completed")

    async def close(self):
        """Close browser and cleanup with error handling"""
        logger.info("Closing browser session...")
        try:
            if self.page:
                await self.page.close()
                logger.info("Page closed successfully")
            if self.browser:
                await self.browser.close()
                logger.info("Browser closed successfully")
            if self.playwright:
                await self.playwright.stop()
                logger.info("Playwright stopped successfully")
            self._session.close()
            logger.info("Session cleanup completed")
        except Exception as e:
            logger.error(f"Error during session cleanup: {e}")
        finally:
            self.page = None
            self.browser = None
            self.playwright = None


# Global session instance
_browsing_session: Optional[BrowsingSession] = None


async def get_browsing_session() -> BrowsingSession:
    """Get or create browsing session"""
    global _browsing_session
    if _browsing_session is None:
        _browsing_session = BrowsingSession()
    return _browsing_session


def check_browser_health() -> Dict[str, Any]:
    """Check browser health and return diagnostic information"""
    health_info = {
        "playwright_installed": False,
        "browser_installed": False,
        "system_info": {},
        "errors": [],
    }

    try:
        # Check system information
        health_info["system_info"] = {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "architecture": platform.architecture(),
            "machine": platform.machine(),
        }

        # Check Playwright installation
        try:
            result = subprocess.run(
                ["python", "-m", "playwright", "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                health_info["playwright_installed"] = True
                health_info["playwright_version"] = result.stdout.strip()
            else:
                health_info["errors"].append(
                    f"Playwright check failed: {result.stderr}"
                )
        except Exception as e:
            health_info["errors"].append(f"Playwright installation check failed: {e}")

        # Check browser installation
        try:
            result = subprocess.run(
                ["python", "-m", "playwright", "install", "--dry-run", "chromium"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                health_info["browser_installed"] = True
            else:
                health_info["errors"].append(f"Browser check failed: {result.stderr}")
        except Exception as e:
            health_info["errors"].append(f"Browser installation check failed: {e}")

    except Exception as e:
        health_info["errors"].append(f"Health check failed: {e}")

    return health_info


def _extract_text_content(html: str) -> str:
    """Extract clean text content from HTML"""
    parser = HTMLParser(html)

    # Remove script and style elements
    for element in parser.css("script, style"):
        element.decompose()

    # Get text content
    text = parser.text()

    # Clean up whitespace
    lines = [line.strip() for line in text.split("\n")]
    lines = [line for line in lines if line]

    return "\n".join(lines)


def validate_secret_number(secret: str) -> Dict[str, Any]:
    """Validate the secret number format"""
    try:
        # Check if it's exactly 14 digits
        if not secret.isdigit():
            return {"is_valid": False, "error": "Secret contains non-digit characters"}

        if len(secret) != 14:
            return {
                "is_valid": False,
                "error": f"Secret length is {len(secret)}, expected 14",
            }

        # Additional validation could be added here (e.g., date format, checksum, etc.)
        return {"is_valid": True, "error": None}

    except Exception as e:
        return {"is_valid": False, "error": f"Validation error: {str(e)}"}


def _simple_fetch(url: str) -> str:
    """Simple HTTP fetch for static content"""
    settings = get_settings()

    try:
        response = requests.get(url, timeout=settings.browser_timeout)
        response.raise_for_status()

        # Check content size
        if len(response.content) > settings.max_page_size:
            return f"Page too large (>{settings.max_page_size} bytes)"

        return _extract_text_content(response.text)

    except requests.RequestException as e:
        return f"Error fetching page: {str(e)}"


@tool
def check_browser_status() -> str:
    """Check browser environment status and return diagnostic information.

    Returns:
        Browser health status and diagnostic information
    """
    health_info = check_browser_health()

    if health_info["errors"]:
        error_summary = "\n".join(health_info["errors"])
        return f"Browser environment issues detected:\n{error_summary}\n\nSystem info: {health_info['system_info']}"

    status = "Browser environment is healthy"
    if health_info["playwright_installed"]:
        status += f"\n- Playwright version: {health_info.get('playwright_version', 'Unknown')}"
    if health_info["browser_installed"]:
        status += "\n- Chromium browser: Installed"

    status += f"\n- System: {health_info['system_info']['platform']}"
    status += f"\n- Python: {health_info['system_info']['python_version']}"

    return status


@tool
def browse_website(url: str, action: str = "read") -> str:
    """Browse a website and perform actions.

    Args:
        url: Website URL to visit
        action: Action to perform (read, click, fill_form, etc.)

    Returns:
        Page content or action result
    """

    # Check browser health first
    health_info = check_browser_health()
    if health_info["errors"]:
        error_summary = "\n".join(health_info["errors"])
        return f"Browser environment is not ready. Issues detected:\n{error_summary}\n\nPlease run: python -m playwright install chromium"

    # For simple read operations, try simple fetch first
    if action == "read":
        try:
            return _simple_fetch(url)
        except Exception:
            # Fall back to Playwright for complex sites
            pass

    # Use Playwright for complex interactions
    return asyncio.run(_browse_with_playwright(url, action))


async def _browse_with_playwright(url: str, action: str) -> str:
    """Browse using Playwright for complex interactions with retry logic"""
    settings = get_settings()
    session = await get_browsing_session()
    max_retries = 3
    retry_delay = 1

    for attempt in range(max_retries):
        try:
            logger.info(
                f"Starting browser operation (attempt {attempt + 1}/{max_retries})"
            )
            logger.info(f"URL: {url}, Action: {action}")

            # Initialize Playwright with retry
            await session.init_playwright()

            # Navigate to the page with detailed logging
            logger.info(f"Navigating to {url}...")
            await session.page.goto(url, timeout=settings.browser_timeout * 1000)
            logger.info("Page navigation completed")

            # Wait for page to load
            logger.info("Waiting for page to load...")
            await session.page.wait_for_load_state("networkidle", timeout=5000)
            logger.info("Page load completed")

            # Perform the requested action
            if action == "read":
                logger.info("Extracting page content...")
                content = await session.page.content()
                extracted_text = _extract_text_content(content)
                logger.info(
                    f"Content extracted successfully ({len(extracted_text)} characters)"
                )
                return extracted_text

            elif action == "screenshot":
                logger.info("Taking screenshot...")
                screenshot = await session.page.screenshot()
                screenshot_b64 = base64.b64encode(screenshot).decode()
                logger.info(
                    f"Screenshot taken successfully ({len(screenshot_b64)} characters)"
                )
                return screenshot_b64

            else:
                logger.warning(f"Unsupported action: {action}")
                return f"Action '{action}' not implemented"

        except Exception as e:
            error_type = type(e).__name__
            error_msg = str(e)

            logger.error(
                f"Browser operation failed (attempt {attempt + 1}/{max_retries}): {error_type}: {error_msg}"
            )

            # Check if this is a connection error that requires session reset
            if any(
                keyword in error_msg.lower()
                for keyword in ["closed", "disconnected", "transport", "handler"]
            ):
                logger.warning("Connection error detected, resetting browser session")
                await session.reset_session()

            # If this is the last attempt, return detailed error
            if attempt == max_retries - 1:
                if "timeout" in error_msg.lower():
                    return f"Browser timeout error: The page took too long to load. This may be due to network issues or the page being slow. Error: {error_msg}"
                elif "navigation" in error_msg.lower():
                    return f"Navigation error: Could not navigate to the URL. Please check if the URL is valid and accessible. Error: {error_msg}"
                elif "permission" in error_msg.lower():
                    return f"Permission error: Browser does not have permission to access the page. Error: {error_msg}"
                elif "not found" in error_msg.lower() or "ENOENT" in error_msg:
                    return f"Resource not found: Required browser resources are missing. Please reinstall Playwright browsers. Error: {error_msg}"
                elif "closed" in error_msg.lower() or "transport" in error_msg.lower():
                    return f"Browser connection error: The browser session was closed unexpectedly. This may be due to system resource constraints or network issues. Error: {error_msg}"
                else:
                    return f"Browser error: {error_type}: {error_msg}"

            # Wait before retry with exponential backoff
            logger.info(f"Retrying in {retry_delay} seconds...")
            await asyncio.sleep(retry_delay)
            retry_delay *= 2  # Exponential backoff


@tool
def play_tic_tac_toe(url: str) -> str:
    """Play Tic-Tac-Toe game until winning.

    Args:
        url: Game URL

    Returns:
        Win confirmation and secret number
    """
    # Check browser health first
    health_info = check_browser_health()
    if health_info["errors"]:
        error_summary = "\n".join(health_info["errors"])
        return f"Browser environment is not ready for game play. Issues detected:\n{error_summary}\n\nPlease run: python -m playwright install chromium"

    return asyncio.run(_play_tic_tac_toe_async(url))


async def _play_tic_tac_toe_async(url: str) -> str:
    """Async implementation of Tic-Tac-Toe game playing with enhanced error handling"""
    settings = get_settings()
    session = await get_browsing_session()
    max_retries = 3
    retry_delay = 1

    for attempt in range(max_retries):
        try:
            logger.info(
                f"Starting Tic-Tac-Toe game (attempt {attempt + 1}/{max_retries})"
            )
            logger.info(f"Game URL: {url}")

            # Initialize Playwright with retry
            await session.init_playwright()

            # Navigate to the game with detailed logging
            logger.info("Navigating to game page...")
            await session.page.goto(url, timeout=settings.browser_timeout * 1000)
            logger.info("Game page navigation completed")

            # Wait for page to load
            logger.info("Waiting for game to load...")
            await session.page.wait_for_load_state("networkidle", timeout=5000)
            logger.info("Game page load completed")

            # Take a screenshot for debugging
            try:
                screenshot = await session.page.screenshot()
                logger.info(f"Game page screenshot taken ({len(screenshot)} bytes)")
            except Exception as e:
                logger.warning(f"Could not take screenshot: {e}")

            # Game state tracking
            moves_made = 0
            max_moves = 9

            logger.info("Starting game play...")

            while moves_made < max_moves:
                try:
                    logger.info(f"Move {moves_made + 1}/{max_moves}")

                    # Check if game is won
                    page_content = await session.page.content()
                    logger.info(f"Checking win condition in page content...")

                    # Debug: Look for any text containing "win" or "secret"
                    win_debug = re.search(
                        r".{0,50}(win|secret).{0,50}", page_content, re.IGNORECASE
                    )
                    if win_debug:
                        logger.info(
                            f"Debug - Found win/secret text: {win_debug.group()}"
                        )

                    # Look for the specific win message pattern
                    win_patterns = [
                        r"🎉\s*You win!\s*Here's your secret:",  # Full congratulations message
                    ]

                    game_won = False
                    for pattern in win_patterns:
                        if re.search(pattern, page_content, re.IGNORECASE):
                            logger.info(
                                f"Win condition detected with pattern: {pattern}"
                            )
                            game_won = True
                            break

                    if game_won:
                        logger.info("Game won condition detected!")
                        # Extract the secret number with multiple patterns
                        secret_patterns = [
                            r"🎉\s*You win!\s*Here\'s your secret:\s*(\d{14})\s*🎉",
                        ]

                        secret_found = None
                        for pattern in secret_patterns:
                            secret_match = re.search(
                                pattern, page_content, re.IGNORECASE
                            )
                            if secret_match:
                                secret_found = (
                                    secret_match.group(1)
                                    if secret_match.groups()
                                    else secret_match.group()
                                )
                                logger.info(
                                    f"Secret number found with pattern '{pattern}': {secret_found}"
                                )
                                break

                        if secret_found:
                            # Validate the secret number format
                            validation = validate_secret_number(secret_found)
                            if validation["is_valid"]:
                                logger.info(
                                    f"Valid secret number found: {secret_found}"
                                )
                                return secret_found  # Return just the number as expected by test
                            else:
                                logger.warning(
                                    f"Secret found but validation failed: {secret_found} - {validation['error']}"
                                )
                        else:
                            logger.warning("Game won but secret number not found")
                            # Log more context around potential secret locations
                            secret_context = re.search(
                                r".{0,100}secret.{0,100}", page_content, re.IGNORECASE
                            )
                            if secret_context:
                                logger.info(
                                    f"Page content around 'secret': {secret_context.group()}"
                                )
                            else:
                                logger.info("No 'secret' text found in page content")
                            return "Game won but secret number not found"

                    # Try to find available moves
                    logger.info("Looking for clickable cells...")
                    cells = await session.page.query_selector_all(
                        "[data-cell], .cell, td, button"
                    )
                    logger.info(f"Found {len(cells)} cells with primary selectors")

                    if not cells:
                        # Try alternative selectors
                        logger.info("Trying alternative selectors...")
                        cells = await session.page.query_selector_all(
                            "div[onclick], span[onclick]"
                        )
                        logger.info(
                            f"Found {len(cells)} cells with alternative selectors"
                        )

                    if not cells:
                        logger.warning("No clickable cells found")
                        # Try to get page content for debugging
                        try:
                            content = await session.page.content()
                            logger.info(f"Page content length: {len(content)}")
                            # Log first 1000 characters for debugging
                            logger.info(f"Page content preview: {content[:1000]}")

                            # Also check for any text that might indicate game state
                            if (
                                "tic" in content.lower()
                                or "tac" in content.lower()
                                or "toe" in content.lower()
                            ):
                                logger.info("Tic-tac-toe related text found in page")
                            if (
                                "win" in content.lower()
                                or "lose" in content.lower()
                                or "draw" in content.lower()
                            ):
                                logger.info("Game state text found in page")
                        except Exception as e:
                            logger.warning(f"Could not get page content: {e}")
                        break

                    # Try clicking on an empty cell
                    clicked = False
                    for i, cell in enumerate(
                        cells[:9]
                    ):  # Limit to 9 cells for tic-tac-toe
                        try:
                            # Check if cell is empty/clickable
                            text = await cell.inner_text()
                            logger.info(
                                f"Cell {i}: text='{text}', empty={not text.strip()}"
                            )

                            if not text.strip() or text.strip() in ["", " ", "_"]:
                                logger.info(f"Clicking cell {i}")
                                await cell.click()
                                clicked = True
                                moves_made += 1
                                await session.page.wait_for_timeout(
                                    1000
                                )  # Wait for game update
                                logger.info(f"Cell {i} clicked successfully")
                                break
                        except Exception as cell_error:
                            logger.warning(f"Error clicking cell {i}: {cell_error}")
                            continue

                    if not clicked:
                        logger.warning(
                            "No empty cells found, trying alternative approach..."
                        )
                        # Try alternative approach - click any available element
                        try:
                            await session.page.click("css=div:nth-child(1)")
                            moves_made += 1
                            await session.page.wait_for_timeout(1000)
                            logger.info("Alternative click successful")
                        except Exception as alt_error:
                            logger.warning(f"Alternative click failed: {alt_error}")
                            break

                except Exception as move_error:
                    logger.error(f"Error during move {moves_made + 1}: {move_error}")
                    break

            # Final check for win condition
            logger.info("Checking final game state...")
            final_content = await session.page.content()

            # Check for win patterns in final content
            win_patterns = [
                r"🎉\s*You win!\s*Here's your secret:",  # Full congratulations message
                r"🎉\s*you win!\s*here's your secret:",  # lowercase version
                r"You won!",  # Game status message
                r"you won!",  # lowercase version
                r"You win!",  # Alternative
                r"you win!",  # lowercase alternative
                r"congratulations",  # General congratulations
                r"winner",  # General winner text
                r"game won",  # General game won text
            ]

            final_win_detected = False
            for pattern in win_patterns:
                if re.search(pattern, final_content, re.IGNORECASE):
                    logger.info(f"Final win condition detected with pattern: {pattern}")
                    final_win_detected = True
                    break

            if final_win_detected:
                # Extract the secret number with multiple patterns
                secret_patterns = [
                    r"🎉\s*You win!\s*Here\'s your secret:\s*(\d{14})\s*🎉",  # "🎉 You win! Here's your secret: 12345678901234 🎉"
                    r"🎉\s*you win!\s*here\'s your secret:\s*(\d{14})\s*🎉",  # lowercase version
                    r"You win!\s*Here\'s your secret:\s*(\d{14})",  # without emojis
                    r"you win!\s*here\'s your secret:\s*(\d{14})",  # lowercase without emojis
                    r"Here\'s your secret:\s*(\d{14})",  # just the secret part
                    r"here\'s your secret:\s*(\d{14})",  # lowercase
                    r"secret:\s*(\d{14})",  # simple pattern
                    r"your secret:\s*(\d{14})",  # another simple pattern
                    r"\b(\d{14})\b",  # any 14-digit number
                    r"(\d{14})",  # any 14-digit number (fallback)
                ]

                secret_found = None
                for pattern in secret_patterns:
                    secret_match = re.search(pattern, final_content, re.IGNORECASE)
                    if secret_match:
                        secret_found = (
                            secret_match.group(1)
                            if secret_match.groups()
                            else secret_match.group()
                        )
                        logger.info(
                            f"Final secret number found with pattern '{pattern}': {secret_found}"
                        )
                        break

                if secret_found:
                    # Validate the secret number format
                    logger.info(f"Final valid secret number found: {secret_found}")
                    return secret_found
                else:
                    logger.warning(
                        "Game won but secret number not found in final check"
                    )
                    # Log more context around potential secret locations
                    secret_context = re.search(
                        r".{0,100}secret.{0,100}", final_content, re.IGNORECASE
                    )
                    if secret_context:
                        logger.info(
                            f"Final page content around 'secret': {secret_context.group()}"
                        )
                    else:
                        logger.info("No 'secret' text found in final page content")
                    return "Game won but secret number not found"

            logger.warning("Game completed but no win condition detected")
            return "Game completed but no win condition detected"

        except Exception as e:
            error_type = type(e).__name__
            error_msg = str(e)

            logger.error(
                f"Tic-Tac-Toe game failed (attempt {attempt + 1}/{max_retries}): {error_type}: {error_msg}"
            )

            # Check if this is a connection error that requires session reset
            if any(
                keyword in error_msg.lower()
                for keyword in ["closed", "disconnected", "transport", "handler"]
            ):
                logger.warning(
                    "Connection error detected during game, resetting browser session"
                )
                await session.reset_session()

            # If this is the last attempt, return detailed error
            if attempt == max_retries - 1:
                if "timeout" in error_msg.lower():
                    return f"Game timeout error: The game page took too long to load. This may be due to network issues or the page being slow. Error: {error_msg}"
                elif "navigation" in error_msg.lower():
                    return f"Game navigation error: Could not navigate to the game URL. Please check if the URL is valid and accessible. Error: {error_msg}"
                elif "permission" in error_msg.lower():
                    return f"Game permission error: Browser does not have permission to access the game page. Error: {error_msg}"
                elif "not found" in error_msg.lower() or "ENOENT" in error_msg:
                    return f"Game resource error: Required browser resources are missing. Please reinstall Playwright browsers. Error: {error_msg}"
                elif "closed" in error_msg.lower() or "transport" in error_msg.lower():
                    return f"Game connection error: The browser session was closed unexpectedly during game play. This may be due to system resource constraints or network issues. Error: {error_msg}"
                else:
                    return f"Game error: {error_type}: {error_msg}"

            # Wait before retry with exponential backoff
            logger.info(f"Retrying game in {retry_delay} seconds...")
            await asyncio.sleep(retry_delay)
            retry_delay *= 2  # Exponential backoff


@tool
def extract_links(url: str) -> str:
    """Extract all links from a webpage.

    Args:
        url: Website URL to extract links from

    Returns:
        List of links found on the page
    """
    try:
        content = _simple_fetch(url)
        parser = HTMLParser(content)

        links = []
        for link in parser.css("a[href]"):
            href = link.attributes.get("href", "")
            text = link.text().strip()
            full_url = urljoin(url, href)
            links.append(f"{text}: {full_url}")

        return "\n".join(links[:20])

    except Exception as e:
        return f"Error extracting links: {str(e)}"
