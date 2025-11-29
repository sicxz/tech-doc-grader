"""PLO mapper for converting results to Program Learning Outcome assessments."""

from pathlib import Path
from typing import Any

import yaml

from ..models import (
    PLOCategory,
    PLOCompetency,
    PLORating,
    CategoryResult,
    AIAnalysisResult,
)


class PLOMapper:
    """Maps grading results to Program Learning Outcomes."""

    def __init__(self, plo_config_path: Path | None = None):
        if plo_config_path is None:
            plo_config_path = Path(__file__).parent.parent.parent.parent / "config" / "plo_mapping.yaml"

        with open(plo_config_path) as f:
            self.config = yaml.safe_load(f)

        self.thresholds = self.config.get("rating_thresholds", {
            "exemplary": 0.90,
            "proficient": 0.75,
            "developing": 0.60,
            "beginning": 0.40,
            "not_demonstrated": 0,
        })

    def map_results(
        self,
        category_results: list[CategoryResult],
        ai_results: AIAnalysisResult,
    ) -> list[PLOCategory]:
        """Map grading results to PLO categories."""
        plo_categories: list[PLOCategory] = []

        # Create lookup for category results
        category_lookup = {
            self._normalize_name(cr.name): cr for cr in category_results
        }

        for plo_config in self.config.get("plo_categories", []):
            plo_category = self._map_plo_category(
                plo_config, category_lookup, ai_results
            )
            plo_categories.append(plo_category)

        return plo_categories

    def map_course_philosophy(
        self,
        category_results: list[CategoryResult],
        ai_results: AIAnalysisResult,
    ) -> list[PLOCompetency]:
        """Map results to course philosophy alignment."""
        philosophy_results: list[PLOCompetency] = []

        category_lookup = {
            self._normalize_name(cr.name): cr for cr in category_results
        }

        for philosophy in self.config.get("course_philosophy", []):
            competency = self._evaluate_philosophy(
                philosophy, category_lookup, ai_results
            )
            philosophy_results.append(competency)

        return philosophy_results

    def _map_plo_category(
        self,
        plo_config: dict,
        category_lookup: dict[str, CategoryResult],
        ai_results: AIAnalysisResult,
    ) -> PLOCategory:
        """Map a single PLO category."""
        competencies: list[PLOCompetency] = []

        for comp_config in plo_config.get("competencies", []):
            competency = self._evaluate_competency(
                comp_config, category_lookup, ai_results
            )
            competencies.append(competency)

        return PLOCategory(
            code=plo_config["code"],
            name=plo_config["name"],
            competencies=competencies,
        )

    def _evaluate_competency(
        self,
        config: dict,
        category_lookup: dict[str, CategoryResult],
        ai_results: AIAnalysisResult,
    ) -> PLOCompetency:
        """Evaluate a single competency."""
        evidence_sources = config.get("evidence_sources", [])
        evidence: list[str] = []
        scores: list[float] = []

        for source in evidence_sources:
            score, evidence_text = self._get_evidence(
                source, category_lookup, ai_results
            )
            if score is not None:
                scores.append(score)
            if evidence_text:
                evidence.append(evidence_text)

        # Calculate weighted average
        if scores:
            avg_score = sum(scores) / len(scores)
            rating = self._score_to_rating(avg_score)
        else:
            rating = PLORating.NOT_DEMONSTRATED

        return PLOCompetency(
            name=config["name"],
            description=config["description"],
            rating=rating,
            evidence=evidence,
        )

    def _get_evidence(
        self,
        source: str,
        category_lookup: dict[str, CategoryResult],
        ai_results: AIAnalysisResult,
    ) -> tuple[float | None, str]:
        """Get evidence from a specific source."""
        # Handle wildcard sources like "html_structure.*"
        if source.endswith(".*"):
            category_name = source[:-2].replace("_", " ").title()
            normalized = self._normalize_name(category_name)

            # Try to find matching category
            for key, result in category_lookup.items():
                if normalized in key or key in normalized:
                    score = result.points_suggested / result.points_possible if result.points_possible > 0 else 0
                    return score, f"{result.name}: {result.points_suggested}/{result.points_possible} pts"

            return None, ""

        # Handle specific criterion sources
        if "." in source:
            category_part, criterion_part = source.rsplit(".", 1)
            category_name = category_part.replace("_", " ").title()

            for key, result in category_lookup.items():
                if self._normalize_name(category_name) in key:
                    for check in result.checks:
                        if self._normalize_name(criterion_part) in self._normalize_name(check.name):
                            score = check.points_earned / check.points_possible if check.points_possible > 0 else 0
                            status_emoji = "✓" if check.status.value == "pass" else "✗"
                            return score, f"{status_emoji} {check.name}"

            return None, ""

        # Handle AI analysis sources
        if source.startswith("ai_analysis."):
            field = source.replace("ai_analysis.", "")
            value = getattr(ai_results, field, "")
            if value:
                return 0.75, value[:100]  # Assume moderate score for AI feedback
            return None, ""

        # Handle accessibility results
        if source.startswith("accessibility_result."):
            return None, ""  # Would need accessibility results passed in

        return None, ""

    def _evaluate_philosophy(
        self,
        config: dict,
        category_lookup: dict[str, CategoryResult],
        ai_results: AIAnalysisResult,
    ) -> PLOCompetency:
        """Evaluate course philosophy alignment."""
        evidence_sources = config.get("evidence_sources", [])
        evidence: list[str] = []
        scores: list[float] = []

        for source in evidence_sources:
            score, evidence_text = self._get_evidence(
                source, category_lookup, ai_results
            )
            if score is not None:
                scores.append(score)
            if evidence_text:
                evidence.append(evidence_text)

        if scores:
            avg_score = sum(scores) / len(scores)
            rating = self._score_to_rating(avg_score)
        else:
            rating = PLORating.DEVELOPING

        # Add AI designer-coder balance assessment if available
        if config["name"] == "Designer-Coder Duality" and ai_results.designer_coder_balance:
            evidence.append(ai_results.designer_coder_balance)

        return PLOCompetency(
            name=config["name"],
            description=config["description"],
            rating=rating,
            evidence=evidence,
        )

    def _score_to_rating(self, score: float) -> PLORating:
        """Convert a score (0-1) to a PLO rating."""
        if score >= self.thresholds["exemplary"]:
            return PLORating.EXEMPLARY
        elif score >= self.thresholds["proficient"]:
            return PLORating.PROFICIENT
        elif score >= self.thresholds["developing"]:
            return PLORating.DEVELOPING
        elif score >= self.thresholds["beginning"]:
            return PLORating.BEGINNING
        else:
            return PLORating.NOT_DEMONSTRATED

    def _normalize_name(self, name: str) -> str:
        """Normalize a name for comparison."""
        return name.lower().replace("_", " ").replace("-", " ").strip()


def map_to_plo(
    category_results: list[CategoryResult],
    ai_results: AIAnalysisResult,
    plo_config_path: Path | None = None,
) -> list[PLOCategory]:
    """Convenience function for PLO mapping."""
    mapper = PLOMapper(plo_config_path)
    return mapper.map_results(category_results, ai_results)
