from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

from src.preprocessing import (
    build_laplacian_pyramid,
    convert_rgb_to_yiq,
    convert_yiq_to_rgb,
    reconstruct_laplacian_pyramid,
)


COLOR_CHANGES = "Color changes (chrominance only)"
MOTION_AND_COLOR = "Motion and color changes"


@dataclass(frozen=True)
class MagnificationResult:
    frames: list[np.ndarray]
    change_scores: list[float]


def magnify_video_frames(
    frames: list[np.ndarray],
    fps: float,
    low_frequency: float,
    high_frequency: float,
    amplification_factor: float,
    pyramid_levels: int,
    mode: str = MOTION_AND_COLOR,
) -> MagnificationResult:
    if not frames:
        raise ValueError("At least one video frame is required.")
    if not np.isfinite(fps) or fps <= 0:
        raise ValueError("The video frame rate must be positive.")
    if not 0 < low_frequency < high_frequency < fps / 2:
        raise ValueError("Choose frequencies below the video Nyquist frequency (FPS / 2).")
    if amplification_factor < 0:
        raise ValueError("The amplification factor cannot be negative.")
    if pyramid_levels < 0:
        raise ValueError("The pyramid level count cannot be negative.")
    if mode not in {COLOR_CHANGES, MOTION_AND_COLOR}:
        raise ValueError(f"Unsupported magnification mode: {mode}")

    bandpass_filter = signal.butter(
        N=2,
        Wn=[low_frequency, high_frequency],
        btype="bandpass",
        fs=fps,
        output="sos",
    )
    filter_states: list[np.ndarray | None] = []
    processed_frames: list[np.ndarray] = []
    change_scores: list[float] = []

    for rgb_frame in frames:
        if rgb_frame.ndim != 3 or rgb_frame.shape[2] != 3:
            raise ValueError("Every video frame must be an RGB image.")

        yiq_frame = convert_rgb_to_yiq(rgb_frame.astype(np.float32))
        laplacian_pyramid = build_laplacian_pyramid(yiq_frame, pyramid_levels)
        if not filter_states:
            filter_states = [None] * len(laplacian_pyramid)
        if len(filter_states) != len(laplacian_pyramid):
            raise ValueError("Video frames must have consistent dimensions.")

        magnified_pyramid: list[np.ndarray] = []
        level_activity: list[float] = []
        for level_index, pyramid_frame in enumerate(laplacian_pyramid):
            if filter_states[level_index] is None:
                steady_state = signal.sosfilt_zi(bandpass_filter)
                filter_states[level_index] = (
                    steady_state[:, :, np.newaxis, np.newaxis, np.newaxis]
                    * pyramid_frame[np.newaxis, np.newaxis, :, :, :]
                )

            filtered_batch, filter_states[level_index] = signal.sosfilt(
                bandpass_filter,
                pyramid_frame[np.newaxis, :, :, :],
                axis=0,
                zi=filter_states[level_index],
            )
            bandpassed_frame = filtered_batch[0]
            amplified_signal = bandpassed_frame.copy()

            if mode == COLOR_CHANGES:
                amplified_signal[:, :, 0] = 0.0
                activity_channels = bandpassed_frame[:, :, 1:3]
            else:
                activity_channels = bandpassed_frame

            level_activity.append(float(np.mean(np.abs(activity_channels))))
            magnified_pyramid.append(
                pyramid_frame + amplification_factor * amplified_signal
            )

        magnified_yiq = reconstruct_laplacian_pyramid(magnified_pyramid)
        magnified_rgb = convert_yiq_to_rgb(magnified_yiq)
        processed_frames.append(np.clip(magnified_rgb, 0, 255).astype(np.uint8))
        change_scores.append(float(np.mean(level_activity)))

    return MagnificationResult(frames=processed_frames, change_scores=change_scores)
