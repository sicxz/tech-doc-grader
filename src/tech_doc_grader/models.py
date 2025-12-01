"""Data models for the tech doc grader."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class CheckStatus(str, Enum):
    """Status of a single check."""

    PASS = "pass"
    FAIL = "fail"
    PARTIAL = "partial"
    SKIPPED = "skipped"


class Check(BaseModel):
    """A single grading check result."""

    name: str
    status: CheckStatus
    points_possible: float
    points_earned: float
    details: str = ""
    evidence: list[str] = Field(default_factory=list)


class CategoryResult(BaseModel):
    """Results for a rubric category."""

    name: str
    points_possible: float
    points_suggested: float
    checks: list[Check] = Field(default_factory=list)
    feedback: str = ""
    ai_analysis: str | None = None


class PLORating(str, Enum):
    """Rating levels for PLO competencies."""

    EXEMPLARY = "exemplary"  # 5 stars
    PROFICIENT = "proficient"  # 4 stars
    DEVELOPING = "developing"  # 3 stars
    BEGINNING = "beginning"  # 2 stars
    NOT_DEMONSTRATED = "not_demonstrated"  # 1 star


class PLOCompetency(BaseModel):
    """A single PLO competency assessment."""

    name: str
    description: str
    rating: PLORating
    evidence: list[str] = Field(default_factory=list)


class PLOCategory(BaseModel):
    """A PLO category containing multiple competencies."""

    code: str  # e.g., "PLO-1"
    name: str  # e.g., "Visual Vocabulary"
    competencies: list[PLOCompetency] = Field(default_factory=list)


class ScreenshotCapture(BaseModel):
    """A captured screenshot."""

    viewport_width: int
    viewport_height: int
    path: str
    label: str  # e.g., "desktop", "mobile"


class FetchedContent(BaseModel):
    """Content fetched from a student submission."""

    url: str | None = None
    html_content: str
    css_content: str
    case_study_html: str | None = None
    screenshots: list[ScreenshotCapture] = Field(default_factory=list)
    github_url: str | None = None
    errors: list[str] = Field(default_factory=list)


class HTMLAnalysisResult(BaseModel):
    """Results from HTML analysis."""

    has_main: bool = False
    has_nav: bool = False
    has_header: bool = False
    has_footer: bool = False
    section_count: int = 0
    sections_with_ids: int = 0
    sections_with_h2: int = 0
    has_code_elements: bool = False
    code_element_count: int = 0
    has_lists: bool = False
    list_count: int = 0
    images_total: int = 0
    images_with_alt: int = 0
    heading_hierarchy_valid: bool = False
    heading_issues: list[str] = Field(default_factory=list)
    nav_links_count: int = 0
    nav_links_working: int = 0
    raw_issues: list[str] = Field(default_factory=list)

    # HTML Code Structure (for code quality rubric)
    indentation_consistent: bool = False
    nesting_proper: bool = False
    class_naming_consistent: bool = False
    code_organization_score: int = 0  # 0-4 scale (0=poor, 4=amazing)


class CSSAnalysisResult(BaseModel):
    """Results from CSS analysis."""

    uses_flexbox: bool = False
    flexbox_count: int = 0
    uses_grid: bool = False
    has_media_queries: bool = False
    media_query_breakpoints: list[str] = Field(default_factory=list)
    has_640px_breakpoint: bool = False
    position_absolute_count: int = 0
    uses_css_variables: bool = False
    css_variable_count: int = 0
    has_google_fonts: bool = False
    google_fonts: list[str] = Field(default_factory=list)
    has_sticky_nav: bool = False
    raw_issues: list[str] = Field(default_factory=list)

    # CSS Code Structure (for code quality rubric)
    selectors_well_organized: bool = False
    naming_convention_consistent: bool = False
    styling_consistent: bool = False
    code_efficient: bool = False  # minimal redundancy
    css_organization_score: int = 0  # 0-4 scale (0=poor, 4=amazing)


class ResponsiveAnalysisResult(BaseModel):
    """Results from responsive design analysis."""

    desktop_screenshot: str | None = None
    mobile_screenshot: str | None = None
    layout_changes_detected: bool = False
    nav_transforms: bool = False  # sidebar -> top
    content_stacks: bool = False
    footer_stacks: bool = False
    decorative_hidden_or_moved: bool = False
    viewport_tests: dict[str, Any] = Field(default_factory=dict)


class AccessibilityResult(BaseModel):
    """Results from accessibility analysis."""

    violations: list[dict[str, Any]] = Field(default_factory=list)
    passes: list[str] = Field(default_factory=list)
    wcag_level: str = "unknown"  # A, AA, or AAA
    color_contrast_issues: int = 0
    missing_alt_text: int = 0
    missing_labels: int = 0


class CaseStudyResult(BaseModel):
    """Results from case study analysis."""

    exists: bool = False
    has_back_link: bool = False
    section_count: int = 0
    sections: list[dict[str, Any]] = Field(default_factory=list)
    total_word_count: int = 0
    reflection_depth_rating: str = ""  # AI-generated assessment


class AIAnalysisResult(BaseModel):
    """Results from AI-powered analysis."""

    code_quality_feedback: str = ""
    design_fidelity_feedback: str = ""
    reflection_depth_feedback: str = ""
    overall_feedback: str = ""
    strengths: list[str] = Field(default_factory=list)
    areas_for_improvement: list[str] = Field(default_factory=list)
    designer_coder_balance: str = ""


class GradingResult(BaseModel):
    """Complete grading result for a submission."""

    student_name: str | None = None
    submission_url: str | None = None
    github_url: str | None = None
    graded_at: str = ""

    # Analysis results
    html_analysis: HTMLAnalysisResult = Field(default_factory=HTMLAnalysisResult)
    css_analysis: CSSAnalysisResult = Field(default_factory=CSSAnalysisResult)
    responsive_analysis: ResponsiveAnalysisResult = Field(default_factory=ResponsiveAnalysisResult)
    accessibility_result: AccessibilityResult = Field(default_factory=AccessibilityResult)
    case_study_result: CaseStudyResult = Field(default_factory=CaseStudyResult)
    ai_analysis: AIAnalysisResult = Field(default_factory=AIAnalysisResult)

    # Rubric mapping
    category_results: list[CategoryResult] = Field(default_factory=list)
    total_points_possible: float = 100.0
    total_points_suggested: float = 0.0

    # PLO mapping
    plo_categories: list[PLOCategory] = Field(default_factory=list)

    # Screenshots
    screenshots: list[ScreenshotCapture] = Field(default_factory=list)

    # Figma comparison (optional)
    figma_similarity_desktop: float | None = None
    figma_similarity_mobile: float | None = None

    # Errors during grading
    errors: list[str] = Field(default_factory=list)
