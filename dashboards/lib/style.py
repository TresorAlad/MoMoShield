from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from dashboards.lib.design_tokens import BORDER, INK, PLOTLY_COLORWAY, PLOTLY_FONT

_COLORBAR = dict(
    tickfont=dict(size=12, color=INK),
    title_font=dict(size=13, color=INK),
    outlinecolor=BORDER,
    outlinewidth=1,
)

PLOTLY_LAYOUT = dict(
    font=dict(family=PLOTLY_FONT, color=INK, size=13),
    title_font=dict(size=15, color=INK),
    paper_bgcolor="#ffffff",
    plot_bgcolor="#fafafa",
    margin=dict(l=56, r=40, t=56, b=56),
    colorway=PLOTLY_COLORWAY,
    legend=dict(font=dict(size=12, color=INK), bgcolor="rgba(255,255,255,0.9)"),
    hoverlabel=dict(
        bgcolor="#ffffff",
        bordercolor=BORDER,
        font=dict(size=12, color=INK, family=PLOTLY_FONT),
    ),
)

_THEME_PATH = Path(__file__).resolve().parents[1] / "theme.css"
_THEME_SESSION_KEY = "_momoshield_theme_v4"


def inject_theme() -> None:
    if st.session_state.get(_THEME_SESSION_KEY):
        return
    css = _THEME_PATH.read_text(encoding="utf-8")
    st.html(
        f"""<script>
        (function() {{
          var s = document.createElement("style");
          s.textContent = {json.dumps(css)};
          document.head.appendChild(s);
        }})();
        </script>""",
        unsafe_allow_javascript=True,
    )
    st.session_state[_THEME_SESSION_KEY] = True


def kpi_card(label: str, value: str, hint: str = "", tone: str = "default") -> None:
    from dashboards.lib.components import kpi_strip

    kpi_strip([{"label": label, "value": value, "hint": hint or None}])


def apply_plotly(fig):
    fig.update_layout(**PLOTLY_LAYOUT)
    fig.update_xaxes(
        showgrid=True,
        gridcolor="#e2e8f0",
        linecolor=BORDER,
        zeroline=False,
        title_font=dict(size=13, color=INK),
        tickfont=dict(size=12, color=INK),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor="#e2e8f0",
        linecolor=BORDER,
        zeroline=False,
        title_font=dict(size=13, color=INK),
        tickfont=dict(size=12, color=INK),
    )
    fig.update_traces(
        textfont=dict(color=INK, size=12),
        selector=dict(type="bar"),
    )
    fig.for_each_annotation(
        lambda ann: ann.update(font=dict(size=13, color=INK, family=PLOTLY_FONT))
    )
    try:
        fig.update_coloraxes(colorbar=_COLORBAR)
    except Exception:
        pass
    for trace in fig.data:
        cb = getattr(trace, "colorbar", None)
        if cb is not None:
            trace.colorbar.update(_COLORBAR)
    return fig


def show_plotly(fig, **kwargs) -> None:
    """Affiche Plotly sans thème Streamlit (évite libellés clairs illisibles sur fond blanc)."""
    apply_plotly(fig)
    kwargs.setdefault("use_container_width", True)
    try:
        st.plotly_chart(fig, theme=None, **kwargs)
    except TypeError:
        st.plotly_chart(fig, **kwargs)