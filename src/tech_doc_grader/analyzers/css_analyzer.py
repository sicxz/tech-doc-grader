"""CSS analyzer for layout, responsive design, and styling checks."""

import re
from ..models import CSSAnalysisResult


class CSSAnalyzer:
    """Analyzes CSS for Flexbox, media queries, positioning, and styling."""

    # Patterns for CSS analysis
    FLEXBOX_PATTERN = re.compile(r"display\s*:\s*flex", re.IGNORECASE)
    GRID_PATTERN = re.compile(r"display\s*:\s*grid", re.IGNORECASE)
    MEDIA_QUERY_PATTERN = re.compile(r"@media[^{]+\{", re.IGNORECASE)
    BREAKPOINT_PATTERN = re.compile(
        r"@media[^{]*(?:max-width|min-width)\s*:\s*(\d+)(?:px)?", re.IGNORECASE
    )
    POSITION_ABSOLUTE_PATTERN = re.compile(r"position\s*:\s*absolute", re.IGNORECASE)
    POSITION_FIXED_PATTERN = re.compile(r"position\s*:\s*fixed", re.IGNORECASE)
    POSITION_STICKY_PATTERN = re.compile(r"position\s*:\s*sticky", re.IGNORECASE)
    CSS_VARIABLE_PATTERN = re.compile(r"--[\w-]+\s*:", re.IGNORECASE)
    CSS_VAR_USAGE_PATTERN = re.compile(r"var\(--[\w-]+\)", re.IGNORECASE)
    GOOGLE_FONTS_PATTERN = re.compile(
        r"@import[^;]*fonts\.googleapis\.com|fonts\.googleapis\.com", re.IGNORECASE
    )
    FONT_FAMILY_PATTERN = re.compile(
        r"font-family\s*:[^;]+", re.IGNORECASE
    )

    def analyze(self, css_content: str, html_content: str = "") -> CSSAnalysisResult:
        """Analyze CSS content and return results."""
        result = CSSAnalysisResult()
        issues: list[str] = []

        # Check for Flexbox usage
        flexbox_matches = self.FLEXBOX_PATTERN.findall(css_content)
        result.uses_flexbox = len(flexbox_matches) > 0
        result.flexbox_count = len(flexbox_matches)

        if not result.uses_flexbox:
            issues.append("No Flexbox (display: flex) found in CSS")

        # Check for Grid usage
        result.uses_grid = bool(self.GRID_PATTERN.search(css_content))

        # Check for media queries
        media_queries = self.MEDIA_QUERY_PATTERN.findall(css_content)
        result.has_media_queries = len(media_queries) > 0

        if not result.has_media_queries:
            issues.append("No media queries found in CSS")

        # Extract breakpoints
        breakpoints = self.BREAKPOINT_PATTERN.findall(css_content)
        result.media_query_breakpoints = list(set(breakpoints))

        # Check for 640px breakpoint (or close to it: 600-680px)
        for bp in breakpoints:
            bp_val = int(bp)
            if 600 <= bp_val <= 680:
                result.has_640px_breakpoint = True
                break

        if not result.has_640px_breakpoint and result.has_media_queries:
            issues.append(
                f"Media query breakpoint should be ~640px. Found: {breakpoints}"
            )

        # Check for position: absolute (decorative elements)
        # Count absolute positions, but try to identify truly decorative ones
        decorative_count = self._count_decorative_elements(css_content, html_content)
        result.position_absolute_count = decorative_count

        if result.position_absolute_count < 5:
            issues.append(
                f"Found {result.position_absolute_count} decorative elements with position: absolute, need 5+"
            )

        # Check for sticky/fixed navigation
        has_sticky = bool(self.POSITION_STICKY_PATTERN.search(css_content))
        has_fixed = bool(self.POSITION_FIXED_PATTERN.search(css_content))
        result.has_sticky_nav = has_sticky or has_fixed

        # Check for CSS variables
        css_var_definitions = self.CSS_VARIABLE_PATTERN.findall(css_content)
        css_var_usages = self.CSS_VAR_USAGE_PATTERN.findall(css_content)
        result.uses_css_variables = len(css_var_definitions) > 0 or len(css_var_usages) > 0
        result.css_variable_count = len(css_var_definitions)

        # Check for Google Fonts
        result.has_google_fonts = bool(self.GOOGLE_FONTS_PATTERN.search(css_content))

        # Also check HTML for Google Fonts link
        if not result.has_google_fonts and html_content:
            result.has_google_fonts = "fonts.googleapis.com" in html_content

        # Extract font families
        if result.has_google_fonts:
            result.google_fonts = self._extract_google_fonts(css_content, html_content)

        result.raw_issues = issues
        return result

    def _count_decorative_elements(self, css_content: str, html_content: str) -> int:
        """Count truly decorative elements using position: absolute.

        Decorative elements are typically:
        - Images or icons positioned for visual decoration
        - Divs/spans with background images or colors for visual flair
        - Elements in sections (not in nav, header modals, etc.)

        Non-decorative uses of position: absolute (excluded):
        - Navigation elements (dropdowns, hamburger menus)
        - Modals/overlays
        - Tooltips
        - Close buttons
        """
        # First, get all CSS rules with position: absolute
        # Match selector { ... position: absolute ... }
        rule_pattern = re.compile(
            r'([^{]+)\{([^}]*position\s*:\s*absolute[^}]*)\}',
            re.IGNORECASE | re.DOTALL
        )

        decorative_count = 0
        nav_related_keywords = ['nav', 'menu', 'dropdown', 'modal', 'overlay', 'tooltip', 'popup', 'close', 'toggle', 'hamburger', 'sidebar']
        decorative_keywords = ['decor', 'icon', 'shape', 'circle', 'blob', 'accent', 'ornament', 'flourish', 'graphic', 'illustration', 'art']

        matches = rule_pattern.findall(css_content)

        for selector, styles in matches:
            selector_lower = selector.lower().strip()

            # Skip nav-related selectors
            is_nav_related = any(kw in selector_lower for kw in nav_related_keywords)
            if is_nav_related:
                continue

            # Count if it appears to be decorative
            is_likely_decorative = (
                any(kw in selector_lower for kw in decorative_keywords) or
                'img' in selector_lower or
                '::before' in selector_lower or
                '::after' in selector_lower or
                'section' in selector_lower  # Elements positioned within sections
            )

            if is_likely_decorative:
                decorative_count += 1
            else:
                # If not clearly decorative or nav-related, count it as potentially decorative
                # but only if it has styling that suggests decoration (background, size, etc.)
                has_decorative_styling = any(prop in styles.lower() for prop in [
                    'background', 'width', 'height', 'border-radius', 'transform', 'opacity'
                ])
                if has_decorative_styling:
                    decorative_count += 1

        # Also check HTML for absolutely positioned images in sections
        # Look for images in section elements with inline absolute positioning
        if html_content:
            section_img_pattern = re.compile(
                r'<section[^>]*>.*?<img[^>]*style=["\'][^"\']*position\s*:\s*absolute[^"\']*["\'][^>]*>',
                re.IGNORECASE | re.DOTALL
            )
            section_imgs = section_img_pattern.findall(html_content)
            # Add unique section images not already counted
            decorative_count += len(section_imgs)

        return decorative_count

    def _extract_google_fonts(self, css_content: str, html_content: str) -> list[str]:
        """Extract Google Font family names."""
        fonts: set[str] = set()

        # Look for font names in Google Fonts URL
        font_url_pattern = re.compile(
            r"fonts\.googleapis\.com/css2?\?family=([^&\"'\s>]+)", re.IGNORECASE
        )

        for match in font_url_pattern.findall(css_content + html_content):
            # Parse font names from URL (e.g., "Roboto:wght@400;700" or "Open+Sans")
            font_names = match.split("|")
            for font in font_names:
                # Remove weight/style specifications
                name = font.split(":")[0].replace("+", " ")
                fonts.add(name)

        return list(fonts)

    def analyze_responsive_css(self, css_content: str) -> dict:
        """Analyze CSS for responsive design patterns."""
        result = {
            "media_queries": [],
            "mobile_styles": {},
            "desktop_styles": {},
        }

        # Parse media queries and their contents
        # This is a simplified parser - for full CSS parsing, use tinycss2
        media_blocks = re.findall(
            r"@media\s*([^{]+)\s*\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}",
            css_content,
            re.DOTALL,
        )

        for condition, content in media_blocks:
            query_info = {
                "condition": condition.strip(),
                "has_nav_changes": "nav" in content.lower(),
                "hides_elements": "display: none" in content.lower() or "display:none" in content.lower(),
                "changes_flex_direction": "flex-direction" in content.lower(),
                "stacks_content": "column" in content.lower(),
            }
            result["media_queries"].append(query_info)

        return result


def analyze_css(css_content: str, html_content: str = "") -> CSSAnalysisResult:
    """Convenience function to analyze CSS."""
    analyzer = CSSAnalyzer()
    return analyzer.analyze(css_content, html_content)
