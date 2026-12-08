from __future__ import annotations

import hashlib
from pathlib import Path

import streamlit as st

from src.change_detection import analyze_change_scores
from src.eulerian_magnification import COLOR_CHANGES, MOTION_AND_COLOR, magnify_video_frames
from src.video_loader import VideoData, encode_video_to_bytes, load_video_from_bytes
from src.visualization import build_change_figure


MAX_FRAME_DIMENSION = 640
MIN_CLIP_DURATION_SECONDS = 3
MAX_CLIP_DURATION_SECONDS = 10
DEFAULT_CLIP_DURATION_SECONDS = 5
MAX_PROCESSING_FPS = 30.0
MAX_PYRAMID_LEVELS = 5
MAX_UPLOAD_SIZE_MB = 200


st.set_page_config(
    page_title="Eulerian Change Monitor",
    page_icon="📹",
    layout="wide",
)

APP_STYLES = """
<style>
:root { color-scheme: dark; }
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(900px circle at 5% 0%, rgba(32, 196, 176, 0.13), transparent 42%),
        radial-gradient(850px circle at 100% 8%, rgba(123, 92, 246, 0.18), transparent 42%),
        linear-gradient(145deg, #09111f 0%, #101a2d 52%, #0b1322 100%);
}
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1180px; padding-top: 2.1rem; padding-bottom: 4rem; }
h1, h2, h3 { color: #f3f6ff; letter-spacing: -0.035em; }
p, label, [data-testid="stCaptionContainer"] { color: #b7c4d9; }
.hero-shell {
    position: relative;
    overflow: hidden;
    margin: 0 0 2rem;
    padding: 2.5rem 2.7rem;
    border: 1px solid rgba(148, 180, 226, 0.2);
    border-radius: 26px;
    background: linear-gradient(112deg, rgba(13, 30, 52, 0.96), rgba(28, 29, 65, 0.91));
    box-shadow: 0 24px 70px rgba(0, 0, 0, 0.25);
}
.hero-shell::after {
    position: absolute;
    top: -135px;
    right: -70px;
    width: 430px;
    height: 430px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(49, 226, 190, 0.18), transparent 68%);
    content: "";
    pointer-events: none;
}
.hero-kicker {
    display: inline-flex;
    align-items: center;
    gap: 0.55rem;
    margin-bottom: 1.3rem;
    color: #70ead1;
    font-size: 0.75rem;
    font-weight: 750;
    letter-spacing: 0.14em;
    text-transform: uppercase;
}
.hero-kicker::before {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #45e0bd;
    box-shadow: 0 0 16px rgba(69, 224, 189, 0.75);
    content: "";
}
.hero-title {
    position: relative;
    z-index: 1;
    margin: 0;
    color: #f7f8ff;
    font-size: clamp(2.5rem, 5vw, 4.2rem);
    font-weight: 780;
    letter-spacing: -0.06em;
    line-height: 1.03;
}
.hero-title span {
    color: #72e8d0;
    background: linear-gradient(90deg, #75eed5, #9e9cff 88%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero-copy {
    position: relative;
    z-index: 1;
    max-width: 690px;
    margin: 1.15rem 0 1.65rem;
    color: #b9c9df;
    font-size: 1.08rem;
    line-height: 1.65;
}
.hero-pills { display: flex; flex-wrap: wrap; gap: 0.65rem; }
.hero-pill {
    padding: 0.42rem 0.72rem;
    border: 1px solid rgba(172, 194, 226, 0.2);
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.045);
    color: #d3def0;
    font-size: 0.78rem;
}
.section-heading { display: flex; align-items: center; gap: 0.85rem; margin: 1.75rem 0 0.85rem; }
.section-number {
    display: grid;
    width: 2rem;
    height: 2rem;
    place-items: center;
    border: 1px solid rgba(91, 225, 199, 0.45);
    border-radius: 10px;
    background: rgba(42, 202, 174, 0.12);
    color: #75eed5;
    font-size: 0.8rem;
    font-weight: 750;
}
.section-title { color: #f0f4fc; font-size: 1.13rem; font-weight: 700; }
.section-subtitle { margin-top: 0.14rem; color: #94a6c0; font-size: 0.86rem; }
.feature-card {
    height: 100%;
    min-height: 120px;
    padding: 1rem 1.05rem;
    border: 1px solid rgba(151, 174, 210, 0.16);
    border-radius: 16px;
    background: linear-gradient(145deg, rgba(23, 38, 61, 0.88), rgba(19, 28, 48, 0.9));
}
.feature-icon { margin-bottom: 0.6rem; color: #71e6cf; font-size: 1.1rem; }
.feature-title { margin-bottom: 0.28rem; color: #e7eefb; font-size: 0.93rem; font-weight: 700; }
.feature-copy { color: #9eafc8; font-size: 0.8rem; line-height: 1.5; }
[data-testid="stFileUploaderDropzone"] {
    min-height: 116px;
    border: 1px dashed rgba(110, 211, 217, 0.52) !important;
    border-radius: 18px !important;
    background: rgba(18, 35, 57, 0.6) !important;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #69e8cf !important;
    background: rgba(44, 197, 172, 0.08) !important;
}
[data-testid="stMetric"] {
    padding: 1rem 1.05rem;
    border: 1px solid rgba(149, 174, 210, 0.16);
    border-radius: 16px;
    background: rgba(18, 31, 51, 0.72);
}
[data-testid="stMetricLabel"] { color: #9fb0c9 !important; }
[data-testid="stMetricValue"] { color: #f0f5ff !important; }
[data-testid="stAlert"] { border-radius: 14px; }
div.stButton > button[kind="primary"] {
    min-height: 3rem;
    border: 0;
    border-radius: 12px;
    background: linear-gradient(92deg, #1cb99f, #5c62dd);
    color: white;
    font-weight: 720;
    box-shadow: 0 10px 24px rgba(39, 183, 166, 0.18);
}
div.stButton > button[kind="primary"]:hover {
    border: 0;
    background: linear-gradient(92deg, #26c9ad, #7476ee);
    color: white;
}
div[data-baseweb="select"] > div { border-color: rgba(150, 175, 211, 0.24); border-radius: 10px; }
</style>
"""
st.markdown(APP_STYLES, unsafe_allow_html=True)

st.markdown(
    """
    <section class="hero-shell">
      <div class="hero-kicker">P6 · Computer Vision</div>
      <h1 class="hero-title">See the motion<br><span>hidden in every frame.</span></h1>
      <p class="hero-copy">Amplify subtle movement and color pulses in a short phone video, then explore when those changes happen.</p>
      <div class="hero-pills">
        <span class="hero-pill">Eulerian magnification</span>
        <span class="hero-pill">Runs locally</span>
        <span class="hero-pill">Original + processed comparison</span>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="section-heading">
      <span class="section-number">01</span>
      <div><div class="section-title">Choose a video</div>
      <div class="section-subtitle">MOV, MP4, M4V, AVI, MKV, MPEG or MPG · up to 200 MB</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)
uploaded_video = st.file_uploader(
    "Drop your video here",
    type=["mp4", "mov", "m4v", "avi", "mkv", "mpeg", "mpg"],
    help="A steady 5–10 second clip with a fixed camera is a good starting point.",
    label_visibility="collapsed",
)

if uploaded_video is None:
    st.session_state.pop("upload_identity", None)
    st.session_state.pop("video_signature", None)
    st.session_state.pop("video_data", None)
    st.session_state.pop("processing_result", None)
    feature_columns = st.columns(3)
    feature_cards = [
        ("01", "Reveal subtle changes", "Band-pass filtering isolates motion and color changes in a chosen frequency range."),
        ("02", "Compare side by side", "Review the source clip beside its magnified version."),
        ("03", "Read the activity", "A time plot highlights periods with stronger filtered activity."),
    ]
    for feature_column, (icon, title, copy) in zip(feature_columns, feature_cards):
        feature_column.markdown(
            f'<div class="feature-card"><div class="feature-icon">{icon}</div>'
            f'<div class="feature-title">{title}</div><div class="feature-copy">{copy}</div></div>',
            unsafe_allow_html=True,
        )
    st.stop()

upload_identity = (
    getattr(uploaded_video, "file_id", None),
    uploaded_video.name,
    uploaded_video.size,
)
if st.session_state.get("upload_identity") != upload_identity:
    video_buffer = uploaded_video.getbuffer()
    video_signature = hashlib.sha256(video_buffer).hexdigest()
    st.session_state["upload_identity"] = upload_identity
    st.session_state["video_signature"] = video_signature
    st.session_state["video_data"] = None
    st.session_state["processing_result"] = None
else:
    video_signature = st.session_state["video_signature"]

video_data: VideoData | None = st.session_state.get("video_data")
if video_data is None:
    try:
        with st.spinner("Reading the video and preparing a lightweight preview…"):
            video_data = load_video_from_bytes(
                uploaded_video.getbuffer(),
                max_dimension=MAX_FRAME_DIMENSION,
                max_duration_seconds=MAX_CLIP_DURATION_SECONDS,
                max_processing_fps=MAX_PROCESSING_FPS,
                file_extension=Path(uploaded_video.name).suffix.lower(),
            )
        st.session_state["video_data"] = video_data
    except Exception as error:
        st.error("This video could not be decoded. Try a standard H.264 MOV/MP4 export.")
        with st.expander("Technical details"):
            st.code(str(error))
        st.stop()

available_duration_seconds = len(video_data.frames) / video_data.fps
st.markdown(
    """
    <div class="section-heading">
      <span class="section-number">02</span>
      <div><div class="section-title">Choose clip length</div>
      <div class="section-subtitle">Analyze a segment from the beginning of the uploaded video.</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)
selected_clip_duration = st.slider(
    "Clip length (seconds)",
    min_value=MIN_CLIP_DURATION_SECONDS,
    max_value=MAX_CLIP_DURATION_SECONDS,
    value=DEFAULT_CLIP_DURATION_SECONDS,
    step=1,
    help="The app uses the first 3–10 seconds. Longer source videos are limited to their first 10 seconds.",
)
selected_frame_count = min(
    len(video_data.frames),
    max(1, round(selected_clip_duration * video_data.fps)),
)
selected_frames = video_data.frames[:selected_frame_count]
duration_seconds = len(selected_frames) / video_data.fps
metadata_columns = st.columns(4)
metadata_columns[0].metric("Processing frame rate", f"{video_data.fps:.2f} FPS")
metadata_columns[1].metric("Selected frames", selected_frame_count)
metadata_columns[2].metric("Processing size", f"{video_data.width} × {video_data.height}")
metadata_columns[3].metric("Clip duration", f"{duration_seconds:.1f} s")
st.caption(
    f"Loaded {uploaded_video.name} · {uploaded_video.size / (1024 * 1024):.1f} MB · "
    f"source {video_data.source_fps:.2f} FPS · processing {video_data.fps:.2f} FPS · "
    f"maximum processing dimension {MAX_FRAME_DIMENSION}px."
)

if video_data.fps_was_estimated:
    st.warning("The video did not report a valid frame rate; 30 FPS is being assumed.")
if video_data.was_truncated:
    st.info(
        f"This source is longer than {MAX_CLIP_DURATION_SECONDS} seconds. "
        "The first 10 seconds are available in the clip length selector."
    )
if available_duration_seconds < selected_clip_duration:
    st.info(
        f"The source contains {available_duration_seconds:.1f} seconds, so the full available clip will be used."
    )

st.markdown(
    """
    <div class="section-heading">
      <span class="section-number">03</span>
      <div><div class="section-title">Tune the signal</div>
      <div class="section-subtitle">Start with the defaults and adjust one control at a time.</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)

nyquist_frequency = video_data.fps / 2.0
maximum_filter_frequency = min(8.0, nyquist_frequency * 0.95)
if maximum_filter_frequency <= 0.2:
    st.warning("This clip has too low a frame rate for the selected temporal filter.")
    st.stop()

maximum_low_frequency = maximum_filter_frequency - 0.1
default_low_frequency = min(0.4, maximum_low_frequency)
frequency_columns = st.columns(2)
low_frequency = frequency_columns[0].slider(
    "Band-pass lower frequency (Hz)",
    min_value=0.1,
    max_value=float(maximum_low_frequency),
    value=float(default_low_frequency),
    step=0.1,
)
minimum_high_frequency = min(maximum_filter_frequency, low_frequency + 0.1)
default_high_frequency = min(maximum_filter_frequency, max(3.0, minimum_high_frequency))
high_frequency = frequency_columns[1].slider(
    "Band-pass upper frequency (Hz)",
    min_value=float(minimum_high_frequency),
    max_value=float(maximum_filter_frequency),
    value=float(default_high_frequency),
    step=0.1,
)

control_columns = st.columns(3)
amplification_mode = control_columns[0].selectbox(
    "Magnification mode",
    options=[COLOR_CHANGES, MOTION_AND_COLOR],
    help="Color changes amplifies chrominance. Motion and color amplifies all YIQ channels.",
)
amplification_factor = control_columns[1].slider(
    "Amplification factor",
    min_value=1,
    max_value=30,
    value=10,
    step=1,
)
available_pyramid_levels = min(
    MAX_PYRAMID_LEVELS,
    max(1, video_data.max_pyramid_levels),
)
pyramid_levels = control_columns[2].slider(
    "Spatial pyramid levels",
    min_value=1,
    max_value=available_pyramid_levels,
    value=min(4, available_pyramid_levels),
    step=1,
)

if st.button("Analyze video", type="primary", use_container_width=True):
    try:
        with st.spinner("Applying Eulerian magnification and measuring activity…"):
            magnification_result = magnify_video_frames(
                frames=selected_frames,
                fps=video_data.fps,
                low_frequency=low_frequency,
                high_frequency=high_frequency,
                amplification_factor=float(amplification_factor),
                pyramid_levels=pyramid_levels,
                mode=amplification_mode,
            )
            analysis = analyze_change_scores(
                magnification_result.change_scores,
                fps=video_data.fps,
            )
            original_preview = encode_video_to_bytes(selected_frames, video_data.fps)
            magnified_preview = encode_video_to_bytes(
                magnification_result.frames,
                video_data.fps,
            )
        st.session_state["processing_result"] = {
            "signature": video_signature,
            "frame_count": selected_frame_count,
            "original_video": original_preview,
            "magnified_video": magnified_preview,
            "analysis": analysis,
        }
    except Exception as error:
        st.error("Video analysis failed. Try a shorter clip or lower amplification settings.")
        with st.expander("Technical details"):
            st.code(str(error))

processing_result = st.session_state.get("processing_result")
if (
    processing_result
    and processing_result.get("signature") == video_signature
    and processing_result.get("frame_count") == selected_frame_count
):
    st.markdown(
        """
        <div class="section-heading">
          <span class="section-number">04</span>
          <div><div class="section-title">Results</div>
          <div class="section-subtitle">Compare the video output and inspect the filtered signal.</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    original_column, magnified_column = st.columns(2)
    with original_column:
        st.markdown("#### Original clip")
        st.video(processing_result["original_video"])
    with magnified_column:
        st.markdown("#### Magnified clip")
        st.video(processing_result["magnified_video"])
        st.download_button(
            "Download magnified MP4",
            data=processing_result["magnified_video"],
            file_name="eulerian_magnified.mp4",
            mime="video/mp4",
            use_container_width=True,
        )

    analysis = processing_result["analysis"]
    result_columns = st.columns(3)
    result_columns[0].metric("Detected activity periods", analysis.event_count)
    result_columns[1].metric("Peak filtered activity", f"{analysis.peak_score:.4f}")
    result_columns[2].metric("Activity threshold", f"{analysis.threshold:.4f}")
    st.plotly_chart(build_change_figure(analysis), use_container_width=True)
    st.caption(
        "The curve measures temporal band-pass activity across the spatial pyramid. "
        "Red markers show periods above the clip's robust activity threshold."
    )
