"""URL fetcher using Playwright for live site analysis."""

import asyncio
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.async_api import async_playwright, Page, Browser

from ..models import FetchedContent, ScreenshotCapture


class URLFetcher:
    """Fetches student submissions from live URLs using Playwright."""

    DESKTOP_VIEWPORT = {"width": 1440, "height": 900}
    MOBILE_VIEWPORT = {"width": 400, "height": 800}

    def __init__(self, output_dir: Path | None = None):
        self.output_dir = output_dir or Path("./grading_output")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def fetch(self, url: str) -> FetchedContent:
        """Fetch content from a live URL."""
        errors: list[str] = []
        screenshots: list[ScreenshotCapture] = []

        async with async_playwright() as p:
            browser = await p.chromium.launch()

            try:
                # Fetch at desktop viewport
                html_content, css_content, desktop_screenshot = await self._fetch_at_viewport(
                    browser, url, self.DESKTOP_VIEWPORT, "desktop"
                )
                if desktop_screenshot:
                    screenshots.append(desktop_screenshot)

                # Fetch at mobile viewport for comparison
                _, _, mobile_screenshot = await self._fetch_at_viewport(
                    browser, url, self.MOBILE_VIEWPORT, "mobile"
                )
                if mobile_screenshot:
                    screenshots.append(mobile_screenshot)

                # Try to fetch case study
                case_study_html = await self._fetch_case_study(browser, url)

                # Extract GitHub URL if present
                github_url = self._extract_github_url(html_content)

            except Exception as e:
                errors.append(f"Error fetching URL: {str(e)}")
                html_content = ""
                css_content = ""
                case_study_html = None
                github_url = None

            finally:
                await browser.close()

        return FetchedContent(
            url=url,
            html_content=html_content,
            css_content=css_content,
            case_study_html=case_study_html,
            screenshots=screenshots,
            github_url=github_url,
            errors=errors,
        )

    async def _fetch_at_viewport(
        self,
        browser: Browser,
        url: str,
        viewport: dict,
        label: str,
    ) -> tuple[str, str, ScreenshotCapture | None]:
        """Fetch page content at a specific viewport size."""
        context = await browser.new_context(viewport=viewport)
        page = await context.new_page()

        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)

            # Get HTML content
            html_content = await page.content()

            # Get all CSS (inline and external)
            css_content = await self._extract_all_css(page)

            # Take screenshot
            screenshot_path = self.output_dir / f"screenshot_{label}.png"
            await page.screenshot(path=str(screenshot_path), full_page=True)

            screenshot = ScreenshotCapture(
                viewport_width=viewport["width"],
                viewport_height=viewport["height"],
                path=str(screenshot_path),
                label=label,
            )

            return html_content, css_content, screenshot

        except Exception as e:
            print(f"Error fetching at {label} viewport: {e}")
            return "", "", None

        finally:
            await context.close()

    async def _extract_all_css(self, page: Page) -> str:
        """Extract all CSS from a page (inline styles and external stylesheets)."""
        css_parts: list[str] = []

        # Get inline styles from <style> tags
        inline_styles = await page.evaluate("""
            () => {
                const styles = document.querySelectorAll('style');
                return Array.from(styles).map(s => s.textContent).join('\\n');
            }
        """)
        if inline_styles:
            css_parts.append(f"/* Inline Styles */\n{inline_styles}")

        # Get external stylesheets
        stylesheet_urls = await page.evaluate("""
            () => {
                const links = document.querySelectorAll('link[rel="stylesheet"]');
                return Array.from(links).map(l => l.href);
            }
        """)

        for stylesheet_url in stylesheet_urls:
            try:
                response = await page.request.get(stylesheet_url)
                if response.ok:
                    css_text = await response.text()
                    css_parts.append(f"/* From: {stylesheet_url} */\n{css_text}")
            except Exception:
                pass  # Skip failed stylesheet fetches

        return "\n\n".join(css_parts)

    async def _fetch_case_study(self, browser: Browser, base_url: str) -> str | None:
        """Try to fetch case-study.html from the same site."""
        # Try common case study paths
        possible_paths = [
            "case-study.html",
            "case-study",
            "casestudy.html",
            "case_study.html",
        ]

        parsed = urlparse(base_url)
        base = f"{parsed.scheme}://{parsed.netloc}"

        # If URL ends with index.html, use its directory
        if base_url.endswith("index.html"):
            base = base_url.rsplit("/", 1)[0]
        elif not base_url.endswith("/"):
            # Check if it's a file or directory
            path = parsed.path
            if "." in path.split("/")[-1]:
                base = urljoin(base_url, ".")
            else:
                base = base_url.rstrip("/")

        context = await browser.new_context()
        page = await context.new_page()

        try:
            for path in possible_paths:
                case_study_url = urljoin(base + "/", path)
                try:
                    response = await page.goto(case_study_url, timeout=10000)
                    if response and response.ok:
                        content = await page.content()
                        # Verify it's actually a case study page
                        if "case" in content.lower() or "reflection" in content.lower():
                            return content
                except Exception:
                    continue
        finally:
            await context.close()

        return None

    def _extract_github_url(self, html_content: str) -> str | None:
        """Extract GitHub repository URL from HTML content."""
        github_pattern = r'https?://github\.com/[\w\-]+/[\w\-]+'
        matches = re.findall(github_pattern, html_content)
        return matches[0] if matches else None


async def fetch_url(url: str, output_dir: Path | None = None) -> FetchedContent:
    """Convenience function to fetch a URL."""
    fetcher = URLFetcher(output_dir)
    return await fetcher.fetch(url)
