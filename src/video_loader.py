from __future__ import annotations

import tempfile
from dataclasses import dataclass
from math import ceil, isfinite
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class VideoData:
    frames: list[np.ndarray]
    fps: float
    source_fps: float
    frame_interval: int
    width: int
    height: int
    fps_was_estimated: bool
    was_truncated: bool
    max_pyramid_levels: int


def load_video_from_bytes(
    video_bytes: bytes | bytearray | memoryview,
    max_dimension: int = 640,
    max_duration_seconds: float = 10.0,
    max_processing_fps: float = 30.0,
    file_extension: str = ".mp4",
) -> VideoData:
    if not video_bytes:
        raise ValueError("The uploaded file is empty.")
    if max_dimension < 2 or max_duration_seconds <= 0 or max_processing_fps <= 0:
        raise ValueError("The processing limits must be positive.")

    supported_extensions = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".mpeg", ".mpg"}
    normalized_extension = file_extension.lower()
    if normalized_extension not in supported_extensions:
        normalized_extension = ".mp4"

    with tempfile.TemporaryDirectory(prefix="eulerian_input_") as temporary_directory:
        input_path = Path(temporary_directory) / f"uploaded_video{normalized_extension}"
        input_path.write_bytes(video_bytes)
        capture = cv2.VideoCapture(str(input_path))
        if not capture.isOpened():
            raise RuntimeError("OpenCV could not open the uploaded video format.")

        reported_fps = float(capture.get(cv2.CAP_PROP_FPS))
        fps_was_estimated = not isfinite(reported_fps) or reported_fps <= 1.0
        source_fps = 30.0 if fps_was_estimated else reported_fps
        frame_interval = max(1, ceil(source_fps / max_processing_fps))
        fps = source_fps / frame_interval
        max_frame_count = max(1, round(max_duration_seconds * fps))
        max_source_frame_count = max_frame_count * frame_interval
        frames: list[np.ndarray] = []
        output_width: int | None = None
        output_height: int | None = None
        source_width: int | None = None
        source_height: int | None = None
        was_truncated = False
        source_frame_index = 0

        try:
            while True:
                frame_available, bgr_frame = capture.read()
                if not frame_available:
                    break
                if source_frame_index >= max_source_frame_count:
                    was_truncated = True
                    break
                if source_frame_index % frame_interval != 0:
                    source_frame_index += 1
                    continue
                if len(frames) >= max_frame_count:
                    was_truncated = True
                    break

                if source_width is None or source_height is None:
                    source_height, source_width = bgr_frame.shape[:2]
                    scale_factor = min(1.0, max_dimension / max(source_width, source_height))
                    output_width = max(2, round(source_width * scale_factor))
                    output_height = max(2, round(source_height * scale_factor))

                if bgr_frame.shape[1] != output_width or bgr_frame.shape[0] != output_height:
                    bgr_frame = cv2.resize(
                        bgr_frame,
                        (output_width, output_height),
                        interpolation=cv2.INTER_AREA,
                    )
                elif output_width != source_width or output_height != source_height:
                    bgr_frame = cv2.resize(
                        bgr_frame,
                        (output_width, output_height),
                        interpolation=cv2.INTER_AREA,
                    )

                frames.append(cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB))
                source_frame_index += 1
        finally:
            capture.release()

    if not frames or output_width is None or output_height is None:
        raise ValueError("No readable video frames were found.")

    smallest_dimension = min(output_width, output_height)
    max_pyramid_levels = 0
    while smallest_dimension >= 4 and max_pyramid_levels < 5:
        smallest_dimension = (smallest_dimension + 1) // 2
        max_pyramid_levels += 1
    max_pyramid_levels = max(1, max_pyramid_levels)

    return VideoData(
        frames=frames,
        fps=fps,
        source_fps=source_fps,
        frame_interval=frame_interval,
        width=output_width,
        height=output_height,
        fps_was_estimated=fps_was_estimated,
        was_truncated=was_truncated,
        max_pyramid_levels=max_pyramid_levels,
    )


def encode_video_to_bytes(frames: list[np.ndarray], fps: float) -> bytes:
    if not frames:
        raise ValueError("There are no frames to encode.")
    if not isfinite(fps) or fps <= 0:
        raise ValueError("The frame rate must be a positive number.")

    height, width = frames[0].shape[:2]
    with tempfile.TemporaryDirectory(prefix="eulerian_output_") as temporary_directory:
        output_path = Path(temporary_directory) / "processed_video.mp4"
        codec = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(output_path), codec, fps, (width, height))
        if not writer.isOpened():
            raise RuntimeError("OpenCV could not create an MP4 video on this system.")

        try:
            for frame in frames:
                if frame.shape[:2] != (height, width):
                    raise ValueError("All video frames must have the same dimensions.")
                bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                writer.write(bgr_frame)
        finally:
            writer.release()

        if not output_path.is_file():
            raise RuntimeError("The MP4 encoder did not create an output file.")
        return output_path.read_bytes()
