"""Tests for the HTML analyzer."""

import pytest
from tech_doc_grader.analyzers.html_analyzer import HTMLAnalyzer


@pytest.fixture
def analyzer():
    return HTMLAnalyzer()


def test_basic_structure(analyzer):
    """Test detection of basic HTML structure elements."""
    html = """
    <!DOCTYPE html>
    <html>
    <head><title>Test</title></head>
    <body>
        <nav>Navigation</nav>
        <header>Header</header>
        <main>
            <section id="intro"><h2>Intro</h2><p>Content</p></section>
            <section id="about"><h2>About</h2><p>Content</p></section>
            <section id="features"><h2>Features</h2><p>Content</p></section>
            <section id="docs"><h2>Docs</h2><p>Content</p></section>
            <section id="contact"><h2>Contact</h2><p>Content</p></section>
        </main>
        <footer>Footer</footer>
    </body>
    </html>
    """

    result = analyzer.analyze(html)

    assert result.has_main is True
    assert result.has_nav is True
    assert result.has_header is True
    assert result.has_footer is True
    assert result.section_count == 5


def test_missing_main(analyzer):
    """Test detection of missing main element."""
    html = """
    <html>
    <body>
        <nav>Nav</nav>
        <section>Content</section>
    </body>
    </html>
    """

    result = analyzer.analyze(html)

    assert result.has_main is False
    assert "Missing <main> element" in result.raw_issues


def test_section_ids(analyzer):
    """Test detection of section IDs."""
    html = """
    <main>
        <section id="one"><h2>One</h2></section>
        <section id="two"><h2>Two</h2></section>
        <section><h2>Three (no ID)</h2></section>
    </main>
    """

    result = analyzer.analyze(html)

    assert result.section_count == 3
    assert result.sections_with_ids == 2


def test_heading_hierarchy(analyzer):
    """Test heading hierarchy validation."""
    # Valid hierarchy
    valid_html = """
    <body>
        <h1>Title</h1>
        <h2>Section</h2>
        <h3>Subsection</h3>
    </body>
    """

    result = analyzer.analyze(valid_html)
    assert result.heading_hierarchy_valid is True

    # Invalid hierarchy (skipped level)
    invalid_html = """
    <body>
        <h1>Title</h1>
        <h3>Skipped h2!</h3>
    </body>
    """

    result = analyzer.analyze(invalid_html)
    assert result.heading_hierarchy_valid is False


def test_image_alt_text(analyzer):
    """Test image alt text detection."""
    html = """
    <body>
        <img src="a.jpg" alt="Description">
        <img src="b.jpg" alt="">
        <img src="c.jpg">
    </body>
    """

    result = analyzer.analyze(html)

    assert result.images_total == 3
    assert result.images_with_alt == 1  # Only first has non-empty alt


def test_code_elements(analyzer):
    """Test detection of code elements."""
    html = """
    <body>
        <code>inline code</code>
        <pre><code>block code</code></pre>
    </body>
    """

    result = analyzer.analyze(html)

    assert result.has_code_elements is True
    assert result.code_element_count == 3  # code, pre, code inside pre


def test_lists(analyzer):
    """Test detection of list elements."""
    html = """
    <body>
        <ul><li>Item</li></ul>
        <ol><li>Item</li></ol>
    </body>
    """

    result = analyzer.analyze(html)

    assert result.has_lists is True
    assert result.list_count == 2
