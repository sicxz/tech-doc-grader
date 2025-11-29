"""File handler for uploaded student submissions (ZIP files or folders)."""

import zipfile
from pathlib import Path
import tempfile
import shutil

from ..models import FetchedContent, ScreenshotCapture


class FileHandler:
    """Handles uploaded student submissions from files."""

    def __init__(self, output_dir: Path | None = None):
        self.output_dir = output_dir or Path("./grading_output")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def process(self, file_path: Path) -> FetchedContent:
        """Process an uploaded file or directory."""
        if file_path.is_dir():
            return self._process_directory(file_path)
        elif file_path.suffix.lower() == ".zip":
            return self._process_zip(file_path)
        else:
            return FetchedContent(
                html_content="",
                css_content="",
                errors=[f"Unsupported file type: {file_path.suffix}"],
            )

    def _process_directory(self, dir_path: Path) -> FetchedContent:
        """Process a directory containing student files."""
        errors: list[str] = []

        # Find index.html
        html_content = ""
        index_path = dir_path / "index.html"
        if not index_path.exists():
            # Try to find any HTML file
            html_files = list(dir_path.glob("*.html"))
            if html_files:
                index_path = html_files[0]
            else:
                errors.append("No index.html or HTML files found")

        if index_path.exists():
            html_content = index_path.read_text(encoding="utf-8", errors="ignore")

        # Find and combine CSS files
        css_content = self._collect_css(dir_path)

        # Find case study
        case_study_html = self._find_case_study(dir_path)

        # Look for screenshots
        screenshots = self._find_screenshots(dir_path)

        return FetchedContent(
            html_content=html_content,
            css_content=css_content,
            case_study_html=case_study_html,
            screenshots=screenshots,
            errors=errors,
        )

    def _process_zip(self, zip_path: Path) -> FetchedContent:
        """Extract and process a ZIP file."""
        # Create temp directory for extraction
        temp_dir = Path(tempfile.mkdtemp())

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(temp_dir)

            # Check if files are in a subdirectory
            contents = list(temp_dir.iterdir())
            if len(contents) == 1 and contents[0].is_dir():
                extract_dir = contents[0]
            else:
                extract_dir = temp_dir

            result = self._process_directory(extract_dir)

            # Copy any found screenshots to output directory
            for screenshot in result.screenshots:
                src = Path(screenshot.path)
                if src.exists():
                    dst = self.output_dir / src.name
                    shutil.copy2(src, dst)
                    screenshot.path = str(dst)

            return result

        except zipfile.BadZipFile:
            return FetchedContent(
                html_content="",
                css_content="",
                errors=["Invalid ZIP file"],
            )
        finally:
            # Clean up temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _collect_css(self, dir_path: Path) -> str:
        """Collect all CSS from a directory."""
        css_parts: list[str] = []

        # Find all CSS files
        css_files = list(dir_path.rglob("*.css"))

        for css_file in css_files:
            try:
                content = css_file.read_text(encoding="utf-8", errors="ignore")
                relative_path = css_file.relative_to(dir_path)
                css_parts.append(f"/* From: {relative_path} */\n{content}")
            except Exception:
                pass

        return "\n\n".join(css_parts)

    def _find_case_study(self, dir_path: Path) -> str | None:
        """Find and read case study HTML file."""
        possible_names = [
            "case-study.html",
            "case_study.html",
            "casestudy.html",
            "case-study/index.html",
        ]

        for name in possible_names:
            case_path = dir_path / name
            if case_path.exists():
                return case_path.read_text(encoding="utf-8", errors="ignore")

        # Search recursively
        for html_file in dir_path.rglob("*.html"):
            if "case" in html_file.name.lower():
                return html_file.read_text(encoding="utf-8", errors="ignore")

        return None

    def _find_screenshots(self, dir_path: Path) -> list[ScreenshotCapture]:
        """Find any screenshot images in the directory."""
        screenshots: list[ScreenshotCapture] = []

        image_extensions = {".png", ".jpg", ".jpeg", ".webp"}

        for img_file in dir_path.rglob("*"):
            if img_file.suffix.lower() in image_extensions:
                name_lower = img_file.name.lower()

                # Try to determine viewport from filename
                if "desktop" in name_lower or "1440" in name_lower:
                    screenshots.append(
                        ScreenshotCapture(
                            viewport_width=1440,
                            viewport_height=900,
                            path=str(img_file),
                            label="desktop",
                        )
                    )
                elif "mobile" in name_lower or "400" in name_lower or "375" in name_lower:
                    screenshots.append(
                        ScreenshotCapture(
                            viewport_width=400,
                            viewport_height=800,
                            path=str(img_file),
                            label="mobile",
                        )
                    )

        return screenshots


def process_file(file_path: Path, output_dir: Path | None = None) -> FetchedContent:
    """Convenience function to process a file."""
    handler = FileHandler(output_dir)
    return handler.process(file_path)
