"""HTML analyzer for semantic structure and accessibility checks."""

import re
from bs4 import BeautifulSoup, Tag

from ..models import HTMLAnalysisResult


class HTMLAnalyzer:
    """Analyzes HTML content for semantic structure and accessibility."""

    REQUIRED_SECTIONS = 5
    HEADING_ORDER = ["h1", "h2", "h3", "h4", "h5", "h6"]

    def analyze(self, html_content: str) -> HTMLAnalysisResult:
        """Analyze HTML content and return results."""
        soup = BeautifulSoup(html_content, "lxml")
        result = HTMLAnalysisResult()
        issues: list[str] = []

        # Check for main structural elements
        result.has_main = soup.find("main") is not None
        result.has_nav = soup.find("nav") is not None
        result.has_header = soup.find("header") is not None
        result.has_footer = soup.find("footer") is not None

        if not result.has_main:
            issues.append("Missing <main> element")
        if not result.has_nav:
            issues.append("Missing <nav> element")

        # Analyze sections
        sections = soup.find_all("section")
        result.section_count = len(sections)

        if result.section_count < self.REQUIRED_SECTIONS:
            issues.append(
                f"Found {result.section_count} sections, need at least {self.REQUIRED_SECTIONS}"
            )

        # Check sections for IDs and headers
        sections_with_ids = 0
        sections_with_h2 = 0

        for section in sections:
            if section.get("id"):
                sections_with_ids += 1
            if section.find("h2"):
                sections_with_h2 += 1

        result.sections_with_ids = sections_with_ids
        result.sections_with_h2 = sections_with_h2

        if sections_with_ids < result.section_count:
            issues.append(
                f"{result.section_count - sections_with_ids} sections missing ID attributes"
            )

        # Check for code elements
        code_elements = soup.find_all(["code", "pre"])
        result.has_code_elements = len(code_elements) > 0
        result.code_element_count = len(code_elements)

        # Check for lists
        lists = soup.find_all(["ul", "ol"])
        result.has_lists = len(lists) > 0
        result.list_count = len(lists)

        # Analyze images and alt text
        images = soup.find_all("img")
        result.images_total = len(images)
        images_with_alt = sum(
            1 for img in images if img.get("alt") and img.get("alt").strip()
        )
        result.images_with_alt = images_with_alt

        if result.images_total > 0 and images_with_alt < result.images_total:
            missing = result.images_total - images_with_alt
            issues.append(f"{missing} images missing alt text")

        # Check heading hierarchy
        heading_issues = self._check_heading_hierarchy(soup)
        result.heading_hierarchy_valid = len(heading_issues) == 0
        result.heading_issues = heading_issues

        if heading_issues:
            issues.extend(heading_issues)

        # Analyze navigation links
        nav = soup.find("nav")
        if nav:
            nav_links = nav.find_all("a")
            result.nav_links_count = len(nav_links)

            # Check if links point to valid IDs
            working_links = 0
            for link in nav_links:
                href = link.get("href", "")
                if href.startswith("#"):
                    target_id = href[1:]
                    if soup.find(id=target_id):
                        working_links += 1
                else:
                    # External or page links count as working
                    working_links += 1

            result.nav_links_working = working_links

        result.raw_issues = issues
        return result

    def _check_heading_hierarchy(self, soup: BeautifulSoup) -> list[str]:
        """Check that headings follow proper hierarchy (no skipped levels)."""
        issues: list[str] = []

        # Get all headings in document order
        headings = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])

        if not headings:
            return issues

        # Check for multiple h1 tags
        h1_count = len(soup.find_all("h1"))
        if h1_count > 1:
            issues.append(f"Found {h1_count} <h1> elements (should have only one)")

        # Check for skipped levels
        prev_level = 0
        for heading in headings:
            current_level = int(heading.name[1])

            # First heading should ideally be h1, but h2 is acceptable
            if prev_level == 0:
                if current_level > 2:
                    issues.append(f"First heading is <h{current_level}>, should start with <h1> or <h2>")
            else:
                # Can't skip more than one level going down
                if current_level > prev_level + 1:
                    issues.append(
                        f"Skipped heading level: <h{prev_level}> to <h{current_level}>"
                    )

            prev_level = current_level

        return issues

    def analyze_case_study(self, html_content: str) -> dict:
        """Analyze case study HTML for required elements."""
        soup = BeautifulSoup(html_content, "lxml")

        result = {
            "exists": True,
            "has_back_link": False,
            "section_count": 0,
            "sections": [],
            "total_word_count": 0,
        }

        # Check for back link
        links = soup.find_all("a")
        for link in links:
            href = link.get("href", "").lower()
            text = link.get_text().lower()
            if "index" in href or "back" in text or "guide" in text:
                result["has_back_link"] = True
                break

        # Find sections (could be <section> tags or headings)
        sections = soup.find_all("section")
        if not sections:
            # Fall back to counting h2 elements
            sections = soup.find_all("h2")

        result["section_count"] = len(sections)

        # Analyze each section for content
        headings = soup.find_all(["h2", "h3"])
        for heading in headings:
            section_data = {
                "title": heading.get_text().strip(),
                "word_count": 0,
            }

            # Get text content after this heading until next heading
            content_parts: list[str] = []
            for sibling in heading.find_next_siblings():
                if isinstance(sibling, Tag):
                    if sibling.name in ["h2", "h3", "section"]:
                        break
                    content_parts.append(sibling.get_text())

            section_text = " ".join(content_parts)
            word_count = len(section_text.split())
            section_data["word_count"] = word_count
            result["total_word_count"] += word_count
            result["sections"].append(section_data)

        return result


def analyze_html(html_content: str) -> HTMLAnalysisResult:
    """Convenience function to analyze HTML."""
    analyzer = HTMLAnalyzer()
    return analyzer.analyze(html_content)
