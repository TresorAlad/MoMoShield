from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboards.lib import data
from dashboards.lib.components import (
    glossary_block,
    kpi_strip,
    page_header,
    section_title,
)
from dashboards.lib.style import apply_plotly, inject_theme, show_plotly
from dashboards.lib.charts import (
    chart_completude_jour,
    chart_matrix_heatmap,
    chart_montant_score_density,
    chart_volume_fraude_jour,
    chart_volume_heure,
)
from dashboards.lib.map_ui import show_carte_togo
from dashboards.lib.sidebar import render_sidebar

try:
    import plotly.express as px
    import plotly.graph_objects as go
except ImportError:
    st.error("Dépendances graphiques manquantes. Relancez `make bootstrap`.")
    st.stop()

st.set_page_config(
    page_title="MoMoShield",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()

with st.sidebar:
    page = render_sidebar()


@st.cache_data(ttl=45, show_spinner=False)
def load_kpis():
    return data.kpi_summary()


def render_global_context() -> None:
    glossary_block()


def empty_state():
    page_header(
        "En attente de données",
        "Aucune transaction en base. Relancez l’alimentation des données, puis actualisez.",
    )


def fmt_int(n) -> str:
    try:
        return f"{int(n):,}".replace(",", " ")
    except (TypeError, ValueError):
        return "n/d"


def fmt_fcfa(n) -> str:
    try:
        return f"{float(n):,.0f} FCFA".replace(",", " ")
    except (TypeError, ValueError):
        return "n/d"


if not data.has_data():
    empty_state()
    st.stop()

kpis = load_kpis()
render_global_context()

if page == "Vue d'ensemble":
    page_header(
        "Vue d'ensemble",
        "Activité agrégée, volumes et signaux de fraude sur la période chargée.",
    )
    fraicheur = kpis.get("fraicheur_heures")
    fraicheur_hint = f"Dernière op. il y a {fraicheur:.1f} h" if fraicheur is not None else ""
    kpi_strip(
        [
            {"label": "Transactions", "value": fmt_int(kpis["nb_transactions"])},
            {"label": "Montant total", "value": fmt_fcfa(kpis["montant_total"])},
            {
                "label": "Alertes (règles)",
                "value": fmt_int(kpis["nb_alertes"]),
                "hint": f"Part des op. avec alerte : {kpis['taux_alerte_pct']:.1f} %",
            },
            {
                "label": "Fraude référence",
                "value": fmt_int(kpis["nb_fraude_label"]),
                "hint": f"Part du flux (label source) : {kpis['taux_fraude_pct']:.2f} %",
            },
            {"label": "Villes couvertes", "value": fmt_int(kpis["nb_villes"]), "hint": fraicheur_hint},
        ]
    )

    carte = data.carte_villes()
    if not carte.empty:
        show_carte_togo(
            carte,
            title="Carte du Togo",
            default_metric="taux_alerte_pct",
            widget_key="overview",
        )

    vol_h = data.volume_par_heure()
    if not vol_h.empty:
        show_plotly(chart_volume_heure(vol_h, title="Activité par heure (UTC)"))

    op = data.par_operateur()
    if not op.empty:
        op = op.sort_values("nb_transactions", ascending=True)
        fig = apply_plotly(
            px.bar(
                op,
                x="nb_transactions",
                y="operateur",
                orientation="h",
                title="Volume par opérateur",
                labels={"nb_transactions": "Opérations", "operateur": "Opérateur"},
                text="nb_transactions",
                color_discrete_sequence=["#334155"],
            )
        )
        fig.update_traces(textposition="outside")
        show_plotly(fig)
        op2 = op.sort_values("montant_moyen", ascending=True)
        fig2 = apply_plotly(
            px.bar(
                op2,
                x="montant_moyen",
                y="operateur",
                orientation="h",
                title="Montant moyen par opérateur (FCFA)",
                labels={"montant_moyen": "FCFA", "operateur": "Opérateur"},
                text=[f"{v:,.0f}".replace(",", " ") for v in op2["montant_moyen"]],
                color_discrete_sequence=["#0d9488"],
            )
        )
        fig2.update_traces(textposition="outside")
        show_plotly(fig2)

elif page == "Alertes & scores":
    page_header(
        "Alertes et scores",
        "Règles de détection, intensité des scores et comptes les plus exposés.",
    )

    scores = data.alertes_scores()
    regles = data.alertes_par_regle()
    croise = data.alertes_croisees()

    if regles.empty:
        st.warning("Aucune alerte enregistrée pour cette période.")
    else:
        col1, col2 = st.columns([1, 1])
        with col1:
            fig = apply_plotly(
                px.bar(
                    regles,
                    x="regle",
                    y="nb_alertes",
                    title="Nombre d'alertes par règle (R1–R6)",
                    labels={"regle": "Règle", "nb_alertes": "Alertes"},
                    text="nb_alertes",
                    color_discrete_sequence=["#334155"],
                )
            )
            fig.update_traces(textposition="outside")
            show_plotly(fig)
            fig_s = apply_plotly(
                px.bar(
                    regles,
                    x="regle",
                    y="score_moyen",
                    title="Score moyen par règle (échelle propre à chaque règle)",
                    labels={"regle": "Règle", "score_moyen": "Score moyen"},
                    text=[f"{v:.2f}" for v in regles["score_moyen"]],
                    color_discrete_sequence=["#0d9488"],
                )
            )
            fig_s.update_traces(textposition="outside")
            show_plotly(fig_s)
        with col2:
            if not scores.empty:
                fig = apply_plotly(
                    px.histogram(
                        scores,
                        x="score",
                        color="regle",
                        nbins=40,
                        histnorm="probability density",
                        barmode="overlay",
                        opacity=0.65,
                        title="Densité des scores de risque par règle",
                        marginal="box",
                        labels={"score": "Score", "regle": "Règle"},
                    )
                )
                show_plotly(fig)

        if not croise.empty:
            pivot = croise.pivot(index="regle", columns="operateur", values="nb_alertes").fillna(0)
            show_plotly(
                chart_matrix_heatmap(
                    pivot,
                    "Alertes par règle et opérateur (nombre dans chaque case)",
                    xlab="Opérateur",
                    ylab="Règle",
                    z_label="Alertes",
                )
            )

        if not scores.empty and len(scores) > 5:
            show_plotly(
                chart_montant_score_density(
                    scores,
                    "Répartition montant × score (plus c’est sombre, plus il y a d’alertes)",
                )
            )

        section_title("Comptes les plus sollicités par les règles")
        risque = data.comptes_a_risque(20)
        if not risque.empty:
            fig = apply_plotly(
                px.scatter(
                    risque,
                    x="nb_transactions",
                    y="nb_alertes",
                    size="montant_total",
                    color="score_max",
                    hover_name="compte",
                    title="Transactions vs alertes (taille = montant total)",
                    labels={
                        "nb_transactions": "Transactions",
                        "nb_alertes": "Alertes",
                        "score_max": "Score max",
                    },
                    color_continuous_scale="Turbo",
                )
            )
            show_plotly(fig)

        recent = data.alerts().head(50)
        st.dataframe(
            recent,
            use_container_width=True,
            hide_index=True,
            column_config={
                "score": st.column_config.ProgressColumn(
                    "Score", min_value=0, max_value=1, format="%.2f"
                ),
            },
        )

elif page == "Comportement des flux":
    page_header(
        "Comportement des flux",
        "Montants, géographie et types d’opération.",
    )

    tx = data.transactions()
    types_df = data.par_type()
    villes = data.par_ville()
    heat = data.heatmap_ville_operateur()
    mart = data.mart_fraude_dims()
    carte = data.carte_villes()

    if not carte.empty:
        show_carte_togo(
            carte,
            title="Géographie — taux d'alerte",
            default_metric="taux_alerte_pct",
            widget_key="flux_alerte",
        )
        show_carte_togo(
            carte,
            title="Géographie — fraude référence",
            default_metric="taux_fraude_ref_pct",
            widget_key="flux_fraude",
        )

    col1, col2 = st.columns(2)
    with col1:
        if not tx.empty:
            fig = apply_plotly(
                px.histogram(
                    tx,
                    x="amount_fcfa",
                    color="is_fraud_label",
                    nbins=50,
                    histnorm="probability density",
                    barmode="overlay",
                    opacity=0.55,
                    title="Densité des montants : fraude vs flux normal",
                    labels={"amount_fcfa": "Montant (FCFA)", "is_fraud_label": "Fraude"},
                    marginal="violin",
                )
            )
            show_plotly(fig)
    with col2:
        if not types_df.empty:
            fig = apply_plotly(
                px.box(
                    tx,
                    x="type",
                    y="amount_fcfa",
                    color="type",
                    title="Distribution des montants par type d'opération",
                    labels={"type": "Type", "amount_fcfa": "Montant (FCFA)"},
                    points="outliers",
                )
            )
            fig.update_layout(showlegend=False)
            show_plotly(fig)

    if not villes.empty:
        villes = villes.sort_values("nb_transactions", ascending=True).tail(15)
        fig = apply_plotly(
            px.bar(
                villes,
                x="nb_transactions",
                y="ville",
                orientation="h",
                color="nb_fraude",
                title="Top villes : volume et cas fraude référence",
                labels={"ville": "Ville", "nb_transactions": "Transactions", "nb_fraude": "Fraude"},
                color_continuous_scale="Reds",
            )
        )
        show_plotly(fig)

    if not heat.empty:
        pivot_geo = heat.pivot(index="ville", columns="operateur", values="nb").fillna(0)
        top_villes = heat.groupby("ville")["nb"].sum().nlargest(12).index
        pivot_geo = pivot_geo.loc[pivot_geo.index.intersection(top_villes)]
        show_plotly(
            chart_matrix_heatmap(
                pivot_geo,
                "Volume par ville et opérateur (12 villes les plus actives)",
                xlab="Opérateur",
                ylab="Ville",
                z_label="Opérations",
                colorscale=[
                    [0.0, "#f0fdfa"],
                    [0.3, "#5eead4"],
                    [0.65, "#0d9488"],
                    [1.0, "#134e4a"],
                ],
            )
        )

    if not mart.empty:
        section_title("Synthèse par dimensions")
        date_col = next((c for c in mart.columns if "date" in c.lower()), mart.columns[0])
        count_col = next(
            (c for c in mart.columns if "nombre" in c.lower() or "count" in c.lower()),
            mart.columns[-1],
        )
        agg = mart.groupby(date_col)[count_col].sum().reset_index()
        fig = apply_plotly(
            px.line(
                agg,
                x=date_col,
                y=count_col,
                markers=True,
                title="Évolution du volume (mart consolidé)",
            )
        )
        show_plotly(fig)
        vcol = next((c for c in mart.columns if "ville" in c.lower()), None)
        if vcol and count_col in mart.columns:
            top = mart.groupby(vcol)[count_col].sum().nlargest(10).reset_index()
            fig = apply_plotly(
                px.treemap(
                    top,
                    path=[vcol],
                    values=count_col,
                    title="Poids des villes dans le volume (treemap)",
                )
            )
            show_plotly(fig)

elif page == "Qualité & supervision":
    page_header(
        "Qualité et supervision",
        "Fraîcheur, complétude et écarts entre signaux automatiques et vérité terrain.",
    )

    evol = data.evolution_jour()
    vol_h = data.volume_par_heure()
    fraicheur = kpis.get("fraicheur_heures")
    fraicheur_txt = f"{fraicheur:.1f} h" if fraicheur is not None else "n/d"
    kpi_strip(
        [
            {
                "label": "Fraîcheur des données",
                "value": fraicheur_txt,
                "hint": "Délai depuis la dernière opération · objectif < 24 h",
            },
            {
                "label": "Taux d'alerte",
                "value": f"{kpis['taux_alerte_pct']:.2f} %",
                "hint": "Opérations avec ≥ 1 alerte moteur",
            },
            {
                "label": "Taux fraude réf.",
                "value": f"{kpis['taux_fraude_pct']:.2f} %",
                "hint": "Part du flux avec is_fraud_label",
            },
        ]
    )

    if len(evol) <= 2 and not vol_h.empty:
        st.caption(
            "Une seule journée agrégée en base : le détail horaire ci-dessous complète la lecture."
        )
        show_plotly(chart_volume_heure(vol_h, title="Détail horaire : opérations et fraude"))

    if not evol.empty:
        col_a, col_b = st.columns(2)
        with col_a:
            show_plotly(
                chart_volume_fraude_jour(
                    evol, title="Volume quotidien : opérations et fraude référence"
                )
            )
        with col_b:
            show_plotly(
                chart_completude_jour(
                    evol,
                    title="Part des opérations sans destinataire (complétude)",
                )
            )

        fig = go.Figure()
        fig.add_trace(
            go.Indicator(
                mode="gauge+number",
                value=float(kpis["taux_alerte_pct"]),
                title={"text": "Part des opérations avec au moins une alerte"},
                number={"suffix": " %"},
                gauge={
                    "axis": {"range": [0, max(50, kpis["taux_alerte_pct"] * 1.1)]},
                    "bar": {"color": "#0d9488"},
                    "steps": [
                        {"range": [0, 5], "color": "#ecfdf5"},
                        {"range": [5, 20], "color": "#fef3c7"},
                        {"range": [20, 100], "color": "#fee2e2"},
                    ],
                },
            )
        )
        fig.update_layout(height=320, font=dict(color="#0f172a", size=13))
        apply_plotly(fig)
        show_plotly(fig)
        st.caption(
            "Ce n’est pas le rappel (« recall ») du détecteur : voir la section performance ci-dessous."
        )

    tx = data.transactions()
    if "note_transformation" in tx.columns:
        notes = tx["note_transformation"].notna().mean() * 100
        kpi_strip(
            [
                {
                    "label": "Traçabilité des transformations",
                    "value": f"{notes:.1f} %",
                    "hint": "Opérations avec note métier",
                }
            ]
        )

    section_title("Performance des règles vs fraude référence")
    perf_g = data.performance_globale_label()
    perf_r = data.performance_regles()
    kpi_strip(
        [
            {
                "label": "Transactions fraude réf.",
                "value": fmt_int(perf_g.get("nb_tx_fraude_label", 0)),
                "hint": "Labels source dans la période",
            },
            {
                "label": "Rappel approximatif",
                "value": f"{perf_g.get('rappel_pct', 0):.1f} %",
                "hint": "Part des tx fraude réf. ayant ≥ 1 alerte",
            },
        ]
    )
    if not perf_r.empty:
        plot = perf_r.copy()
        plot["precision_pct"] = (
            100.0 * plot["alertes_sur_tx_fraude"] / plot["nb_alertes"].clip(lower=1)
        )
        fig_perf = apply_plotly(
            px.bar(
                plot,
                x="regle",
                y="precision_pct",
                title="Parmi les alertes de chaque règle : part sur transaction fraude réf.",
                labels={"regle": "Règle", "precision_pct": "Part fraude réf. (%)"},
                text=[f"{v:.1f}%" for v in plot["precision_pct"]],
                color_discrete_sequence=["#c2410c"],
            )
        )
        fig_perf.update_traces(textposition="outside")
        show_plotly(fig_perf)
        st.dataframe(
            perf_r.rename(
                columns={
                    "regle": "Règle",
                    "nb_alertes": "Alertes",
                    "txs_avec_alerte": "Op. distinctes alertées",
                    "alertes_sur_tx_fraude": "Alertes sur tx fraude réf.",
                    "txs_fraude_ayant_alerte": "Tx fraude réf. touchées",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    section_title("Écarts à surveiller")
    compare = data.query(
        """
        SELECT
            sum(CASE WHEN is_fraud_label THEN 1 ELSE 0 END) AS fraude_label,
            (SELECT count(DISTINCT tx_id) FROM staging.stg_alerts) AS txs_avec_alerte
        FROM staging.stg_transactions
        """
    ).iloc[0]
    comparaison = pd.DataFrame(
        {
            "signal": [
                "Fraude référence (labels)",
                "Transactions avec alerte moteur",
            ],
            "nombre": [int(compare["fraude_label"]), int(compare["txs_avec_alerte"])],
        }
    )
    fig_cmp = px.bar(
        comparaison,
        x="signal",
        y="nombre",
        title="Fraude référence (labels) vs opérations touchées par le moteur",
        color="signal",
        text="nombre",
        color_discrete_sequence=["#e11d48", "#0d9488"],
    )
    fig_cmp.update_traces(textposition="outside")
    fig_cmp.update_layout(showlegend=False, xaxis_title="", yaxis_title="Nombre")
    show_plotly(fig_cmp)