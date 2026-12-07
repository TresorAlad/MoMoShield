from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboards.lib.design_tokens import ALERT, AMBER, INK, PRIMARY
from dashboards.lib.style import apply_plotly

# Lisible sur fond clair : faible densité = blanc, forte = bleu puis orange
HEAT_DENSITY_SCALE = [
    [0.0, "#ffffff"],
    [0.12, "#e0f2fe"],
    [0.35, "#38bdf8"],
    [0.65, "#fb923c"],
    [1.0, "#b91c1c"],
]

MATRIX_SCALE = [
    [0.0, "#f1f5f9"],
    [0.25, "#fcd34d"],
    [0.55, "#f97316"],
    [1.0, "#9f1239"],
]


def _jour_label(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series).dt.strftime("%d %b %Y")


def chart_volume_fraude_jour(df: pd.DataFrame, title: str) -> go.Figure:
    """Barres groupées, lisibles même avec une seule journée."""
    if df.empty:
        return go.Figure(layout=dict(title=title))

    plot = df.copy()
    plot["jour_label"] = _jour_label(plot["jour"])

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Transactions",
            x=plot["jour_label"],
            y=plot["nb_transactions"],
            marker_color=PRIMARY,
            text=plot["nb_transactions"],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Fraude référence",
            x=plot["jour_label"],
            y=plot["nb_fraude"],
            marker_color="#e11d48",
            text=plot["nb_fraude"],
            textposition="outside",
        )
    )
    fig.update_layout(
        title=title,
        barmode="group",
        xaxis_title="Jour",
        yaxis_title="Nombre",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        bargap=0.25,
    )
    return apply_plotly(fig)


def chart_completude_jour(df: pd.DataFrame, title: str) -> go.Figure:
    if df.empty:
        return go.Figure(layout=dict(title=title))

    plot = df.copy()
    plot["jour_label"] = _jour_label(plot["jour"])
    plot["taux_sans_dest_pct"] = plot["taux_sans_dest"].astype(float) * 100

    fig = px.bar(
        plot,
        x="jour_label",
        y="taux_sans_dest_pct",
        title=title,
        labels={"jour_label": "Jour", "taux_sans_dest_pct": "Sans destinataire (%)"},
        color_discrete_sequence=[AMBER],
        text="taux_sans_dest_pct",
    )
    fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside")
    fig.update_layout(yaxis=dict(range=[0, max(100, plot["taux_sans_dest_pct"].max() * 1.15)]))
    return apply_plotly(fig)


def chart_volume_heure(df: pd.DataFrame, title: str) -> go.Figure:
    """Deux volets : volume horaire puis taux fraude réf. (%) — pas de double axe trompeur."""
    if df.empty:
        return go.Figure(layout=dict(title=title))

    from plotly.subplots import make_subplots

    plot = df.copy()
    plot["heure_label"] = pd.to_datetime(plot["heure"]).dt.strftime("%Hh")
    if "taux_fraude_ref_pct" not in plot.columns:
        plot["taux_fraude_ref_pct"] = (
            100.0 * plot["nb_fraude"] / plot["nb_transactions"].clip(lower=1)
        )

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        subplot_titles=("Nombre d'opérations", "Taux fraude référence (%)"),
        row_heights=[0.55, 0.45],
    )
    fig.add_trace(
        go.Bar(
            x=plot["heure_label"],
            y=plot["nb_transactions"],
            name="Opérations",
            marker_color=PRIMARY,
            text=plot["nb_transactions"],
            textposition="outside",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=plot["heure_label"],
            y=plot["taux_fraude_ref_pct"],
            name="Fraude réf. %",
            mode="lines+markers+text",
            line=dict(color=ALERT, width=2),
            marker=dict(size=7),
            text=[f"{v:.2f}%" for v in plot["taux_fraude_ref_pct"]],
            textposition="top center",
        ),
        row=2,
        col=1,
    )
    fig.update_layout(
        title=title,
        height=520,
        showlegend=False,
    )
    fig.update_xaxes(title_text="Heure (UTC)", row=2, col=1)
    fig.update_yaxes(title_text="Opérations", row=1, col=1)
    fig.update_yaxes(title_text="% du volume horaire", row=2, col=1)
    return apply_plotly(fig)


def chart_matrix_heatmap(
    pivot: pd.DataFrame,
    title: str,
    *,
    xlab: str,
    ylab: str,
    z_label: str,
    colorscale: list | None = None,
) -> go.Figure:
    """Matrice petite/moyenne : valeurs dans les cellules (contraste auto)."""
    if pivot.empty:
        return go.Figure(layout=dict(title=title))

    display = pivot.astype(float)
    fig = px.imshow(
        display,
        text_auto=".0f",
        aspect="auto",
        color_continuous_scale=colorscale or MATRIX_SCALE,
        labels=dict(x=xlab, y=ylab, color=z_label),
        title=title,
    )
    fig.update_traces(textfont=dict(size=13))
    fig.update_layout(
        xaxis=dict(tickangle=-20, side="bottom", tickfont=dict(size=12, color=INK)),
        yaxis=dict(tickfont=dict(size=12, color=INK)),
        height=max(340, 52 * len(pivot.index) + 120),
    )
    return apply_plotly(fig)


def chart_montant_score_density(scores: pd.DataFrame, title: str) -> go.Figure:
    """Zones montant × score : plafond au p98 et palette contrastée."""
    if scores.empty or len(scores) < 5:
        return go.Figure(layout=dict(title=title))

    plot = scores.dropna(subset=["amount_fcfa", "score"]).copy()
    cap = float(plot["amount_fcfa"].quantile(0.98))
    plot = plot.loc[plot["amount_fcfa"] <= max(cap, 1.0)]

    fig = px.density_heatmap(
        plot,
        x="amount_fcfa",
        y="score",
        nbinsx=20,
        nbinsy=16,
        title=title,
        labels={"amount_fcfa": "Montant (FCFA)", "score": "Score de risque"},
        color_continuous_scale=HEAT_DENSITY_SCALE,
    )
    fig.update_coloraxes(
        colorbar_title="Densité (effectif)",
        colorbar_title_side="right",
    )
    fig.update_layout(
        xaxis=dict(tickformat=",.0f"),
        yaxis=dict(range=[0, min(1.05, float(plot["score"].max()) + 0.05)]),
    )
    st_cap = f"Montants plafonnés au 98e centile ({cap:,.0f} FCFA) pour lisibilité."
    fig.add_annotation(
        text=st_cap,
        xref="paper",
        yref="paper",
        x=0,
        y=-0.18,
        showarrow=False,
        font=dict(size=11, color="#475569"),
        xanchor="left",
    )
    fig.update_layout(margin=dict(b=72))
    return apply_plotly(fig)