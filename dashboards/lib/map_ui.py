from __future__ import annotations

import plotly.express as px
import streamlit as st

from dashboards.lib.style import apply_plotly, show_plotly
from dashboards.lib.togo_geo import figure_carte_points, prepare_geo_enriched


METRIC_OPTIONS = {
    "taux_alerte_pct": ("Taux d'alerte (%)", "Part des opérations avec au moins une alerte"),
    "taux_fraude_ref_pct": ("Taux fraude réf. (%)", "Part des opérations marquées fraude référence"),
    "nb_transactions": ("Volume (opérations)", "Nombre total d'opérations"),
    "nb_alertes": ("Nombre d'alertes", "Alertes enregistrées (une op. peut en avoir plusieurs)"),
}


def show_carte_togo(
    df,
    *,
    title: str,
    default_metric: str = "taux_alerte_pct",
    widget_key: str = "carte",
) -> None:
    from dashboards.lib.components import section_title

    section_title(title)
    if df.empty:
        st.info("Aucune donnée géographique pour cette période.")
        return

    labels = [METRIC_OPTIONS[k][0] for k in METRIC_OPTIONS]
    keys = list(METRIC_OPTIONS.keys())
    default_idx = keys.index(default_metric) if default_metric in keys else 0
    choice = st.radio(
        "Mesure sur la carte et le classement",
        labels,
        index=default_idx,
        horizontal=True,
        key=f"metric_{widget_key}",
    )
    color_col = keys[labels.index(choice)]
    color_label, color_help = METRIC_OPTIONS[color_col]
    st.caption(color_help)

    show_plotly(
        figure_carte_points(df, title="", color_col=color_col),
        key=f"carte_map_{widget_key}_{color_col}",
    )

    geo = prepare_geo_enriched(df, color_col=color_col)
    if geo.empty:
        return
    tri = geo.sort_values(color_col, ascending=True)
    if color_col.endswith("_pct"):
        text_vals = [f"{float(v):.2f}%" for v in tri[color_col]]
    else:
        text_vals = [f"{int(v):,}".replace(",", "\u202f") for v in tri[color_col]]

    fig = apply_plotly(
        px.bar(
            tri,
            x=color_col,
            y="ville_affichee",
            orientation="h",
            title=f"Classement des villes — {color_label}",
            labels={color_col: color_label, "ville_affichee": "Ville"},
            color=color_col,
            color_continuous_scale=["#99f6e4", "#fcd34d", "#fca5a5"],
            text=text_vals,
        )
    )
    fig.update_traces(textposition="outside", textfont=dict(size=12, color="#0f172a"))
    fig.update_layout(showlegend=False, height=max(280, 44 * len(tri)))
    show_plotly(fig, key=f"carte_bar_{widget_key}_{color_col}")