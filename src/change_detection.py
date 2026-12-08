from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ChangeAnalysis:
    times_seconds: np.ndarray
    activity_scores: np.ndarray
    threshold: float
    event_indices: np.ndarray
    event_count: int
    peak_score: float


def analyze_change_scores(
    change_scores: list[float],
    fps: float,
    sensitivity: float = 3.0,
) -> ChangeAnalysis:
    scores = np.asarray(change_scores, dtype=np.float64)
    if scores.ndim != 1 or scores.size == 0:
        raise ValueError("At least one change score is required.")
    if not np.isfinite(scores).all():
        raise ValueError("Change scores must contain only finite numbers.")
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError("The video frame rate must be positive.")
    if sensitivity <= 0:
        raise ValueError("Sensitivity must be greater than zero.")

    median_activity = float(np.median(scores))
    median_absolute_deviation = float(np.median(np.abs(scores - median_activity)))
    robust_spread = max(
        1.4826 * median_absolute_deviation,
        median_activity * 0.05,
        1e-6,
    )
    threshold = median_activity + sensitivity * robust_spread
    event_indices = np.flatnonzero(scores > threshold)

    if event_indices.size == 0:
        event_count = 0
    else:
        event_count = int(1 + np.count_nonzero(np.diff(event_indices) > 1))

    return ChangeAnalysis(
        times_seconds=np.arange(scores.size, dtype=np.float64) / fps,
        activity_scores=scores,
        threshold=float(threshold),
        event_indices=event_indices,
        event_count=event_count,
        peak_score=float(np.max(scores)),
    )
