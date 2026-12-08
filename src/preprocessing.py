from __future__ import annotations

import cv2
import numpy as np


RGB_TO_YIQ = np.array(
    [
        [0.299, 0.587, 0.114],
        [0.596, -0.274, -0.322],
        [0.211, -0.523, 0.312],
    ],
    dtype=np.float32,
)
YIQ_TO_RGB = np.linalg.inv(RGB_TO_YIQ).astype(np.float32)


def convert_rgb_to_yiq(rgb_frame: np.ndarray) -> np.ndarray:
    if rgb_frame.ndim != 3 or rgb_frame.shape[2] != 3:
        raise ValueError("Expected an RGB frame with three color channels.")
    return np.matmul(rgb_frame.astype(np.float32, copy=False), RGB_TO_YIQ.T)


def convert_yiq_to_rgb(yiq_frame: np.ndarray) -> np.ndarray:
    if yiq_frame.ndim != 3 or yiq_frame.shape[2] != 3:
        raise ValueError("Expected a YIQ frame with three channels.")
    return np.matmul(yiq_frame.astype(np.float32, copy=False), YIQ_TO_RGB.T)


def build_laplacian_pyramid(frame: np.ndarray, levels: int) -> list[np.ndarray]:
    if frame.ndim != 3 or frame.shape[2] != 3:
        raise ValueError("Expected a three-channel image for the spatial pyramid.")
    if levels < 0:
        raise ValueError("The pyramid level count cannot be negative.")

    gaussian_levels = [frame.astype(np.float32, copy=False)]
    for _ in range(levels):
        current_frame = gaussian_levels[-1]
        if min(current_frame.shape[:2]) < 2:
            break
        gaussian_levels.append(cv2.pyrDown(current_frame))

    laplacian_levels: list[np.ndarray] = []
    for level_index in range(len(gaussian_levels) - 1):
        current_frame = gaussian_levels[level_index]
        next_frame = gaussian_levels[level_index + 1]
        expanded_frame = cv2.pyrUp(
            next_frame,
            dstsize=(current_frame.shape[1], current_frame.shape[0]),
        )
        laplacian_levels.append(current_frame - expanded_frame)
    laplacian_levels.append(gaussian_levels[-1])
    return laplacian_levels


def reconstruct_laplacian_pyramid(pyramid: list[np.ndarray]) -> np.ndarray:
    if not pyramid:
        raise ValueError("The Laplacian pyramid is empty.")

    reconstructed_frame = pyramid[-1]
    for level_index in range(len(pyramid) - 2, -1, -1):
        target_frame = pyramid[level_index]
        reconstructed_frame = cv2.pyrUp(
            reconstructed_frame,
            dstsize=(target_frame.shape[1], target_frame.shape[0]),
        )
        reconstructed_frame += target_frame
    return reconstructed_frame
