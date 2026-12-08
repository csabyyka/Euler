<h1 align="center">Eulerian Video Change Monitor</h1>

<p align="center"><strong>Analyze and amplify subtle motion and color changes in short videos.</strong></p>

<p align="center">
  <img alt="Python 3.10 or newer" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Streamlit" src="https://img.shields.io/badge/Interface-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white">
  <img alt="OpenCV" src="https://img.shields.io/badge/Video-OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#project-layout">Project layout</a>
</p>

Eulerian Video Change Monitor is a local Streamlit app for comparing an uploaded video with an Eulerian-magnified version. It also plots the strength of the filtered signal over time, helping you inspect when subtle changes are most visible.

When you run the app locally, video processing happens on the same machine. The app does not require a cloud account.

## Features

- Upload MOV, MP4, M4V, AVI, MKV, MPEG, or MPG video files up to 200 MB.
- Choose a 3–10 second clip from the beginning of the video.
- Amplify chrominance changes only, or amplify motion and color across all YIQ channels.
- Adjust the temporal band-pass range, amplification factor, and spatial pyramid levels.
- Compare the source and magnified clips, inspect the activity chart, and download an MP4.

## How it works

The app samples and resizes video frames, separates each frame into spatial scales, and applies temporal filtering at each scale. It then amplifies the selected signal and reconstructs the video.

```mermaid
flowchart LR
    A[Upload video] --> B[Select a 3–10 second clip]
    B --> C[Resize and sample frames]
    C --> D[Build a Laplacian pyramid]
    D --> E[Apply a Butterworth band-pass filter]
    E --> F[Amplify selected YIQ channels]
    F --> G[Reconstruct the magnified video]
    G --> H[Compare clips and inspect activity]
    H --> I[Download MP4]
```

The color-only mode leaves luminance unamplified. Motion-and-color mode amplifies all three YIQ channels. The activity chart uses a threshold estimated from the clip; it is intended for visual exploration, not as a calibrated physical measurement.

## Quick start

### macOS: double-click to launch

Create the Python environment once with the commands below. Then double-click **Start Eulerian App.command**, select a supported installed browser, and choose **Megnyitás**. The app opens at `http://localhost:8501`.

Keep the Terminal window open while using the app. Closing it stops the local server. If the server is already running, the launcher opens the app in the selected browser.

### Run from a terminal

Install Python 3.10 or newer, open a terminal in the project folder, and create the environment.

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local address printed by Streamlit. Press **Ctrl+C** in the terminal to stop the server.

## Using the app

1. Upload a supported video.
2. Set the clip length with the slider. The selected segment begins at the start of the source video.
3. Start with the default signal settings and adjust one control at a time.
4. Select **Analyze video** to compare the clips and view the activity chart.
5. Download the magnified MP4 from the results section.

### Controls

| Control | Effect | Guidance |
| --- | --- | --- |
| Lower and upper frequency | Set the temporal frequencies kept by the band-pass filter. | Keep the upper frequency below half of the processing frame rate. |
| Magnification mode | Chooses chrominance-only or motion-and-color amplification. | Use color-only mode for color changes; use motion-and-color mode to emphasize movement as well. |
| Amplification factor | Sets how strongly the filtered signal is added back to each frame. | Increase gradually; large values can make noise and edge artifacts more visible. |
| Spatial pyramid levels | Sets the image scales included in the analysis. | Start with the default and change it to compare spatial scales. |

## Processing limits

| Item | Limit |
| --- | --- |
| Upload size | 200 MB |
| Clip | The first 3–10 seconds; at most 10 seconds are loaded |
| Processing frame rate | Up to 30 FPS; higher-frame-rate sources are sampled down |
| Processing dimensions | Maximum dimension of 640 pixels; aspect ratio is preserved |
| Export | MP4 without an audio track |

A steady 5–10 second recording with the camera fixed is a good starting point. Camera shake, rapid scene changes, compression artifacts, and low light can dominate the filtered signal. If the source is shorter than the selected duration, the app uses all available frames.

If a video cannot be decoded, try exporting it as a standard H.264 MOV or MP4. If analysis fails, try a shorter clip or reduce the amplification factor.

## Project layout

```text
Euler/
├── .streamlit/
│   └── config.toml                 # App theme and upload limit
├── src/
│   ├── __init__.py
│   ├── change_detection.py         # Activity scores and threshold
│   ├── eulerian_magnification.py   # Temporal filtering and amplification
│   ├── preprocessing.py            # YIQ conversion and spatial pyramids
│   ├── video_loader.py             # Video decoding, resizing, and export
│   └── visualization.py            # Activity chart
├── app.py                          # Streamlit interface
├── requirements.txt                # Python dependencies
├── Start Eulerian App.command      # macOS browser selector and launcher
└── README.md
```

The `.venv` directory is created locally from `requirements.txt` and is excluded from Git. Video files, generated MP4s, Python cache files, and macOS `.DS_Store` files are ignored as well.

## Git workflow

The project is connected to `https://github.com/csabyyka/Euler.git`. The current branch is `Feature/test`; branch names are case-sensitive. To continue working on it:

```bash
git switch Feature/test
git pull
# make and save changes
git add .
git commit -m "Describe the change"
git push
```

Review and merge the branch into `main` on GitHub when you are ready.

## Dependencies

- Streamlit for the web interface
- OpenCV for video decoding and MP4 encoding
- NumPy for frame and signal operations
- SciPy for Butterworth filtering
- Plotly for the activity chart

## Research background

This project follows the Eulerian Video Magnification approach described by Hao-Yu Wu, Michael Rubinstein, Eugene Shih, John Guttag, Frédo Durand, and William T. Freeman in [“Eulerian Video Magnification for Revealing Subtle Changes in the World”](https://people.csail.mit.edu/mrub/evm/), published in *ACM Transactions on Graphics* in 2012.
