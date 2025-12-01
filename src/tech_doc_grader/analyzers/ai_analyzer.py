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

        prompt = f"""You are an encouraging mentor reviewing a student's HTML and CSS code for a technical documentation website project.
This is for an introductory web development course.

Your feedback should be FORMATIVE and GROWTH-MINDSET oriented:
- START with specific things they did well (celebrate wins!)
- Frame areas for growth as opportunities, not deficiencies
- Use language like "Great job on...", "To take this further...", "One area to explore..."
- Focus on 1-2 specific, actionable next steps rather than a list of problems
- Remember: every student is learning and making progress

Focus your analysis on:
1. Code organization and readability
2. Semantic HTML usage
3. CSS organization (comments, logical grouping, naming conventions)
4. One or two growth opportunities

HTML:
```html
{html_sample}
```

CSS:
```css
{css_sample}
```

Provide a concise, encouraging assessment (2-3 paragraphs) that celebrates progress and guides growth."""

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

        prompt = f"""You are an encouraging mentor reviewing a student's case study reflections for a web development project.

Your feedback should be FORMATIVE and GROWTH-MINDSET oriented:
- START by recognizing the effort they put into reflecting on their work
- Highlight specific insights or honest moments in their reflection
- Frame any suggestions as ways to deepen their learning
- Use language like "I appreciate your honesty about...", "Your insight about X shows real growth...", "To deepen this reflection..."
- Remember: reflection is a skill that improves with practice

The case study should address these 5 prompts:
1. Design Decisions: What design choices did you make and why?
2. Technical Challenges: What was difficult to code? How did you solve it?
3. Responsive Strategy: How did you adapt your design for mobile?
4. Learning Moments: What did you learn about Flexbox or CSS positioning?
5. Future Improvements: What would you add or change with more time?

Look for:
- Evidence of genuine reflection (not just surface-level responses)
- Moments where they show self-awareness about their learning
- Understanding of their technical decisions
- Growth in their thinking about web development

Case Study HTML:
```html
{case_study_sample}
```

Provide a brief, encouraging assessment (1-2 paragraphs) that acknowledges their reflective effort and suggests one way to go deeper."""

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

        prompt = f"""You are an encouraging mentor providing overall feedback on a student's technical documentation website project.

Write a brief (2-3 sentences) FORMATIVE assessment that:
- LEADS with genuine celebration of what they accomplished
- Frames the main growth opportunity as an exciting next step in their journey
- Uses an encouraging, "I believe in you" tone
- Avoids words like "however", "but", "unfortunately", "lacking", "missing", "failed"
- Uses language like "You've built...", "Your next challenge could be...", "I'm excited to see you explore..."

Findings:
{chr(10).join('- ' + f for f in findings)}

Keep the response concise, warm, and suitable for Canvas feedback that motivates continued learning."""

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
        """Extract strengths and growth opportunities from results.

        Uses growth-mindset language that celebrates wins and frames
        improvements as exciting next steps rather than deficiencies.
        """
        strengths: list[str] = []
        growth_opportunities: list[str] = []  # Renamed from "improvements"

        # HTML strengths/growth opportunities
        if html_results.has_main:
            strengths.append("Great use of semantic <main> element!")
        else:
            growth_opportunities.append("Try adding a <main> element - it helps screen readers and search engines understand your page structure")

        if html_results.has_nav:
            strengths.append("Nice navigation structure with <nav>")
        else:
            growth_opportunities.append("Consider wrapping your navigation in a <nav> element for better semantics")

        if html_results.section_count >= 5:
            strengths.append(f"Well-organized content with {html_results.section_count} sections - excellent!")
        else:
            growth_opportunities.append(f"You have {html_results.section_count} sections - adding a few more could help organize your content even better")

        if html_results.sections_with_ids == html_results.section_count and html_results.section_count > 0:
            strengths.append("All sections have ID attributes for navigation - smart!")
        elif html_results.section_count > 0:
            growth_opportunities.append("Adding ID attributes to your sections would let your nav links jump to specific spots")

        if html_results.images_with_alt == html_results.images_total and html_results.images_total > 0:
            strengths.append("All images have alt text - great accessibility practice!")
        elif html_results.images_with_alt >= 5:
            strengths.append(f"Good start with alt text on {html_results.images_with_alt} images")
            growth_opportunities.append("Keep going! Adding alt text to all your images makes your site more accessible")
        elif html_results.images_total > 0:
            growth_opportunities.append(f"Your images would benefit from alt text - it's a key accessibility skill to develop")

        if html_results.heading_hierarchy_valid:
            strengths.append("Clean heading hierarchy - shows good document structure thinking")
        else:
            growth_opportunities.append("Try keeping your headings in order (h1 → h2 → h3) - it helps with accessibility and SEO")

        # CSS strengths/growth opportunities
        if css_results.uses_flexbox:
            strengths.append("Flexbox layout implementation - nice work!")
        else:
            growth_opportunities.append("Flexbox would be a powerful addition to your layout toolkit")

        if css_results.has_media_queries and css_results.has_640px_breakpoint:
            strengths.append("Responsive design with the right breakpoint - well done!")
        elif css_results.has_media_queries:
            strengths.append("You're using media queries - great start on responsive design!")
            growth_opportunities.append("Try adding a breakpoint around 640px for optimal mobile experience")
        else:
            growth_opportunities.append("Media queries are your next frontier - they'll make your design shine on all devices")

        if css_results.position_absolute_count >= 5:
            strengths.append("Creative use of positioned decorative elements!")
        else:
            growth_opportunities.append(
                f"You have {css_results.position_absolute_count} positioned elements - a few more decorative touches could really make your design pop"
            )

        if css_results.uses_css_variables:
            strengths.append("CSS custom properties - that's professional-level CSS!")
        else:
            growth_opportunities.append("CSS variables could make your code even more maintainable - something to explore!")

        if css_results.has_google_fonts:
            strengths.append("Custom typography with Google Fonts - adds personality!")
        else:
            growth_opportunities.append("Google Fonts could give your text that polished, designed feel")

        return strengths, growth_opportunities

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
            return "You're just getting started - that's exciting! Focus on building your foundation in both design and code, and you'll grow quickly."

        design_pct = design_score / total

        if 0.4 <= design_pct <= 0.6:
            return "You're developing a great balance between design thinking and technical implementation - that's the sweet spot for web development!"
        elif design_pct > 0.6:
            return "Your design instincts are strong! As you continue to grow, semantic HTML structure is an area where you can expand your technical toolkit."
        else:
            return "You've built a solid technical foundation! Your next growth area could be exploring more visual design techniques to complement your code skills."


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
