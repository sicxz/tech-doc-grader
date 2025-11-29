"""AI-powered analyzer using Claude for qualitative feedback."""

import os
from pathlib import Path

from anthropic import Anthropic

from ..models import AIAnalysisResult, HTMLAnalysisResult, CSSAnalysisResult


class AIAnalyzer:
    """Uses Claude to provide qualitative analysis and feedback."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Anthropic API key required. Set ANTHROPIC_API_KEY environment variable."
            )
        self.client = Anthropic(api_key=self.api_key)

    def analyze(
        self,
        html_content: str,
        css_content: str,
        case_study_html: str | None,
        html_results: HTMLAnalysisResult,
        css_results: CSSAnalysisResult,
    ) -> AIAnalysisResult:
        """Perform AI-powered analysis of the submission."""
        result = AIAnalysisResult()

        # Analyze code quality
        result.code_quality_feedback = self._analyze_code_quality(
            html_content, css_content
        )

        # Analyze case study reflections
        if case_study_html:
            result.reflection_depth_feedback = self._analyze_reflections(case_study_html)

        # Generate overall feedback
        result.overall_feedback = self._generate_overall_feedback(
            html_results, css_results, html_content, css_content
        )

        # Extract strengths and improvements
        strengths, improvements = self._extract_strengths_and_improvements(
            html_results, css_results
        )
        result.strengths = strengths
        result.areas_for_improvement = improvements

        # Assess designer-coder balance
        result.designer_coder_balance = self._assess_designer_coder_balance(
            html_content, css_content, html_results, css_results
        )

        return result

    def _analyze_code_quality(self, html_content: str, css_content: str) -> str:
        """Analyze overall code quality and organization."""
        # Truncate content to avoid token limits
        html_sample = html_content[:8000] if len(html_content) > 8000 else html_content
        css_sample = css_content[:6000] if len(css_content) > 6000 else css_content

        prompt = f"""Analyze this student's HTML and CSS code for a technical documentation website project.
Focus on:
1. Code organization and readability
2. Semantic HTML usage
3. CSS organization (comments, logical grouping, naming conventions)
4. Potential improvements

Be constructive and educational in your feedback. This is for an introductory web development course.

HTML:
```html
{html_sample}
```

CSS:
```css
{css_sample}
```

Provide a concise assessment (2-3 paragraphs) suitable for instructor feedback."""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def _analyze_reflections(self, case_study_html: str) -> str:
        """Analyze the depth and quality of case study reflections."""
        # Truncate if needed
        case_study_sample = (
            case_study_html[:10000]
            if len(case_study_html) > 10000
            else case_study_html
        )

        prompt = f"""Analyze this student's case study reflections for a web development project.

The case study should address these 5 prompts:
1. Design Decisions: What design choices did you make and why?
2. Technical Challenges: What was difficult to code? How did you solve it?
3. Responsive Strategy: How did you adapt your design for mobile?
4. Learning Moments: What did you learn about Flexbox or CSS positioning?
5. Future Improvements: What would you add or change with more time?

Evaluate:
- Are all 5 sections present?
- Is there thoughtful analysis (not just surface-level responses)?
- Does the student demonstrate understanding of their technical decisions?
- Is there evidence of genuine reflection on the learning process?

Case Study HTML:
```html
{case_study_sample}
```

Provide a brief assessment (1-2 paragraphs) with specific feedback on reflection depth."""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def _generate_overall_feedback(
        self,
        html_results: HTMLAnalysisResult,
        css_results: CSSAnalysisResult,
        html_content: str,
        css_content: str,
    ) -> str:
        """Generate overall feedback summary."""
        # Create a summary of findings
        findings = []

        if html_results.has_main and html_results.has_nav:
            findings.append("Good semantic HTML structure with proper main and nav elements")
        else:
            findings.append("Missing some semantic HTML elements")

        if html_results.section_count >= 5:
            findings.append(f"Contains {html_results.section_count} content sections")
        else:
            findings.append(f"Only {html_results.section_count} sections (need 5+)")

        if css_results.uses_flexbox:
            findings.append("Uses Flexbox for layout")
        else:
            findings.append("Missing Flexbox layout")

        if css_results.has_media_queries:
            findings.append("Implements responsive design with media queries")
        else:
            findings.append("Missing responsive media queries")

        if css_results.position_absolute_count >= 5:
            findings.append(f"Has {css_results.position_absolute_count} decorative elements")
        else:
            findings.append(f"Only {css_results.position_absolute_count} decorative elements (need 5+)")

        prompt = f"""Based on these findings from a student's technical documentation website project,
write a brief (2-3 sentences) overall assessment that:
- Acknowledges what they did well
- Identifies the most important area for improvement
- Maintains an encouraging, educational tone

Findings:
{chr(10).join('- ' + f for f in findings)}

Keep the response concise and suitable for Canvas feedback."""

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def _extract_strengths_and_improvements(
        self,
        html_results: HTMLAnalysisResult,
        css_results: CSSAnalysisResult,
    ) -> tuple[list[str], list[str]]:
        """Extract strengths and areas for improvement from results."""
        strengths: list[str] = []
        improvements: list[str] = []

        # HTML strengths/improvements
        if html_results.has_main:
            strengths.append("Uses semantic <main> element")
        else:
            improvements.append("Add <main> element for primary content")

        if html_results.has_nav:
            strengths.append("Proper navigation structure")
        else:
            improvements.append("Add <nav> element for navigation")

        if html_results.section_count >= 5:
            strengths.append(f"Well-organized with {html_results.section_count} sections")
        else:
            improvements.append(f"Add more sections (have {html_results.section_count}, need 5+)")

        if html_results.sections_with_ids == html_results.section_count and html_results.section_count > 0:
            strengths.append("All sections have ID attributes for navigation")
        elif html_results.section_count > 0:
            improvements.append("Add ID attributes to all sections for navigation links")

        if html_results.images_with_alt == html_results.images_total and html_results.images_total > 0:
            strengths.append("All images have alt text")
        elif html_results.images_total > 0:
            missing = html_results.images_total - html_results.images_with_alt
            improvements.append(f"Add alt text to {missing} images")

        if html_results.heading_hierarchy_valid:
            strengths.append("Proper heading hierarchy")
        else:
            improvements.append("Fix heading hierarchy (don't skip levels)")

        # CSS strengths/improvements
        if css_results.uses_flexbox:
            strengths.append("Uses Flexbox for layout")
        else:
            improvements.append("Implement Flexbox for page layout")

        if css_results.has_media_queries and css_results.has_640px_breakpoint:
            strengths.append("Responsive design with proper breakpoint")
        elif css_results.has_media_queries:
            improvements.append("Add media query at 640px breakpoint")
        else:
            improvements.append("Add media queries for responsive design")

        if css_results.position_absolute_count >= 5:
            strengths.append("Good use of positioned decorative elements")
        else:
            improvements.append(
                f"Add more decorative elements with position: absolute ({css_results.position_absolute_count}/5)"
            )

        if css_results.uses_css_variables:
            strengths.append("Uses CSS custom properties for maintainability")
        else:
            improvements.append("Consider using CSS variables for colors/values")

        if css_results.has_google_fonts:
            strengths.append("Custom typography with Google Fonts")
        else:
            improvements.append("Implement Google Fonts as designed")

        return strengths, improvements

    def _assess_designer_coder_balance(
        self,
        html_content: str,
        css_content: str,
        html_results: HTMLAnalysisResult,
        css_results: CSSAnalysisResult,
    ) -> str:
        """Assess the balance between design thinking and code quality."""
        design_score = 0
        code_score = 0

        # Design indicators
        if css_results.has_google_fonts:
            design_score += 2
        if css_results.uses_css_variables:
            design_score += 1
        if css_results.position_absolute_count >= 5:
            design_score += 2
        if css_results.has_media_queries:
            design_score += 2

        # Code indicators
        if html_results.has_main and html_results.has_nav:
            code_score += 2
        if html_results.section_count >= 5:
            code_score += 1
        if html_results.heading_hierarchy_valid:
            code_score += 2
        if css_results.uses_flexbox:
            code_score += 2

        # Determine balance
        total = design_score + code_score
        if total == 0:
            return "Needs significant improvement in both design and code foundations."

        design_pct = design_score / total
        code_pct = code_score / total

        if 0.4 <= design_pct <= 0.6:
            return "Good balance between design thinking and technical implementation."
        elif design_pct > 0.6:
            return "Strong design focus. Consider strengthening semantic HTML structure."
        else:
            return "Strong technical foundation. Consider enhancing visual design elements."


def analyze_with_ai(
    html_content: str,
    css_content: str,
    case_study_html: str | None,
    html_results: HTMLAnalysisResult,
    css_results: CSSAnalysisResult,
    api_key: str | None = None,
) -> AIAnalysisResult:
    """Convenience function for AI analysis."""
    analyzer = AIAnalyzer(api_key)
    return analyzer.analyze(
        html_content, css_content, case_study_html, html_results, css_results
    )
