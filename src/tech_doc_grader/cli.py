"""CLI interface for the Tech Doc Grader."""

import asyncio
import os
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.markdown import Markdown

from .grader import Grader
from .models import GradingResult, CheckStatus, PLORating

app = typer.Typer(
    name="tech-doc-grader",
    help="Assist-mode autograder for technical documentation websites",
    add_completion=False,
)

console = Console()


def rating_to_stars(rating: PLORating) -> str:
    """Convert PLO rating to star display."""
    stars_map = {
        PLORating.EXEMPLARY: "[green]★★★★★[/green]",
        PLORating.PROFICIENT: "[green]★★★★[/green][dim]☆[/dim]",
        PLORating.DEVELOPING: "[yellow]★★★[/yellow][dim]☆☆[/dim]",
        PLORating.BEGINNING: "[orange1]★★[/orange1][dim]☆☆☆[/dim]",
        PLORating.NOT_DEMONSTRATED: "[red]★[/red][dim]☆☆☆☆[/dim]",
    }
    return stars_map.get(rating, "[dim]☆☆☆☆☆[/dim]")


def status_to_icon(status: CheckStatus) -> str:
    """Convert check status to colored icon."""
    icons = {
        CheckStatus.PASS: "[green]✓[/green]",
        CheckStatus.FAIL: "[red]✗[/red]",
        CheckStatus.PARTIAL: "[yellow]◐[/yellow]",
        CheckStatus.SKIPPED: "[dim]○[/dim]",
    }
    return icons.get(status, "[dim]?[/dim]")


def display_results(result: GradingResult) -> None:
    """Display grading results in the terminal."""
    # Header
    console.print()
    console.print(
        Panel(
            f"[bold]Grading Report[/bold]\n"
            f"Student: {result.student_name or 'Unknown'}\n"
            f"URL: {result.submission_url or 'N/A'}",
            title="Tech Doc Grader",
            border_style="blue",
        )
    )

    # Summary Table
    total_suggested = sum(cr.points_suggested for cr in result.category_results)
    total_possible = sum(cr.points_possible for cr in result.category_results)

    summary_table = Table(title="Score Summary", show_header=True)
    summary_table.add_column("Category", style="cyan")
    summary_table.add_column("Possible", justify="right")
    summary_table.add_column("Suggested", justify="right")

    for category in result.category_results:
        color = "green" if category.points_suggested >= category.points_possible * 0.8 else (
            "yellow" if category.points_suggested >= category.points_possible * 0.6 else "red"
        )
        summary_table.add_row(
            category.name,
            str(int(category.points_possible)),
            f"[{color}]{category.points_suggested:.1f}[/{color}]",
        )

    summary_table.add_row(
        "[bold]TOTAL[/bold]",
        f"[bold]{int(total_possible)}[/bold]",
        f"[bold]{total_suggested:.1f}[/bold]",
        style="bold",
    )

    console.print(summary_table)
    console.print()

    # Detailed checks for each category
    for category in result.category_results:
        checks_table = Table(
            title=f"{category.name} ({category.points_suggested:.1f}/{category.points_possible:.0f})",
            show_header=True,
            title_style="bold cyan",
        )
        checks_table.add_column("Check", style="white")
        checks_table.add_column("Status", justify="center", width=6)
        checks_table.add_column("Points", justify="right", width=10)
        checks_table.add_column("Details", style="dim")

        for check in category.checks:
            icon = status_to_icon(check.status)
            details = check.details[:40] + "..." if len(check.details) > 40 else check.details
            checks_table.add_row(
                check.name,
                icon,
                f"{check.points_earned:.1f}/{check.points_possible:.1f}",
                details,
            )

        console.print(checks_table)
        if category.feedback:
            console.print(f"  [dim]Feedback: {category.feedback}[/dim]")
        console.print()

    # PLO Summary
    if result.plo_categories:
        console.print(Panel("[bold]PLO Competency Summary[/bold]", border_style="green"))

        for plo in result.plo_categories:
            plo_table = Table(title=f"{plo.code}: {plo.name}", show_header=True)
            plo_table.add_column("Competency")
            plo_table.add_column("Rating", justify="center")

            for comp in plo.competencies:
                stars = rating_to_stars(comp.rating)
                plo_table.add_row(comp.name, stars)

            console.print(plo_table)
            console.print()

    # AI Feedback
    if result.ai_analysis.overall_feedback:
        console.print(
            Panel(
                result.ai_analysis.overall_feedback,
                title="Overall Assessment",
                border_style="magenta",
            )
        )

    # Strengths and Improvements
    if result.ai_analysis.strengths:
        console.print("\n[green]Strengths:[/green]")
        for s in result.ai_analysis.strengths[:5]:
            console.print(f"  • {s}")

    if result.ai_analysis.areas_for_improvement:
        console.print("\n[yellow]Areas for Improvement:[/yellow]")
        for i in result.ai_analysis.areas_for_improvement[:5]:
            console.print(f"  • {i}")

    # Errors
    if result.errors:
        console.print("\n[red]Errors encountered:[/red]")
        for error in result.errors:
            console.print(f"  ⚠️ {error}")


@app.command()
def grade(
    url: Optional[str] = typer.Option(
        None,
        "--url", "-u",
        help="Live site URL to grade",
    ),
    files: Optional[Path] = typer.Option(
        None,
        "--files", "-f",
        help="Path to ZIP file or directory with student files",
    ),
    student: Optional[str] = typer.Option(
        None,
        "--student", "-s",
        help="Student name for the report",
    ),
    figma_desktop: Optional[Path] = typer.Option(
        None,
        "--figma-desktop",
        help="Path to Figma desktop screenshot for comparison",
    ),
    figma_mobile: Optional[Path] = typer.Option(
        None,
        "--figma-mobile",
        help="Path to Figma mobile screenshot for comparison",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output", "-o",
        help="Output directory for reports and screenshots",
    ),
    save_report: bool = typer.Option(
        True,
        "--save/--no-save",
        help="Save markdown report to file",
    ),
    skip_ai: bool = typer.Option(
        False,
        "--skip-ai",
        help="Skip AI analysis (faster, but less detailed feedback)",
    ),
    quiet: bool = typer.Option(
        False,
        "--quiet", "-q",
        help="Suppress terminal output",
    ),
):
    """
    Grade a student's technical documentation website.

    Provide either a URL (--url) or files (--files) to grade.

    Examples:
        tech-doc-grader grade --url "https://student-site.netlify.app"
        tech-doc-grader grade --files ./submission.zip --student "John Doe"
        tech-doc-grader grade --url "..." --figma-desktop ./figma-desktop.png
    """
    if not url and not files:
        console.print("[red]Error: Either --url or --files must be provided[/red]")
        raise typer.Exit(1)

    if url and files:
        console.print("[yellow]Warning: Both URL and files provided. Using URL.[/yellow]")

    # Get API key from environment
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key and not skip_ai:
        console.print(
            "[yellow]Warning: ANTHROPIC_API_KEY not set. AI analysis will be skipped.[/yellow]"
        )
        skip_ai = True

    # Initialize grader
    output_dir = output or Path("./grading_output")
    grader = Grader(
        output_dir=output_dir,
        anthropic_api_key=api_key,
        skip_ai=skip_ai,
    )

    # Run grading with progress indicator
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Grading submission...", total=None)

        try:
            if url:
                result = asyncio.run(
                    grader.grade_url(
                        url,
                        student_name=student,
                        figma_desktop=figma_desktop,
                        figma_mobile=figma_mobile,
                    )
                )
            else:
                result = grader.grade_files(
                    files,
                    student_name=student,
                    figma_desktop=figma_desktop,
                    figma_mobile=figma_mobile,
                )
        except Exception as e:
            console.print(f"[red]Error during grading: {e}[/red]")
            raise typer.Exit(1)

    # Display results
    if not quiet:
        display_results(result)

    # Save report
    if save_report:
        report_path = grader.save_report(result)
        console.print(f"\n[green]Report saved to: {report_path}[/green]")

    # Return score summary
    total = sum(cr.points_suggested for cr in result.category_results)
    console.print(f"\n[bold]Suggested Score: {total:.1f}/100[/bold]")


@app.command()
def version():
    """Show version information."""
    from . import __version__
    console.print(f"Tech Doc Grader v{__version__}")


@app.command()
def init():
    """Initialize configuration files in current directory."""
    import shutil
    from importlib.resources import files

    config_dir = Path("./config")
    config_dir.mkdir(exist_ok=True)

    # Copy default config files
    source_config = Path(__file__).parent.parent.parent / "config"

    if source_config.exists():
        for config_file in source_config.glob("*.yaml"):
            dest = config_dir / config_file.name
            if not dest.exists():
                shutil.copy(config_file, dest)
                console.print(f"[green]Created: {dest}[/green]")
            else:
                console.print(f"[yellow]Skipped (exists): {dest}[/yellow]")

    console.print("\n[bold]Configuration initialized![/bold]")
    console.print("Edit config/rubric.yaml to customize grading criteria.")
    console.print("Edit config/plo_mapping.yaml to customize PLO mappings.")


if __name__ == "__main__":
    app()
