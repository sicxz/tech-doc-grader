"""Report generator for creating grading reports in Markdown format."""

from datetime import datetime
from pathlib import Path

from ..models import (
    GradingResult,
    CategoryResult,
    PLOCategory,
    PLOCompetency,
    PLORating,
    CheckStatus,
)


class ReportGenerator:
    """Generates Markdown grading reports."""

    RATING_STARS = {
        PLORating.EXEMPLARY: "⭐⭐⭐⭐⭐",
        PLORating.PROFICIENT: "⭐⭐⭐⭐☆",
        PLORating.DEVELOPING: "⭐⭐⭐☆☆",
        PLORating.BEGINNING: "⭐⭐☆☆☆",
        PLORating.NOT_DEMONSTRATED: "⭐☆☆☆☆",
    }

    STATUS_ICONS = {
        CheckStatus.PASS: "✅",
        CheckStatus.FAIL: "❌",
        CheckStatus.PARTIAL: "⚠️",
        CheckStatus.SKIPPED: "⏭️",
    }

    def generate(self, result: GradingResult) -> str:
        """Generate a complete grading report."""
        sections = [
            self._generate_header(result),
            self._generate_summary(result),
            self._generate_rubric_analysis(result),
            self._generate_plo_summary(result),
            self._generate_ai_feedback(result),
            self._generate_instructor_notes(),
            self._generate_footer(),
        ]

        return "\n\n".join(sections)

    def save(self, result: GradingResult, output_path: Path) -> None:
        """Generate and save report to file."""
        report = self.generate(result)
        output_path.write_text(report, encoding="utf-8")

    def _generate_header(self, result: GradingResult) -> str:
        """Generate report header."""
        student_name = result.student_name or "Student"
        timestamp = result.graded_at or datetime.now().isoformat()

        lines = [
            f"# Grading Report: {student_name}",
            "",
            f"**Generated:** {timestamp}",
        ]

        if result.submission_url:
            lines.append(f"**Site URL:** {result.submission_url}")

        if result.github_url:
            lines.append(f"**GitHub:** {result.github_url}")

        return "\n".join(lines)

    def _generate_summary(self, result: GradingResult) -> str:
        """Generate summary section."""
        total_suggested = sum(cr.points_suggested for cr in result.category_results)
        total_possible = sum(cr.points_possible for cr in result.category_results)

        lines = [
            "## Summary",
            "",
            f"**Suggested Score:** {total_suggested:.1f}/{total_possible:.0f} points",
            "",
            "| Category | Points | Suggested |",
            "|----------|--------|-----------|",
        ]

        for category in result.category_results:
            lines.append(
                f"| {category.name} | {category.points_possible:.0f} | {category.points_suggested:.1f} |"
            )

        return "\n".join(lines)

    def _generate_rubric_analysis(self, result: GradingResult) -> str:
        """Generate detailed rubric analysis."""
        lines = ["## Rubric Analysis", ""]

        for category in result.category_results:
            lines.extend(self._generate_category_section(category))
            lines.append("")

        return "\n".join(lines)

    def _generate_category_section(self, category: CategoryResult) -> list[str]:
        """Generate a section for a single rubric category."""
        lines = [
            f"### {category.name} ({category.points_suggested:.1f}/{category.points_possible:.0f})",
            "",
        ]

        # Add checks table
        lines.extend([
            "| Check | Status | Points | Details |",
            "|-------|--------|--------|---------|",
        ])

        for check in category.checks:
            icon = self.STATUS_ICONS.get(check.status, "")
            details = check.details[:50] + "..." if len(check.details) > 50 else check.details
            lines.append(
                f"| {check.name} | {icon} | {check.points_earned:.1f}/{check.points_possible:.1f} | {details} |"
            )

        # Add feedback
        if category.feedback:
            lines.extend(["", f"**Feedback:** {category.feedback}"])

        if category.ai_analysis:
            lines.extend(["", f"**AI Analysis:** {category.ai_analysis}"])

        return lines

    def _generate_plo_summary(self, result: GradingResult) -> str:
        """Generate PLO competency summary."""
        if not result.plo_categories:
            return ""

        lines = [
            "## PLO Competency Summary",
            "",
        ]

        for plo_category in result.plo_categories:
            lines.extend(self._generate_plo_category_section(plo_category))
            lines.append("")

        # Add course philosophy if available
        lines.extend(self._generate_philosophy_section(result))

        return "\n".join(lines)

    def _generate_plo_category_section(self, plo_category: PLOCategory) -> list[str]:
        """Generate a section for a PLO category."""
        lines = [
            f"### {plo_category.code}: {plo_category.name}",
            "",
            "| Competency | Rating | Evidence |",
            "|------------|--------|----------|",
        ]

        for competency in plo_category.competencies:
            stars = self.RATING_STARS.get(competency.rating, "")
            evidence = ", ".join(competency.evidence[:2]) if competency.evidence else "-"
            if len(evidence) > 50:
                evidence = evidence[:47] + "..."
            lines.append(
                f"| {competency.name} | {stars} | {evidence} |"
            )

        return lines

    def _generate_philosophy_section(self, result: GradingResult) -> list[str]:
        """Generate course philosophy alignment section."""
        # This would be populated from PLOMapper.map_course_philosophy
        lines = [
            "### Course Philosophy Alignment",
            "",
        ]

        # Extract philosophy data from AI analysis
        ai = result.ai_analysis

        if ai.designer_coder_balance:
            lines.extend([
                f"**Designer-Coder Duality:** {ai.designer_coder_balance}",
                "",
            ])

        if ai.strengths:
            lines.append("**Strengths:**")
            for strength in ai.strengths[:5]:
                lines.append(f"- {strength}")
            lines.append("")

        if ai.areas_for_improvement:
            lines.append("**Areas for Improvement:**")
            for improvement in ai.areas_for_improvement[:5]:
                lines.append(f"- {improvement}")
            lines.append("")

        return lines

    def _generate_ai_feedback(self, result: GradingResult) -> str:
        """Generate AI feedback section."""
        ai = result.ai_analysis

        if not any([ai.code_quality_feedback, ai.reflection_depth_feedback, ai.overall_feedback]):
            return ""

        lines = ["## Detailed Feedback", ""]

        if ai.overall_feedback:
            lines.extend([
                "### Overall Assessment",
                "",
                ai.overall_feedback,
                "",
            ])

        if ai.code_quality_feedback:
            lines.extend([
                "### Code Quality",
                "",
                ai.code_quality_feedback,
                "",
            ])

        if ai.reflection_depth_feedback:
            lines.extend([
                "### Case Study Reflections",
                "",
                ai.reflection_depth_feedback,
                "",
            ])

        return "\n".join(lines)

    def _generate_instructor_notes(self) -> str:
        """Generate instructor notes section."""
        return """## Instructor Notes

_Space for instructor to add final comments before posting to Canvas._

```
[Add your notes here]
```

---

**Note:** Canvas API integration is possible for direct feedback posting.
Contact your administrator to enable this feature."""

    def _generate_footer(self) -> str:
        """Generate report footer."""
        return f"""---

*Report generated by Tech Doc Grader v0.1.0*
*Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}*"""


def generate_report(result: GradingResult) -> str:
    """Convenience function to generate a report."""
    generator = ReportGenerator()
    return generator.generate(result)
