"""Tests for the CSS analyzer."""

import pytest
from tech_doc_grader.analyzers.css_analyzer import CSSAnalyzer


@pytest.fixture
def analyzer():
    return CSSAnalyzer()


def test_flexbox_detection(analyzer):
    """Test detection of Flexbox usage."""
    css = """
    .container {
        display: flex;
        flex-direction: row;
    }
    .sidebar {
        display: flex;
    }
    """

    result = analyzer.analyze(css)

    assert result.uses_flexbox is True
    assert result.flexbox_count == 2


def test_grid_detection(analyzer):
    """Test detection of CSS Grid usage."""
    css = """
    .grid-container {
        display: grid;
        grid-template-columns: 1fr 1fr;
    }
    """

    result = analyzer.analyze(css)

    assert result.uses_grid is True


def test_media_query_detection(analyzer):
    """Test detection of media queries."""
    css = """
    @media (max-width: 640px) {
        .sidebar {
            display: none;
        }
    }
    @media (max-width: 768px) {
        .content {
            width: 100%;
        }
    }
    """

    result = analyzer.analyze(css)

    assert result.has_media_queries is True
    assert "640" in result.media_query_breakpoints
    assert result.has_640px_breakpoint is True


def test_position_absolute_count(analyzer):
    """Test counting position: absolute declarations."""
    css = """
    .decorative-1 { position: absolute; top: 0; }
    .decorative-2 { position: absolute; left: 0; }
    .decorative-3 { position: absolute; right: 0; }
    .decorative-4 { position: absolute; bottom: 0; }
    .decorative-5 { position: absolute; }
    """

    result = analyzer.analyze(css)

    assert result.position_absolute_count == 5


def test_sticky_nav_detection(analyzer):
    """Test detection of sticky/fixed positioning."""
    # Sticky
    css_sticky = "nav { position: sticky; top: 0; }"
    result = analyzer.analyze(css_sticky)
    assert result.has_sticky_nav is True

    # Fixed
    css_fixed = "nav { position: fixed; top: 0; }"
    result = analyzer.analyze(css_fixed)
    assert result.has_sticky_nav is True


def test_css_variables(analyzer):
    """Test detection of CSS custom properties."""
    css = """
    :root {
        --primary-color: #333;
        --secondary-color: #666;
        --font-size-base: 16px;
    }
    body {
        color: var(--primary-color);
    }
    """

    result = analyzer.analyze(css)

    assert result.uses_css_variables is True
    assert result.css_variable_count == 3


def test_google_fonts_detection(analyzer):
    """Test detection of Google Fonts."""
    # CSS @import
    css_import = '@import url("https://fonts.googleapis.com/css2?family=Roboto");'
    result = analyzer.analyze(css_import)
    assert result.has_google_fonts is True

    # HTML link (via html_content parameter)
    css = "body { font-family: Roboto; }"
    html = '<link href="https://fonts.googleapis.com/css2?family=Roboto" rel="stylesheet">'
    result = analyzer.analyze(css, html)
    assert result.has_google_fonts is True


def test_missing_requirements(analyzer):
    """Test detection of missing requirements."""
    css = """
    body {
        margin: 0;
        padding: 0;
    }
    """

    result = analyzer.analyze(css)

    assert result.uses_flexbox is False
    assert result.has_media_queries is False
    assert "No Flexbox" in result.raw_issues[0]
    assert "No media queries" in result.raw_issues[1]


def test_decorative_vs_nav_absolute_positioning(analyzer):
    """Test that nav-related absolute positioning is not counted as decorative."""
    css = """
    /* Nav elements should NOT count as decorative */
    .nav-dropdown { position: absolute; top: 100%; }
    .menu-toggle { position: absolute; right: 10px; }
    .hamburger { position: absolute; }
    .sidebar-close { position: absolute; }
    .modal-overlay { position: absolute; }

    /* These SHOULD count as decorative */
    .decorative-circle { position: absolute; border-radius: 50%; }
    .section-icon { position: absolute; width: 50px; height: 50px; }
    section::before { position: absolute; content: ''; background: #fff; }
    .blob { position: absolute; opacity: 0.5; }
    .accent-shape { position: absolute; transform: rotate(45deg); }
    """

    result = analyzer.analyze(css)

    # Should count 5 decorative elements, not 10 total
    assert result.position_absolute_count == 5


def test_decorative_with_section_keyword(analyzer):
    """Test that section-related elements are counted as decorative."""
    css = """
    .section-decoration { position: absolute; width: 100px; }
    section .icon { position: absolute; height: 40px; }
    """

    result = analyzer.analyze(css)

    # Both should count as decorative
    assert result.position_absolute_count >= 2
