# Tech Doc Grader

An **assist-mode autograder** for evaluating student technical documentation websites. Designed for the Code & Design curriculum's p3.2 Certification Project.

## Features

- **Web App UI** - Clean visual interface with drag-and-drop support
- **URL-based grading** (primary) - Analyze live deployed sites using Playwright
- **File upload support** (fallback) - Grade from ZIP files or directories
- **Assist mode** - AI suggests scores; instructor makes final decisions
- **Adjustable weights** - Customize rubric point distribution with sliders
- **PLO mapping** - Automatic competency assessment aligned to course objectives
- **Figma comparison** - Drag-and-drop Figma screenshots for visual comparison
- **Rich CLI** - Beautiful terminal output with detailed feedback

## Installation

```bash
# Clone the repository
git clone https://github.com/your-org/tech-doc-grader.git
cd tech-doc-grader

# Install dependencies
pip install -e .

# Install Playwright browsers
playwright install chromium
```

## Quick Start

### Web App (Recommended)

The easiest way to use Tech Doc Grader is through the web interface:

```bash
# Launch the web app
python run_app.py

# Or use streamlit directly
streamlit run src/tech_doc_grader/app/streamlit_app.py
```

Then open http://localhost:8501 in your browser.

![Web App Screenshot](docs/screenshot.png)

**Web App Features:**
- Paste student URL and click "Grade"
- Drag-and-drop Figma screenshots for comparison
- Adjust rubric weights with sliders
- Enter API key in sidebar (saved locally)
- Download markdown report for Canvas

### CLI Usage

```bash
# Grade from a live URL
tech-doc-grader grade --url "https://student-site.netlify.app"

# Grade with student name
tech-doc-grader grade --url "https://example.com" --student "Jane Doe"

# Grade from uploaded files
tech-doc-grader grade --files ./submission.zip --student "John Smith"

# Compare against Figma designs
tech-doc-grader grade --url "https://example.com" \
  --figma-desktop ./figma-desktop.png \
  --figma-mobile ./figma-mobile.png

# Skip AI analysis (faster, no API key required)
tech-doc-grader grade --url "https://example.com" --skip-ai
```

## Configuration

### Environment Variables

```bash
# Required for AI-powered feedback
export ANTHROPIC_API_KEY="your-api-key"
```

### Customize Rubric

Edit `config/rubric.yaml` to adjust grading criteria and point values.

### Customize PLO Mapping

Edit `config/plo_mapping.yaml` to align with your course's Program Learning Outcomes.

## Output

The grader produces:

1. **Terminal output** - Rich formatted results with tables and colors
2. **Markdown report** - Detailed report saved to `grading_output/`
3. **Screenshots** - Captured at 1440px (desktop) and 400px (mobile)

### Sample Report Structure

```markdown
# Grading Report: Student Name

## Summary
**Suggested Score:** 85/100 points

| Category | Points | Suggested |
|----------|--------|-----------|
| HTML Structure | 20 | 18 |
| Desktop Layout | 25 | 23 |
| Mobile Responsive | 20 | 17 |
| Visual Design | 15 | 13 |
| Case Study | 10 | 8 |
| Deployment | 10 | 6 |

## Rubric Analysis
[Detailed checks for each category...]

## PLO Competency Summary
### PLO-1: Visual Vocabulary
| Competency | Rating | Evidence |
|------------|--------|----------|
| Apply Graphic Design Principles | ⭐⭐⭐⭐☆ | ... |

### PLO-2: Technical Skills
...

## Instructor Notes
[Space for instructor feedback]
```

## Grading Criteria

The rubric evaluates 100 points across 6 categories:

| Category | Points | Focus |
|----------|--------|-------|
| HTML Structure | 20 | Semantic tags, hierarchy, accessibility |
| Desktop Layout | 25 | Flexbox, sidebar, decorative elements |
| Mobile Responsive | 20 | Media queries, layout transformation |
| Visual Design | 15 | Typography, colors, spacing |
| Case Study | 10 | Reflections, analysis depth |
| Deployment | 10 | Live site, GitHub repo |

## PLO Alignment

Results are mapped to course Program Learning Outcomes:

### PLO-1: Visual Vocabulary
- Apply Graphic Design Principles to Web Interfaces
- Understand Web as Dynamic Platform
- Design for Accessibility and Inclusivity

### PLO-2: Technical Skills
- Develop Proficiency in HTML and CSS
- Implement Responsive Design Principles
- Utilize Version Control and Web Technologies

## Architecture

```
src/tech_doc_grader/
├── app/                # Streamlit web application
│   └── streamlit_app.py
├── cli.py              # Rich CLI interface
├── grader.py           # Main orchestrator
├── models.py           # Pydantic data models
├── fetchers/           # URL and file input handlers
├── analyzers/          # HTML, CSS, responsive, accessibility, AI
├── comparators/        # Figma screenshot comparison
├── mappers/            # Rubric and PLO mapping
└── reporters/          # Markdown report generation
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Type checking
mypy src/

# Linting
ruff check src/
```

## Canvas Integration

While direct Canvas API integration is not included by default, the generated Markdown reports are formatted for easy copy/paste into Canvas SpeedGrader.

**Note:** Canvas API integration is possible for direct feedback posting. See `config/` for extension points.

## License

MIT

## Credits

Developed for the [Code & Design](https://code-and-design.org) curriculum.

Built with:
- [Streamlit](https://streamlit.io/) - Web application framework
- [Playwright](https://playwright.dev/) - Browser automation
- [Claude API](https://anthropic.com) - AI-powered feedback
- [Rich](https://github.com/Textualize/rich) - Terminal formatting
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) - HTML parsing
