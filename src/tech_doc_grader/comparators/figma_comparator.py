"""Figma screenshot comparator for visual fidelity analysis."""

from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim


class FigmaComparator:
    """Compares student screenshots against Figma design references."""

    def __init__(self):
        self.resize_width = 800  # Standardize comparison size

    def compare(
        self,
        student_screenshot: str | Path,
        figma_screenshot: str | Path,
    ) -> dict:
        """Compare a student screenshot against a Figma reference."""
        try:
            student_img = Image.open(student_screenshot)
            figma_img = Image.open(figma_screenshot)

            # Resize both to same width for fair comparison
            student_resized = self._resize_to_width(student_img, self.resize_width)
            figma_resized = self._resize_to_width(figma_img, self.resize_width)

            # Match heights (crop or pad)
            student_arr, figma_arr = self._match_dimensions(
                student_resized, figma_resized
            )

            # Calculate similarity metrics
            similarity_score = self._calculate_similarity(student_arr, figma_arr)

            # Generate detailed comparison
            comparison = {
                "similarity_score": similarity_score,
                "similarity_percentage": round(similarity_score * 100, 1),
                "rating": self._score_to_rating(similarity_score),
                "student_dimensions": student_img.size,
                "figma_dimensions": figma_img.size,
            }

            return comparison

        except Exception as e:
            return {
                "error": str(e),
                "similarity_score": 0,
                "similarity_percentage": 0,
                "rating": "Unable to compare",
            }

    def compare_both_viewports(
        self,
        desktop_student: str | Path | None,
        desktop_figma: str | Path | None,
        mobile_student: str | Path | None,
        mobile_figma: str | Path | None,
    ) -> dict:
        """Compare both desktop and mobile viewports."""
        results = {
            "desktop": None,
            "mobile": None,
            "overall_score": 0,
            "overall_rating": "Not compared",
        }

        scores = []

        if desktop_student and desktop_figma:
            desktop_result = self.compare(desktop_student, desktop_figma)
            results["desktop"] = desktop_result
            if "error" not in desktop_result:
                scores.append(desktop_result["similarity_score"])

        if mobile_student and mobile_figma:
            mobile_result = self.compare(mobile_student, mobile_figma)
            results["mobile"] = mobile_result
            if "error" not in mobile_result:
                scores.append(mobile_result["similarity_score"])

        if scores:
            overall = sum(scores) / len(scores)
            results["overall_score"] = overall
            results["overall_rating"] = self._score_to_rating(overall)

        return results

    def _resize_to_width(self, img: Image.Image, width: int) -> Image.Image:
        """Resize image to specified width while maintaining aspect ratio."""
        ratio = width / img.width
        new_height = int(img.height * ratio)
        return img.resize((width, new_height), Image.Resampling.LANCZOS)

    def _match_dimensions(
        self,
        img1: Image.Image,
        img2: Image.Image,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Match dimensions of two images for comparison."""
        # Convert to grayscale for SSIM comparison
        img1_gray = img1.convert("L")
        img2_gray = img2.convert("L")

        # Use the smaller height
        min_height = min(img1_gray.height, img2_gray.height)

        # Crop both to the same height (from top)
        img1_cropped = img1_gray.crop((0, 0, img1_gray.width, min_height))
        img2_cropped = img2_gray.crop((0, 0, img2_gray.width, min_height))

        # Ensure same width
        if img1_cropped.width != img2_cropped.width:
            target_width = min(img1_cropped.width, img2_cropped.width)
            img1_cropped = img1_cropped.resize(
                (target_width, min_height), Image.Resampling.LANCZOS
            )
            img2_cropped = img2_cropped.resize(
                (target_width, min_height), Image.Resampling.LANCZOS
            )

        return np.array(img1_cropped), np.array(img2_cropped)

    def _calculate_similarity(
        self,
        img1_arr: np.ndarray,
        img2_arr: np.ndarray,
    ) -> float:
        """Calculate structural similarity between two images."""
        # Use SSIM (Structural Similarity Index)
        try:
            score, _ = ssim(img1_arr, img2_arr, full=True)
            return max(0, min(1, score))  # Clamp to 0-1
        except Exception:
            # Fall back to simple pixel comparison
            diff = np.abs(img1_arr.astype(float) - img2_arr.astype(float))
            max_diff = 255.0
            similarity = 1 - (np.mean(diff) / max_diff)
            return max(0, min(1, similarity))

    def _score_to_rating(self, score: float) -> str:
        """Convert similarity score to a descriptive rating."""
        if score >= 0.85:
            return "Excellent - Very close to design"
        elif score >= 0.70:
            return "Good - Minor differences from design"
        elif score >= 0.55:
            return "Fair - Noticeable differences from design"
        elif score >= 0.40:
            return "Needs Work - Significant differences from design"
        else:
            return "Major Revision Needed - Does not match design"


def compare_to_figma(
    student_screenshot: str | Path,
    figma_screenshot: str | Path,
) -> dict:
    """Convenience function for Figma comparison."""
    comparator = FigmaComparator()
    return comparator.compare(student_screenshot, figma_screenshot)
