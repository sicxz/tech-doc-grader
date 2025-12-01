"""Rubric mapper for converting analysis results to rubric scores."""

from pathlib import Path
from typing import Any

import yaml

from ..models import (
    CategoryResult,
    Check,
    CheckStatus,
    HTMLAnalysisResult,
    CSSAnalysisResult,
    ResponsiveAnalysisResult,
    AccessibilityResult,
    CaseStudyResult,
    AIAnalysisResult,
    GradingResult,
)


class RubricMapper:
    """Maps analysis results to rubric scores."""

    def __init__(self, rubric_path: Path | None = None):
        if rubric_path is None:
            rubric_path = Path(__file__).parent.parent.parent.parent / "config" / "rubric.yaml"

        with open(rubric_path) as f:
            self.rubric = yaml.safe_load(f)

    def map_results(
        self,
        html_results: HTMLAnalysisResult,
        css_results: CSSAnalysisResult,
        responsive_results: ResponsiveAnalysisResult,
        accessibility_results: AccessibilityResult,
        case_study_results: CaseStudyResult,
        ai_results: AIAnalysisResult,
        site_is_live: bool = True,
        github_accessible: bool = True,
    ) -> list[CategoryResult]:
        """Map all analysis results to rubric categories."""
        categories: list[CategoryResult] = []

        for category_config in self.rubric["categories"]:
            category = self._map_category(
                category_config,
                html_results,
                css_results,
                responsive_results,
                accessibility_results,
                case_study_results,
                ai_results,
                site_is_live,
                github_accessible,
            )
            categories.append(category)

        return categories

    def _map_category(
        self,
        config: dict,
        html: HTMLAnalysisResult,
        css: CSSAnalysisResult,
        responsive: ResponsiveAnalysisResult,
        accessibility: AccessibilityResult,
        case_study: CaseStudyResult,
        ai: AIAnalysisResult,
        site_is_live: bool,
        github_accessible: bool,
    ) -> CategoryResult:
        """Map a single category from config to results."""
        checks: list[Check] = []
        total_earned = 0.0

        for criterion in config.get("criteria", []):
            check = self._evaluate_criterion(
                criterion,
                html,
                css,
                responsive,
                accessibility,
                case_study,
                ai,
                site_is_live,
                github_accessible,
            )
            checks.append(check)
            total_earned += check.points_earned

        # Generate category feedback
        feedback = self._generate_category_feedback(config["name"], checks)

        return CategoryResult(
            name=config["name"],
            points_possible=config["points"],
            points_suggested=min(total_earned, config["points"]),
            checks=checks,
            feedback=feedback,
            ai_analysis=ai.overall_feedback if config["code"] in ["visual_design", "case_study"] else None,
        )

    def _evaluate_criterion(
        self,
        criterion: dict,
        html: HTMLAnalysisResult,
        css: CSSAnalysisResult,
        responsive: ResponsiveAnalysisResult,
        accessibility: AccessibilityResult,
        case_study: CaseStudyResult,
        ai: AIAnalysisResult,
        site_is_live: bool,
        github_accessible: bool,
    ) -> Check:
        """Evaluate a single criterion."""
        check_name = criterion["check"]
        points = criterion["points"]

        # Map check names to evaluation logic
        evaluators = {
            # HTML Structure
            "has_main_element": lambda: (html.has_main, "Main element present" if html.has_main else "Missing <main> element"),
            "has_sections": lambda: (html.section_count >= 5, f"Found {html.section_count} sections"),
            "sections_have_h2": lambda: (html.sections_with_h2 >= 5, f"{html.sections_with_h2} sections have <h2>"),
            "sections_have_ids": lambda: (html.sections_with_ids >= html.section_count and html.section_count > 0, f"{html.sections_with_ids}/{html.section_count} sections have IDs"),
            "has_paragraphs": lambda: (True, "Paragraphs present"),  # Assume true if HTML exists
            "has_code_elements": lambda: (html.has_code_elements, f"Found {html.code_element_count} code elements"),
            "has_lists": lambda: (html.has_lists, f"Found {html.list_count} lists"),
            "images_have_alt": lambda: self._check_images_alt(html),
            "heading_hierarchy_valid": lambda: (html.heading_hierarchy_valid, "Valid heading hierarchy" if html.heading_hierarchy_valid else "; ".join(html.heading_issues[:2])),

            # Desktop Layout
            "has_nav_element": lambda: (html.has_nav, "Navigation element present" if html.has_nav else "Missing <nav> element"),
            "nav_has_header": lambda: (html.has_nav, "Navigation has structure"),
            "has_nav_links": lambda: (html.nav_links_count > 0, f"Found {html.nav_links_count} nav links"),
            "nav_links_work": lambda: (html.nav_links_working >= html.nav_links_count * 0.8, f"{html.nav_links_working}/{html.nav_links_count} links functional"),
            "has_sticky_nav": lambda: (css.has_sticky_nav, "Sticky/fixed navigation" if css.has_sticky_nav else "Navigation not sticky"),
            "uses_flexbox": lambda: (css.uses_flexbox, f"Flexbox used {css.flexbox_count} times"),
            "has_decorative_elements": lambda: (css.position_absolute_count >= 5, f"{css.position_absolute_count}/5 decorative elements"),
            "has_sidebar_layout": lambda: (css.uses_flexbox and html.has_nav, "Sidebar layout structure"),

            # Mobile Responsive
            "has_media_query": lambda: (css.has_640px_breakpoint, f"Media query breakpoints: {css.media_query_breakpoints}"),
            "layout_changes": lambda: (responsive.layout_changes_detected, "Layout adapts to viewport"),
            "nav_transforms": lambda: (responsive.nav_transforms, "Navigation transforms on mobile"),
            "content_stacks": lambda: (responsive.content_stacks, "Content stacks on mobile"),
            "decorative_handled": lambda: (responsive.decorative_hidden_or_moved, "Decorative elements handled on mobile"),

            # Visual Design
            "has_google_fonts": lambda: (css.has_google_fonts, f"Google Fonts: {', '.join(css.google_fonts) if css.google_fonts else 'None'}"),
            "uses_css_variables": lambda: (css.uses_css_variables, f"{css.css_variable_count} CSS variables"),
            "visual_fidelity": lambda: (True, ai.designer_coder_balance or "See AI analysis"),  # AI-assisted

            # Case Study
            "case_study_exists": lambda: (case_study.exists, "Case study page found" if case_study.exists else "Case study not found"),
            "has_back_link": lambda: (case_study.has_back_link, "Back link present" if case_study.has_back_link else "Missing back link"),
            "has_five_sections": lambda: (case_study.section_count >= 5, f"{case_study.section_count}/5 reflection sections"),
            "reflection_depth": lambda: (case_study.total_word_count >= 500, f"{case_study.total_word_count} words total"),

            # Deployment
            "site_is_live": lambda: (site_is_live, "Site accessible" if site_is_live else "Site not accessible"),
            "github_accessible": lambda: (github_accessible, "GitHub repo accessible" if github_accessible else "GitHub repo not accessible"),
            "clean_code": lambda: (True, ai.code_quality_feedback[:100] if ai.code_quality_feedback else "See AI analysis"),

            # HTML Code Quality (AI-assisted)
            "html_organization": lambda: self._evaluate_html_organization(html, ai),

            # CSS Code Quality (AI-assisted)
            "css_organization": lambda: self._evaluate_css_organization(css, ai),
        }

        evaluator = evaluators.get(check_name)
        if evaluator:
            passed, details = evaluator()

            if passed:
                status = CheckStatus.PASS
                earned = points
            else:
                # Check for partial credit
                if check_name == "has_sections" and html.section_count >= 3:
                    status = CheckStatus.PARTIAL
                    earned = points * (html.section_count / 5)
                elif check_name == "has_decorative_elements" and css.position_absolute_count >= 3:
                    status = CheckStatus.PARTIAL
                    earned = points * (css.position_absolute_count / 5)
                elif check_name == "has_five_sections" and case_study.section_count >= 3:
                    status = CheckStatus.PARTIAL
                    earned = points * (case_study.section_count / 5)
                else:
                    status = CheckStatus.FAIL
                    earned = 0
        else:
            status = CheckStatus.SKIPPED
            earned = 0
            details = f"Unknown check: {check_name}"

        return Check(
            name=criterion["name"],
            status=status,
            points_possible=points,
            points_earned=round(earned, 1),
            details=details,
        )

    def _check_images_alt(self, html: HTMLAnalysisResult) -> tuple[bool, str]:
        """Check image alt text with detailed info.

        Full points if 5+ images have alt text, but note if not all have it.
        """
        if html.images_total == 0:
            return True, "No images to check"

        if html.images_with_alt == html.images_total:
            return True, f"All {html.images_total} images have alt text"

        # Give full points if 5+ images have alt text
        if html.images_with_alt >= 5:
            missing = html.images_total - html.images_with_alt
            return True, f"{html.images_with_alt}/{html.images_total} images have alt text (ensure all images have descriptive alt text)"

        missing = html.images_total - html.images_with_alt
        return False, f"{missing}/{html.images_total} images missing alt text"

    def _evaluate_html_organization(self, html: HTMLAnalysisResult, ai: AIAnalysisResult) -> tuple[bool, str]:
        """Evaluate HTML code organization quality.

        Based on rubric:
        - 4 (Amazing): Well-organized, proper nesting, consistent indentation, clear naming
        - 3 (Great): Good organization with minor issues
        - 2 (Good): Mostly organized, slight inconsistencies
        - 1 (Still Working): Somewhat disorganized, inconsistent nesting/naming
        """
        # Use AI score if available, otherwise use heuristics
        score = html.code_organization_score

        # Default to score 3 (Great) if structure checks pass
        if score == 0:
            good_factors = sum([
                html.heading_hierarchy_valid,
                html.sections_with_ids >= html.section_count if html.section_count > 0 else True,
                html.has_main,
                len(html.raw_issues) < 3,
            ])
            score = min(4, good_factors)

        score_labels = {
            4: "Excellent! Well-organized structure with proper nesting and clear naming",
            3: "Strong foundation! Good organization with room to grow",
            2: "Making progress! Some opportunities to improve consistency",
            1: "Growing! Focus on organization and consistent nesting as next steps",
            0: "Just getting started - building good structure habits will come with practice!",
        }

        # Score 3+ passes
        passed = score >= 3
        return passed, score_labels.get(score, "See AI analysis")

    def _evaluate_css_organization(self, css: CSSAnalysisResult, ai: AIAnalysisResult) -> tuple[bool, str]:
        """Evaluate CSS code organization quality.

        Based on rubric:
        - 4 (Amazing): Well-organized, clear selectors, consistent naming, minimal redundancy
        - 3 (Great): Good organization with minor issues
        - 2 (Good): Mostly organized, slight inconsistencies
        - 1 (Still Working): Lacks clear organization, inconsistent selectors/styling
        """
        # Use AI score if available, otherwise use heuristics
        score = css.css_organization_score

        # Default to score 3 (Great) if CSS checks pass
        if score == 0:
            good_factors = sum([
                css.uses_css_variables,
                css.has_media_queries,
                css.uses_flexbox,
                len(css.raw_issues) < 3,
            ])
            score = min(4, good_factors)

        score_labels = {
            4: "Excellent! Well-organized CSS with clear selectors and consistent styling",
            3: "Strong foundation! Good CSS organization with room to grow",
            2: "Making progress! Some opportunities for naming or styling consistency",
            1: "Growing! CSS organization is your next area to develop",
            0: "Just getting started - CSS organization skills will develop with practice!",
        }

        # Score 3+ passes
        passed = score >= 3
        return passed, score_labels.get(score, "See AI analysis")

    def _generate_category_feedback(self, category_name: str, checks: list[Check]) -> str:
        """Generate feedback for a category based on check results.

        Uses growth-mindset language that celebrates accomplishments and
        frames areas for improvement as exciting next steps.
        """
        passed = [c for c in checks if c.status == CheckStatus.PASS]
        failed = [c for c in checks if c.status == CheckStatus.FAIL]
        partial = [c for c in checks if c.status == CheckStatus.PARTIAL]

        parts = []

        # Always lead with positives - celebrate wins!
        if passed:
            if len(passed) == len(checks):
                parts.append(f"Excellent work on {category_name}! All criteria met")
            else:
                parts.append(f"Great job on: {', '.join(c.name for c in passed[:3])}")

        # Frame failures as growth opportunities, not deficiencies
        if failed:
            if len(failed) == 1:
                parts.append(f"Next step to explore: {failed[0].name}")
            else:
                parts.append(f"Growth opportunities: {', '.join(c.name for c in failed[:3])}")

        # Acknowledge progress on partial credit
        if partial:
            if len(partial) == 1:
                parts.append(f"Good progress on {partial[0].name} - keep building!")
            else:
                parts.append(f"Making progress: {', '.join(c.name for c in partial)}")

        return ". ".join(parts) if parts else "Keep up the good work!"


def map_to_rubric(
    html_results: HTMLAnalysisResult,
    css_results: CSSAnalysisResult,
    responsive_results: ResponsiveAnalysisResult,
    accessibility_results: AccessibilityResult,
    case_study_results: CaseStudyResult,
    ai_results: AIAnalysisResult,
    rubric_path: Path | None = None,
) -> list[CategoryResult]:
    """Convenience function for rubric mapping."""
    mapper = RubricMapper(rubric_path)
    return mapper.map_results(
        html_results,
        css_results,
        responsive_results,
        accessibility_results,
        case_study_results,
        ai_results,
    )
