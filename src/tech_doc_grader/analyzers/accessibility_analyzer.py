"""Accessibility analyzer using axe-core for WCAG compliance checking."""

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

from ..models import AccessibilityResult


class AccessibilityAnalyzer:
    """Analyzes accessibility using axe-core."""

    # axe-core CDN URL
    AXE_CDN = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.8.4/axe.min.js"

    async def analyze(self, url: str) -> AccessibilityResult:
        """Analyze accessibility for a live URL using axe-core."""
        result = AccessibilityResult()

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            context = await browser.new_context()
            page = await context.new_page()

            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)

                # Inject axe-core
                await page.add_script_tag(url=self.AXE_CDN)

                # Run axe analysis
                axe_results = await page.evaluate("""
                    async () => {
                        return await axe.run(document, {
                            runOnly: ['wcag2a', 'wcag2aa', 'best-practice'],
                        });
                    }
                """)

                # Process violations
                violations = axe_results.get("violations", [])
                result.violations = [
                    {
                        "id": v.get("id"),
                        "impact": v.get("impact"),
                        "description": v.get("description"),
                        "help": v.get("help"),
                        "helpUrl": v.get("helpUrl"),
                        "nodes_count": len(v.get("nodes", [])),
                    }
                    for v in violations
                ]

                # Process passes
                passes = axe_results.get("passes", [])
                result.passes = [p.get("id") for p in passes]

                # Count specific issues
                for violation in violations:
                    vid = violation.get("id", "")
                    node_count = len(violation.get("nodes", []))

                    if "color-contrast" in vid:
                        result.color_contrast_issues += node_count
                    elif "image-alt" in vid:
                        result.missing_alt_text += node_count
                    elif "label" in vid:
                        result.missing_labels += node_count

                # Determine WCAG level
                result.wcag_level = self._determine_wcag_level(violations)

            except Exception as e:
                result.violations = [{"error": str(e)}]

            finally:
                await browser.close()

        return result

    def analyze_html(self, html_content: str) -> AccessibilityResult:
        """Analyze accessibility from HTML content (basic checks without axe)."""
        from bs4 import BeautifulSoup

        result = AccessibilityResult()
        soup = BeautifulSoup(html_content, "lxml")

        # Check images for alt text
        images = soup.find_all("img")
        for img in images:
            if not img.get("alt") or not img.get("alt").strip():
                result.missing_alt_text += 1
                result.violations.append({
                    "id": "image-alt",
                    "impact": "critical",
                    "description": f"Image missing alt text: {img.get('src', 'unknown')[:50]}",
                })

        # Check form inputs for labels
        inputs = soup.find_all(["input", "select", "textarea"])
        for input_el in inputs:
            input_id = input_el.get("id")
            input_type = input_el.get("type", "text")

            if input_type in ["hidden", "submit", "button"]:
                continue

            # Check for associated label or aria-label
            has_label = False
            if input_id:
                label = soup.find("label", {"for": input_id})
                if label:
                    has_label = True

            if input_el.get("aria-label") or input_el.get("aria-labelledby"):
                has_label = True

            if not has_label:
                result.missing_labels += 1
                result.violations.append({
                    "id": "label",
                    "impact": "serious",
                    "description": f"Form input missing label: {input_el.name}",
                })

        # Check for skip link
        has_skip_link = False
        for link in soup.find_all("a"):
            href = link.get("href", "")
            text = link.get_text().lower()
            if href.startswith("#") and ("skip" in text or "main" in text):
                has_skip_link = True
                break

        # Check heading structure
        headings = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
        if headings:
            first_heading = headings[0]
            if first_heading.name != "h1":
                result.violations.append({
                    "id": "heading-order",
                    "impact": "moderate",
                    "description": f"First heading should be h1, found {first_heading.name}",
                })

        # Check for lang attribute on html
        html_tag = soup.find("html")
        if html_tag and not html_tag.get("lang"):
            result.violations.append({
                "id": "html-has-lang",
                "impact": "serious",
                "description": "HTML element missing lang attribute",
            })

        # Determine WCAG level based on findings
        result.wcag_level = self._determine_wcag_level(result.violations)

        # Add passes for things that are correct
        if result.missing_alt_text == 0 and images:
            result.passes.append("image-alt")
        if result.missing_labels == 0 and inputs:
            result.passes.append("label")
        if has_skip_link:
            result.passes.append("skip-link")

        return result

    def _determine_wcag_level(self, violations: list) -> str:
        """Determine the highest WCAG level met based on violations."""
        if not violations:
            return "AA"

        critical_count = sum(
            1 for v in violations if v.get("impact") == "critical"
        )
        serious_count = sum(
            1 for v in violations if v.get("impact") == "serious"
        )

        if critical_count > 0:
            return "below A"
        elif serious_count > 2:
            return "A"
        elif serious_count > 0:
            return "A"
        else:
            return "AA"


async def analyze_accessibility(url: str) -> AccessibilityResult:
    """Convenience function to analyze accessibility."""
    analyzer = AccessibilityAnalyzer()
    return await analyzer.analyze(url)


def analyze_accessibility_html(html_content: str) -> AccessibilityResult:
    """Convenience function to analyze accessibility from HTML."""
    analyzer = AccessibilityAnalyzer()
    return analyzer.analyze_html(html_content)
