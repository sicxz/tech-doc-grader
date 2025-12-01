"""Main grader orchestrator that coordinates all analysis components."""

import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

# Configure logging
logger = logging.getLogger(__name__)

from .models import (
    GradingResult,
    FetchedContent,
    HTMLAnalysisResult,
    CSSAnalysisResult,
    ResponsiveAnalysisResult,
    AccessibilityResult,
    CaseStudyResult,
    AIAnalysisResult,
)
from .fetchers.url_fetcher import URLFetcher
from .fetchers.file_handler import FileHandler
from .analyzers.html_analyzer import HTMLAnalyzer
from .analyzers.css_analyzer import CSSAnalyzer
from .analyzers.responsive_analyzer import ResponsiveAnalyzer
from .analyzers.accessibility_analyzer import AccessibilityAnalyzer, analyze_accessibility_html
from .analyzers.ai_analyzer import AIAnalyzer
from .comparators.figma_comparator import FigmaComparator
from .mappers.rubric_mapper import RubricMapper
from .mappers.plo_mapper import PLOMapper
from .reporters.report_generator import ReportGenerator


class Grader:
    """Main grader that orchestrates all analysis components."""

    def __init__(
        self,
        output_dir: Path | None = None,
        anthropic_api_key: str | None = None,
        skip_ai: bool = False,
    ):
        self.output_dir = output_dir or Path("./grading_output")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.anthropic_api_key = anthropic_api_key
        self.skip_ai = skip_ai

        # Initialize components
        self.url_fetcher = URLFetcher(self.output_dir)
        self.file_handler = FileHandler(self.output_dir)
        self.html_analyzer = HTMLAnalyzer()
        self.css_analyzer = CSSAnalyzer()
        self.responsive_analyzer = ResponsiveAnalyzer()
        self.accessibility_analyzer = AccessibilityAnalyzer()
        self.figma_comparator = FigmaComparator()
        self.rubric_mapper = RubricMapper()
        self.plo_mapper = PLOMapper()
        self.report_generator = ReportGenerator()

    async def grade_url(
        self,
        url: str,
        student_name: str | None = None,
        figma_desktop: Path | None = None,
        figma_mobile: Path | None = None,
    ) -> GradingResult:
        """Grade a student submission from a live URL."""
        result = GradingResult(
            student_name=student_name,
            submission_url=url,
            graded_at=datetime.now().isoformat(),
        )

        # Fetch content
        logger.info(f"Fetching content from {url}...")
        start_time = time.time()
        content = await self.url_fetcher.fetch(url)
        logger.debug(f"Fetch completed in {time.time() - start_time:.2f}s")
        result.screenshots = content.screenshots
        result.github_url = content.github_url
        result.errors.extend(content.errors)

        if not content.html_content:
            logger.error("Failed to fetch HTML content")
            result.errors.append("Failed to fetch HTML content")
            return result

        # Run analysis
        result = await self._run_analysis(
            result,
            content,
            url,
            figma_desktop,
            figma_mobile,
        )

        return result

    def grade_files(
        self,
        file_path: Path,
        student_name: str | None = None,
        figma_desktop: Path | None = None,
        figma_mobile: Path | None = None,
    ) -> GradingResult:
        """Grade a student submission from uploaded files."""
        result = GradingResult(
            student_name=student_name,
            graded_at=datetime.now().isoformat(),
        )

        # Process files
        logger.info(f"Processing files from {file_path}...")
        content = self.file_handler.process(file_path)
        result.screenshots = content.screenshots
        result.errors.extend(content.errors)

        if not content.html_content:
            logger.error("Failed to read HTML content from files")
            result.errors.append("Failed to read HTML content from files")
            return result

        # Run analysis (synchronous version for file-based)
        result = asyncio.run(
            self._run_analysis(
                result,
                content,
                None,  # No URL for responsive testing
                figma_desktop,
                figma_mobile,
            )
        )

        return result

    async def _run_analysis(
        self,
        result: GradingResult,
        content: FetchedContent,
        url: str | None,
        figma_desktop: Path | None,
        figma_mobile: Path | None,
    ) -> GradingResult:
        """Run all analysis components."""
        total_start = time.time()

        # HTML Analysis
        logger.info("Analyzing HTML structure...")
        start = time.time()
        result.html_analysis = self.html_analyzer.analyze(content.html_content)
        logger.debug(f"HTML analysis completed in {time.time() - start:.2f}s")

        # CSS Analysis
        logger.info("Analyzing CSS...")
        start = time.time()
        result.css_analysis = self.css_analyzer.analyze(
            content.css_content, content.html_content
        )
        logger.debug(f"CSS analysis completed in {time.time() - start:.2f}s")

        # Responsive Analysis
        if url:
            logger.info("Analyzing responsive design...")
            start = time.time()
            try:
                result.responsive_analysis = await self.responsive_analyzer.analyze(url)
                logger.debug(f"Responsive analysis completed in {time.time() - start:.2f}s")
            except Exception as e:
                logger.error(f"Responsive analysis failed: {e}")
                result.errors.append(f"Responsive analysis failed: {e}")
                result.responsive_analysis = ResponsiveAnalysisResult()
        else:
            # Use CSS-based analysis for file uploads
            result.responsive_analysis = ResponsiveAnalysisResult(
                layout_changes_detected=result.css_analysis.has_media_queries,
            )

        # Accessibility Analysis
        logger.info("Checking accessibility...")
        start = time.time()
        if url:
            try:
                result.accessibility_result = await self.accessibility_analyzer.analyze(url)
                logger.debug(f"Accessibility analysis completed in {time.time() - start:.2f}s")
            except Exception as e:
                logger.error(f"Accessibility analysis failed: {e}")
                result.errors.append(f"Accessibility analysis failed: {e}")
                result.accessibility_result = analyze_accessibility_html(content.html_content)
        else:
            result.accessibility_result = analyze_accessibility_html(content.html_content)

        # Case Study Analysis
        logger.info("Analyzing case study...")
        if content.case_study_html:
            case_data = self.html_analyzer.analyze_case_study(content.case_study_html)
            result.case_study_result = CaseStudyResult(
                exists=True,
                has_back_link=case_data.get("has_back_link", False),
                section_count=case_data.get("section_count", 0),
                sections=case_data.get("sections", []),
                total_word_count=case_data.get("total_word_count", 0),
            )
        else:
            result.case_study_result = CaseStudyResult(exists=False)

        # AI Analysis
        if not self.skip_ai and self.anthropic_api_key:
            logger.info("Running AI analysis...")
            start = time.time()
            try:
                ai_analyzer = AIAnalyzer(self.anthropic_api_key)
                result.ai_analysis = ai_analyzer.analyze(
                    content.html_content,
                    content.css_content,
                    content.case_study_html,
                    result.html_analysis,
                    result.css_analysis,
                )
                logger.debug(f"AI analysis completed in {time.time() - start:.2f}s")
            except Exception as e:
                logger.error(f"AI analysis failed: {e}")
                result.errors.append(f"AI analysis failed: {e}")
                result.ai_analysis = AIAnalysisResult()
        else:
            if not self.anthropic_api_key:
                logger.info("Skipping AI analysis (no API key)")
            result.ai_analysis = AIAnalysisResult()

        # Figma Comparison (if provided)
        if figma_desktop or figma_mobile:
            logger.info("Comparing to Figma designs...")
            desktop_student = next(
                (s.path for s in result.screenshots if s.label == "desktop"), None
            )
            mobile_student = next(
                (s.path for s in result.screenshots if s.label == "mobile"), None
            )

            comparison = self.figma_comparator.compare_both_viewports(
                desktop_student,
                str(figma_desktop) if figma_desktop else None,
                mobile_student,
                str(figma_mobile) if figma_mobile else None,
            )

            if comparison.get("desktop"):
                result.figma_similarity_desktop = comparison["desktop"].get("similarity_score")
            if comparison.get("mobile"):
                result.figma_similarity_mobile = comparison["mobile"].get("similarity_score")

        # Map to Rubric
        logger.info("Mapping to rubric...")
        result.category_results = self.rubric_mapper.map_results(
            result.html_analysis,
            result.css_analysis,
            result.responsive_analysis,
            result.accessibility_result,
            result.case_study_result,
            result.ai_analysis,
            site_is_live=url is not None and not content.errors,
            github_accessible=result.github_url is not None,
        )

        result.total_points_suggested = sum(
            cr.points_suggested for cr in result.category_results
        )

        # Map to PLOs
        logger.info("Mapping to PLOs...")
        result.plo_categories = self.plo_mapper.map_results(
            result.category_results,
            result.ai_analysis,
        )

        logger.info(f"Grading complete! Score: {result.total_points_suggested}/100 (took {time.time() - total_start:.2f}s)")
        return result

    def generate_report(self, result: GradingResult) -> str:
        """Generate a markdown report from grading results."""
        return self.report_generator.generate(result)

    def save_report(self, result: GradingResult, filename: str | None = None) -> Path:
        """Save the grading report to a file."""
        if filename is None:
            safe_name = (result.student_name or "student").replace(" ", "_").lower()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{safe_name}_{timestamp}.md"

        output_path = self.output_dir / filename
        self.report_generator.save(result, output_path)
        return output_path


async def grade_submission(
    url: str | None = None,
    file_path: Path | None = None,
    student_name: str | None = None,
    figma_desktop: Path | None = None,
    figma_mobile: Path | None = None,
    output_dir: Path | None = None,
    anthropic_api_key: str | None = None,
    skip_ai: bool = False,
) -> GradingResult:
    """Convenience function to grade a submission."""
    grader = Grader(
        output_dir=output_dir,
        anthropic_api_key=anthropic_api_key,
        skip_ai=skip_ai,
    )

    if url:
        return await grader.grade_url(
            url,
            student_name=student_name,
            figma_desktop=figma_desktop,
            figma_mobile=figma_mobile,
        )
    elif file_path:
        return grader.grade_files(
            file_path,
            student_name=student_name,
            figma_desktop=figma_desktop,
            figma_mobile=figma_mobile,
        )
    else:
        raise ValueError("Either url or file_path must be provided")
