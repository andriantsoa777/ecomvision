from pathlib import Path

import pandas as pd

from src.kpis import PROJECT_ROOT


RFM_INPUT_PATH = PROJECT_ROOT / "data/marts/mart_customers_rfm.parquet"
SEGMENT_OUTPUT_PATH = PROJECT_ROOT / "data/marts/mart_customers_segments.parquet"
SEGMENT_REPORT_PATH = PROJECT_ROOT / "reports/customer_segments_report.md"

SEGMENT_ACTIONS = {
    "VIP": "Recompense, acces prioritaire, offre premium.",
    "Fideles": "Bundles ou offres pour augmenter le panier moyen.",
    "Nouveaux": "Sequence de bienvenue et incitation au second achat.",
    "A risque": "Campagne de reactivation personnalisee.",
    "Perdus": "Derniere offre ou exclusion des campagnes couteuses.",
    "Prometteurs": "Offre de decouverte et recommandation personnalisee.",
    "Standards": "Animation marketing standard et suivi de l'evolution RFM.",
}


def load_customer_rfm(input_path: Path = RFM_INPUT_PATH) -> pd.DataFrame:
    if not input_path.exists():
        raise FileNotFoundError(
            f"Table RFM introuvable: {input_path}. "
            "Lancer d'abord `python -m src.build_customer_rfm`."
        )
    return pd.read_parquet(input_path)


def add_rfm_scores(rfm: pd.DataFrame) -> pd.DataFrame:
    scored = rfm.copy()
    scored["r_score"] = _quantile_score(scored["recency"], ascending=False)
    scored["f_score"] = _quantile_score(scored["frequency"], ascending=True)
    scored["m_score"] = _quantile_score(scored["monetary"], ascending=True)
    scored["rfm_score"] = (
        scored["r_score"].astype(str)
        + scored["f_score"].astype(str)
        + scored["m_score"].astype(str)
    )
    scored["rfm_total_score"] = scored[["r_score", "f_score", "m_score"]].sum(axis=1)
    return scored


def _quantile_score(values: pd.Series, ascending: bool) -> pd.Series:
    ranked_values = values.rank(method="first", ascending=ascending)
    return pd.qcut(
        ranked_values,
        q=5,
        labels=[1, 2, 3, 4, 5],
    ).astype("int64")


def assign_marketing_segments(scored_rfm: pd.DataFrame) -> pd.DataFrame:
    segmented = scored_rfm.copy()
    segmented["segment"] = "Standards"

    is_vip = (
        segmented["r_score"].ge(4)
        & segmented["frequency"].ge(2)
        & segmented["m_score"].ge(4)
    )
    is_loyal = (
        segmented["frequency"].ge(2)
        & segmented["m_score"].between(2, 4)
        & segmented["r_score"].ge(3)
    )
    is_new = segmented["r_score"].ge(4) & segmented["frequency"].eq(1)
    is_at_risk = segmented["r_score"].le(2) & (
        segmented["frequency"].ge(2) | segmented["m_score"].ge(4)
    )
    is_lost = (
        segmented["r_score"].eq(1)
        & segmented["frequency"].eq(1)
        & segmented["m_score"].le(2)
    )
    is_promising = segmented["r_score"].ge(3) & segmented["m_score"].ge(4)

    segmented.loc[is_promising, "segment"] = "Prometteurs"
    segmented.loc[is_loyal, "segment"] = "Fideles"
    segmented.loc[is_new, "segment"] = "Nouveaux"
    segmented.loc[is_at_risk, "segment"] = "A risque"
    segmented.loc[is_lost, "segment"] = "Perdus"
    segmented.loc[is_vip, "segment"] = "VIP"
    segmented["recommended_action"] = segmented["segment"].map(SEGMENT_ACTIONS)

    return segmented


def build_customer_segments(rfm: pd.DataFrame) -> pd.DataFrame:
    scored = add_rfm_scores(rfm)
    segmented = assign_marketing_segments(scored)
    ordered_columns = [
        "customer_unique_id",
        "segment",
        "recommended_action",
        "r_score",
        "f_score",
        "m_score",
        "rfm_score",
        "rfm_total_score",
        "recency",
        "frequency",
        "monetary",
        "avg_order_value",
        "first_purchase_date",
        "last_purchase_date",
        "analysis_date",
        "customer_state",
        "customer_city",
        "freight_total",
        "items_total",
        "avg_review_score",
        "customer_lifetime_days",
    ]
    return segmented.loc[:, ordered_columns].sort_values(
        ["segment", "rfm_total_score", "monetary"],
        ascending=[True, False, False],
    )


def summarize_segments(segmented: pd.DataFrame) -> pd.DataFrame:
    total_customers = len(segmented)
    total_revenue = segmented["monetary"].sum()
    summary = (
        segmented.groupby("segment", as_index=False)
        .agg(
            customers=("customer_unique_id", "nunique"),
            revenue=("monetary", "sum"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            avg_order_value=("avg_order_value", "mean"),
        )
        .sort_values("revenue", ascending=False)
    )
    summary["customer_share_pct"] = summary["customers"] / total_customers * 100
    summary["revenue_share_pct"] = summary["revenue"] / total_revenue * 100
    summary["recommended_action"] = summary["segment"].map(SEGMENT_ACTIONS)

    ordered_columns = [
        "segment",
        "customers",
        "customer_share_pct",
        "revenue",
        "revenue_share_pct",
        "avg_recency",
        "avg_frequency",
        "avg_monetary",
        "avg_order_value",
        "recommended_action",
    ]
    return summary.loc[:, ordered_columns]


def build_segment_quality_summary(segmented: pd.DataFrame, rfm: pd.DataFrame) -> pd.DataFrame:
    rows = [
        {
            "controle": "Granularite client",
            "statut": segmented["customer_unique_id"].is_unique,
            "detail": "La table segmentee garde 1 ligne par customer_unique_id.",
        },
        {
            "controle": "Nombre de clients conserve",
            "statut": len(segmented) == len(rfm),
            "detail": f"segments={len(segmented):,}, rfm={len(rfm):,}",
        },
        {
            "controle": "Scores R entre 1 et 5",
            "statut": segmented["r_score"].between(1, 5).all(),
            "detail": "Recency est scoree en inverse : plus recent = meilleur score.",
        },
        {
            "controle": "Scores F entre 1 et 5",
            "statut": segmented["f_score"].between(1, 5).all(),
            "detail": "Frequency elevee = meilleur score.",
        },
        {
            "controle": "Scores M entre 1 et 5",
            "statut": segmented["m_score"].between(1, 5).all(),
            "detail": "Monetary eleve = meilleur score.",
        },
        {
            "controle": "Segments renseignes",
            "statut": segmented["segment"].notna().all(),
            "detail": "Tous les clients ont un segment marketing.",
        },
        {
            "controle": "Actions renseignees",
            "statut": segmented["recommended_action"].notna().all(),
            "detail": "Chaque segment a une action recommandee.",
        },
    ]
    summary = pd.DataFrame(rows)
    summary["statut"] = summary["statut"].map({True: "OK", False: "A verifier"})
    return summary


def save_customer_segments(
    segmented: pd.DataFrame,
    output_path: Path = SEGMENT_OUTPUT_PATH,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    segmented.to_parquet(output_path, index=False)
    print(f"Table segments sauvegardee: {output_path} ({len(segmented):,} clients)")
    return output_path


def save_segment_report(
    segment_summary: pd.DataFrame,
    quality_summary: pd.DataFrame,
    output_path: Path = SEGMENT_REPORT_PATH,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# EcomVision - Rapport segments marketing RFM",
        "",
        "Ce rapport resume les segments marketing construits a partir des scores RFM.",
        "",
        "## Logique de scoring",
        "",
        "- `r_score` : score Recency de 1 a 5. Plus le client est recent, plus le score est eleve.",
        "- `f_score` : score Frequency de 1 a 5. Plus le client commande souvent, plus le score est eleve.",
        "- `m_score` : score Monetary de 1 a 5. Plus le client genere de CA, plus le score est eleve.",
        "- `rfm_score` : concatenation de R, F et M, par exemple 555.",
        "",
        "## Controles",
        "",
        _dataframe_to_markdown(quality_summary),
        "",
        "## Synthese par segment",
        "",
        _dataframe_to_markdown(segment_summary),
        "",
    ]
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rapport segments sauvegarde: {output_path}")


def _dataframe_to_markdown(df: pd.DataFrame) -> str:
    if df.empty:
        return "Aucun resultat."

    formatted = df.copy()
    for column in formatted.columns:
        if pd.api.types.is_float_dtype(formatted[column]):
            formatted[column] = formatted[column].map(
                lambda value: "" if pd.isna(value) else f"{value:,.2f}"
            )
        else:
            formatted[column] = formatted[column].map(
                lambda value: "" if pd.isna(value) else str(value)
            )

    columns = list(formatted.columns)
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    rows = []

    for _, row in formatted.iterrows():
        values = [str(row[column]).replace("|", "/") for column in columns]
        rows.append("| " + " | ".join(values) + " |")

    return "\n".join([header, separator, *rows])


def main() -> None:
    rfm = load_customer_rfm()
    segmented = build_customer_segments(rfm)
    segment_summary = summarize_segments(segmented)
    quality_summary = build_segment_quality_summary(segmented, rfm)
    save_customer_segments(segmented)
    save_segment_report(segment_summary, quality_summary)

    print("\nSegments marketing crees:")
    print(segment_summary.loc[:, ["segment", "customers", "revenue", "recommended_action"]])


if __name__ == "__main__":
    main()
