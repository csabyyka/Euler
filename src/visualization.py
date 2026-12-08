from __future__ import annotations

import plotly.graph_objects as go

from src.change_detection import ChangeAnalysis


def build_change_figure(analysis: ChangeAnalysis) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=analysis.times_seconds,
            y=analysis.activity_scores,
            mode="lines",
            name="Filtered activity",
            line={"color": "#3478c8", "width": 2},
        )
    )
    figure.add_hline(
        y=analysis.threshold,
        line_dash="dash",
        line_color="#e07a36",
        annotation_text="Activity threshold",
    )
    if analysis.event_indices.size:
        figure.add_trace(
            go.Scatter(
                x=analysis.times_seconds[analysis.event_indices],
                y=analysis.activity_scores[analysis.event_indices],
                mode="markers",
                name="Detected activity",
                marker={"color": "#d83b3b", "size": 7},
            )
        )
    figure.update_layout(
        xaxis_title="Time (seconds)",
        yaxis_title="Band-pass activity strength",
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        margin={"l": 20, "r": 20, "t": 55, "b": 20},
    )
    return figure
