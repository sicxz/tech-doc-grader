#!/usr/bin/env python3
"""Launch the Tech Doc Grader Streamlit app."""

import subprocess
import sys
from pathlib import Path


def main():
    """Run the Streamlit app."""
    app_path = Path(__file__).parent / "src" / "tech_doc_grader" / "app" / "streamlit_app.py"

    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(app_path),
        "--server.headless", "true",
        "--browser.gatherUsageStats", "false",
    ])


if __name__ == "__main__":
    main()
