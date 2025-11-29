"""Streamlit web application for Tech Doc Grader."""

import asyncio
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional

import streamlit as st
from PIL import Image

# Set page config first
st.set_page_config(
    page_title="Tech Doc Grader",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Import after page config
from tech_doc_grader.grader import Grader
from tech_doc_grader.models import GradingResult, CheckStatus, PLORating


# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        color: #666;
        margin-bottom: 2rem;
    }
    .score-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 1rem;
        color: white;
        text-align: center;
    }
    .score-big {
        font-size: 3rem;
        font-weight: bold;
    }
    .category-pass { color: #10b981; }
    .category-partial { color: #f59e0b; }
    .category-fail { color: #ef4444; }
    .stProgress > div > div > div > div {
        background-color: #667eea;
    }
</style>
""", unsafe_allow_html=True)


def load_settings() -> dict:
    """Load settings from file or session state."""
    settings_path = Path.home() / ".tech-doc-grader" / "settings.json"

    default_settings = {
        "api_key": "",
        "rubric_weights": {
            "html_structure": 20,
            "desktop_layout": 25,
            "mobile_responsive": 20,
            "visual_design": 15,
            "case_study": 10,
            "deployment": 10,
        },
        "output_dir": str(Path.home() / "tech-doc-grader-output"),
    }

    if settings_path.exists():
        try:
            with open(settings_path) as f:
                saved = json.load(f)
                default_settings.update(saved)
        except Exception:
            pass

    return default_settings


def save_settings(settings: dict) -> None:
    """Save settings to file."""
    settings_path = Path.home() / ".tech-doc-grader" / "settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)

    # Don't save API key to file for security
    save_data = {k: v for k, v in settings.items() if k != "api_key"}

    with open(settings_path, "w") as f:
        json.dump(save_data, f, indent=2)


def rating_to_stars(rating: PLORating) -> str:
    """Convert PLO rating to star emoji display."""
    stars_map = {
        PLORating.EXEMPLARY: "⭐⭐⭐⭐⭐",
        PLORating.PROFICIENT: "⭐⭐⭐⭐☆",
        PLORating.DEVELOPING: "⭐⭐⭐☆☆",
        PLORating.BEGINNING: "⭐⭐☆☆☆",
        PLORating.NOT_DEMONSTRATED: "⭐☆☆☆☆",
    }
    return stars_map.get(rating, "☆☆☆☆☆")


def status_to_emoji(status: CheckStatus) -> str:
    """Convert check status to emoji."""
    icons = {
        CheckStatus.PASS: "✅",
        CheckStatus.FAIL: "❌",
        CheckStatus.PARTIAL: "⚠️",
        CheckStatus.SKIPPED: "⏭️",
    }
    return icons.get(status, "❓")


def display_score_card(result: GradingResult):
    """Display the main score card."""
    total_suggested = sum(cr.points_suggested for cr in result.category_results)
    total_possible = sum(cr.points_possible for cr in result.category_results)
    percentage = (total_suggested / total_possible * 100) if total_possible > 0 else 0

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown(f"""
        <div class="score-card">
            <div class="score-big">{total_suggested:.1f}/{total_possible:.0f}</div>
            <div style="font-size: 1.2rem; margin-top: 0.5rem;">
                Suggested Score ({percentage:.0f}%)
            </div>
        </div>
        """, unsafe_allow_html=True)


def display_category_results(result: GradingResult):
    """Display detailed category results."""
    st.subheader("📊 Rubric Breakdown")

    for category in result.category_results:
        pct = (category.points_suggested / category.points_possible * 100) if category.points_possible > 0 else 0

        if pct >= 80:
            color = "category-pass"
        elif pct >= 60:
            color = "category-partial"
        else:
            color = "category-fail"

        with st.expander(
            f"**{category.name}** — {category.points_suggested:.1f}/{category.points_possible:.0f} pts ({pct:.0f}%)",
            expanded=False
        ):
            # Progress bar
            st.progress(pct / 100)

            # Checks table
            for check in category.checks:
                emoji = status_to_emoji(check.status)
                st.markdown(
                    f"{emoji} **{check.name}**: {check.points_earned:.1f}/{check.points_possible:.1f} pts — _{check.details}_"
                )

            # Feedback
            if category.feedback:
                st.info(f"💡 {category.feedback}")


def display_plo_summary(result: GradingResult):
    """Display PLO competency summary."""
    if not result.plo_categories:
        return

    st.subheader("🎯 PLO Competency Summary")

    for plo in result.plo_categories:
        st.markdown(f"### {plo.code}: {plo.name}")

        cols = st.columns(len(plo.competencies))
        for i, comp in enumerate(plo.competencies):
            with cols[i]:
                stars = rating_to_stars(comp.rating)
                st.markdown(f"""
                <div style="text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 0.5rem;">
                    <div style="font-size: 1.5rem;">{stars}</div>
                    <div style="font-size: 0.9rem; font-weight: bold; margin-top: 0.5rem;">
                        {comp.name.split()[-1] if len(comp.name.split()) > 3 else comp.name}
                    </div>
                </div>
                """, unsafe_allow_html=True)


def display_ai_feedback(result: GradingResult):
    """Display AI-generated feedback."""
    ai = result.ai_analysis

    if not any([ai.overall_feedback, ai.strengths, ai.areas_for_improvement]):
        return

    st.subheader("🤖 AI Analysis")

    if ai.overall_feedback:
        st.markdown(f"**Overall Assessment:** {ai.overall_feedback}")

    col1, col2 = st.columns(2)

    with col1:
        if ai.strengths:
            st.markdown("**✨ Strengths:**")
            for s in ai.strengths[:5]:
                st.markdown(f"- {s}")

    with col2:
        if ai.areas_for_improvement:
            st.markdown("**📈 Areas for Improvement:**")
            for i in ai.areas_for_improvement[:5]:
                st.markdown(f"- {i}")

    if ai.designer_coder_balance:
        st.info(f"**Designer-Coder Balance:** {ai.designer_coder_balance}")


def display_screenshots(result: GradingResult):
    """Display captured screenshots."""
    if not result.screenshots:
        return

    st.subheader("📸 Captured Screenshots")

    cols = st.columns(len(result.screenshots))
    for i, screenshot in enumerate(result.screenshots):
        with cols[i]:
            try:
                img = Image.open(screenshot.path)
                st.image(img, caption=f"{screenshot.label.title()} ({screenshot.viewport_width}px)", use_container_width=True)
            except Exception:
                st.warning(f"Could not load {screenshot.label} screenshot")


def run_grading(
    url: str,
    student_name: str,
    api_key: str,
    figma_desktop: Optional[bytes],
    figma_mobile: Optional[bytes],
    skip_ai: bool,
) -> GradingResult:
    """Run the grading process."""
    # Create temp directory for outputs
    output_dir = Path(tempfile.mkdtemp())

    # Save Figma images if provided
    figma_desktop_path = None
    figma_mobile_path = None

    if figma_desktop:
        figma_desktop_path = output_dir / "figma_desktop.png"
        figma_desktop_path.write_bytes(figma_desktop)

    if figma_mobile:
        figma_mobile_path = output_dir / "figma_mobile.png"
        figma_mobile_path.write_bytes(figma_mobile)

    # Initialize grader
    grader = Grader(
        output_dir=output_dir,
        anthropic_api_key=api_key if api_key else None,
        skip_ai=skip_ai or not api_key,
    )

    # Run grading
    result = asyncio.run(
        grader.grade_url(
            url,
            student_name=student_name,
            figma_desktop=figma_desktop_path,
            figma_mobile=figma_mobile_path,
        )
    )

    return result


def main():
    """Main Streamlit application."""
    # Load settings
    if "settings" not in st.session_state:
        st.session_state.settings = load_settings()

    if "grading_result" not in st.session_state:
        st.session_state.grading_result = None

    # Header
    st.markdown('<div class="main-header">📝 Tech Doc Grader</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Assist-mode autograder for technical documentation websites</div>', unsafe_allow_html=True)

    # Sidebar for settings
    with st.sidebar:
        st.header("⚙️ Settings")

        # API Key
        st.subheader("API Configuration")
        api_key = st.text_input(
            "Anthropic API Key",
            value=st.session_state.settings.get("api_key", ""),
            type="password",
            help="Required for AI-powered feedback. Get one at console.anthropic.com",
        )
        st.session_state.settings["api_key"] = api_key

        skip_ai = st.checkbox(
            "Skip AI Analysis",
            value=False,
            help="Faster grading without AI feedback",
        )

        st.divider()

        # Rubric Weight Sliders
        st.subheader("📊 Rubric Weights")
        st.caption("Adjust point distribution (must total 100)")

        weights = st.session_state.settings.get("rubric_weights", {})

        new_weights = {}
        new_weights["html_structure"] = st.slider(
            "HTML Structure", 0, 40, weights.get("html_structure", 20),
            help="Semantic tags, proper hierarchy, accessibility"
        )
        new_weights["desktop_layout"] = st.slider(
            "Desktop Layout", 0, 40, weights.get("desktop_layout", 25),
            help="Sidebar + flexbox, matches design, decorative elements"
        )
        new_weights["mobile_responsive"] = st.slider(
            "Mobile Responsive", 0, 40, weights.get("mobile_responsive", 20),
            help="Media query, stacked layout, functional nav"
        )
        new_weights["visual_design"] = st.slider(
            "Visual Design", 0, 30, weights.get("visual_design", 15),
            help="Typography, colors, spacing match Figma"
        )
        new_weights["case_study"] = st.slider(
            "Case Study", 0, 20, weights.get("case_study", 10),
            help="Complete reflections, thoughtful analysis"
        )
        new_weights["deployment"] = st.slider(
            "Deployment", 0, 20, weights.get("deployment", 10),
            help="Live site, clean code, GitHub repo"
        )

        total_weight = sum(new_weights.values())
        if total_weight != 100:
            st.warning(f"⚠️ Weights total {total_weight}, should be 100")
        else:
            st.success("✅ Weights total 100")

        st.session_state.settings["rubric_weights"] = new_weights

        # Save settings button
        if st.button("💾 Save Settings"):
            save_settings(st.session_state.settings)
            st.success("Settings saved!")

    # Main content area
    tab1, tab2 = st.tabs(["🎯 Grade Submission", "📄 View Report"])

    with tab1:
        # Input section
        col1, col2 = st.columns([2, 1])

        with col1:
            st.subheader("🔗 Student Submission")

            url = st.text_input(
                "Live Site URL",
                placeholder="https://student-project.netlify.app",
                help="The deployed website URL to grade",
            )

            student_name = st.text_input(
                "Student Name (optional)",
                placeholder="Jane Doe",
            )

        with col2:
            st.subheader("🎨 Figma Reference")
            st.caption("Optional: Compare against design")

            figma_desktop = st.file_uploader(
                "Desktop Design",
                type=["png", "jpg", "jpeg"],
                help="Figma screenshot at 1440px",
                key="figma_desktop",
            )

            figma_mobile = st.file_uploader(
                "Mobile Design",
                type=["png", "jpg", "jpeg"],
                help="Figma screenshot at 400px",
                key="figma_mobile",
            )

        # Display uploaded Figma images
        if figma_desktop or figma_mobile:
            st.subheader("📎 Uploaded Figma Designs")
            img_cols = st.columns(2)

            if figma_desktop:
                with img_cols[0]:
                    st.image(figma_desktop, caption="Desktop Reference", use_container_width=True)

            if figma_mobile:
                with img_cols[1]:
                    st.image(figma_mobile, caption="Mobile Reference", use_container_width=True)

        st.divider()

        # Grade button
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            grade_button = st.button(
                "🚀 Grade Submission",
                type="primary",
                use_container_width=True,
                disabled=not url,
            )

        if grade_button and url:
            with st.spinner("Analyzing submission... This may take a minute."):
                try:
                    # Read file contents if uploaded
                    desktop_bytes = figma_desktop.read() if figma_desktop else None
                    mobile_bytes = figma_mobile.read() if figma_mobile else None

                    result = run_grading(
                        url=url,
                        student_name=student_name or "Student",
                        api_key=api_key,
                        figma_desktop=desktop_bytes,
                        figma_mobile=mobile_bytes,
                        skip_ai=skip_ai,
                    )

                    st.session_state.grading_result = result
                    st.success("✅ Grading complete!")

                except Exception as e:
                    st.error(f"❌ Error during grading: {str(e)}")
                    st.exception(e)

        # Display results if available
        if st.session_state.grading_result:
            result = st.session_state.grading_result

            st.divider()

            # Score card
            display_score_card(result)

            st.divider()

            # Category breakdown
            display_category_results(result)

            st.divider()

            # PLO Summary
            display_plo_summary(result)

            st.divider()

            # AI Feedback
            display_ai_feedback(result)

            # Screenshots
            display_screenshots(result)

            # Errors
            if result.errors:
                st.subheader("⚠️ Errors")
                for error in result.errors:
                    st.warning(error)

    with tab2:
        if st.session_state.grading_result:
            result = st.session_state.grading_result

            # Generate markdown report
            from tech_doc_grader.reporters.report_generator import ReportGenerator
            generator = ReportGenerator()
            report = generator.generate(result)

            st.subheader("📄 Markdown Report")
            st.caption("Copy this to paste into Canvas")

            # Download button
            st.download_button(
                "📥 Download Report",
                data=report,
                file_name=f"grading_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
            )

            # Display report
            st.code(report, language="markdown")
        else:
            st.info("Grade a submission to see the report here.")


if __name__ == "__main__":
    main()
