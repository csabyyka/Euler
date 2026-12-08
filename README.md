# Eulerian Video Change Monitor

A small Streamlit application for exploring subtle motion and color changes in short mobile videos. It uses a multi-scale Eulerian Video Magnification pipeline rather than relying only on frame-to-frame differences.

## Features

- Upload a video in MP4, MOV, M4V, AVI, MKV, MPEG, or MPG format.
- Select a 3–10 second segment from the beginning of the uploaded video.
- Amplify chrominance changes or changes across all YIQ channels.
- Apply a Butterworth temporal band-pass filter at each Laplacian-pyramid level.
- Compare the resized source clip with the magnified result.
- Inspect a filtered-activity chart and automatically flagged activity periods.
- Download the processed MP4.

## Project layout

```text
eulerian-change-monitor/
├── app.py
├── requirements.txt
├── README.md
└── src/
    ├── __init__.py
    ├── change_detection.py
    ├── eulerian_magnification.py
    ├── preprocessing.py
    ├── video_loader.py
    └── visualization.py
```

## Run locally

Use Python 3.10 or newer. From the project directory:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

On Windows, activate the environment with `.venv\\Scripts\\activate`.

### Start on macOS with a double-click

After the project environment has been set up once, double-click the file named **Start Eulerian App.command**. A native browser selector appears with the browsers installed on the Mac; choose one and press **Megnyitás**. Keep the Terminal window open while presenting; closing it stops the app. If the app is already running, the launcher opens it in the selected browser.

## First experiment

Record a steady 5–10 second clip with the phone fixed in place. Start with the default frequency band and amplification factor, then change one setting at a time. Color-change mode keeps the luminance channel unamplified; motion-and-color mode amplifies all YIQ channels.

The app loads up to the first 10 seconds, samples high-frame-rate videos at up to 30 FPS, and resizes frames to a maximum dimension of 640 pixels. The duration slider selects how many of those initial seconds to analyze; clips shorter than the selected duration use all available frames. The exported video has no audio track. Activity markers show frames whose filtered signal exceeds a robust threshold calculated from the clip itself; they are useful for exploration and are not a calibrated physical measurement.
