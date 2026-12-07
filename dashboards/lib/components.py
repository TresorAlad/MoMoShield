from __future__ import annotations

import streamlit as st


def page_header(title: str, subtitle: str | None = None) -> None:
    st.title(title)
    if subtitle:
        st.caption(subtitle)


def section_title(title: str) -> None:
    st.markdown(f'<p class="section-title">{title}</p>', unsafe_allow_html=True)


def kpi_strip(items: list[dict]) -> None:
    """KPI sans faux « delta » : valeur + légende explicite en caption."""
    cols = st.columns(len(items))
    for col, item in zip(cols, items, strict=False):
        with col:
            st.metric(item["label"], item["value"])
            hint = item.get("hint")
            if hint:
                st.markdown(f'<p class="ms-kpi-hint">{hint}</p>', unsafe_allow_html=True)


def period_banner(periode: dict) -> None:
    debut = periode.get("date_debut", "n/d")
    fin = periode.get("date_fin", "n/d")
    nb = periode.get("nb_transactions", 0)
    alertes = periode.get("nb_alertes", 0)
    villes = periode.get("nb_villes", 0)
    st.markdown(
        f"""
        <div class="ms-period-banner">
          <strong>Périmètre affiché</strong> · PostgreSQL <code>staging</code>
          · du <strong>{debut}</strong> au <strong>{fin}</strong>
          · <strong>{_fmt_int(nb)}</strong> opérations
          · <strong>{_fmt_int(alertes)}</strong> alertes enregistrées
          · <strong>{villes}</strong> villes
        </div>
        """,
        unsafe_allow_html=True,
    )


def glossary_block() -> None:
    with st.expander("Lire les définitions (alerte, score, fraude référence)", expanded=False):
        st.markdown(
            """
            - **Alerte** : signal émis par une **règle** du moteur temps réel (R1–R6), aligné sur les
              typologies GSMA. Ce n’est **pas** une décision métier ni une condamnation.
            - **Score** : intensité de la règle (souvent entre 0 et 1). Les règles ne sont **pas**
              calibrées pareil : on compare surtout **au sein d’une même règle**.
            - **Fraude référence** : champ `is_fraud_label` dans les données sources (PaySim / scénarios).
              Sert à **évaluer** le moteur, pas à décrire la fraude réelle au Togo.
            - **Taux d’alerte** : part des opérations ayant **au moins une alerte** — différent du taux
              de fraude référence.
            """
        )


def _fmt_int(n) -> str:
    try:
        return f"{int(n):,}".replace(",", "\u202f")
    except (TypeError, ValueError):
        return str(n)