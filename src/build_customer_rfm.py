from pathlib import Path

import pandas as pd

from src.kpis import MART_PATH, PROJECT_ROOT, filter_valid_sales, load_mart


RFM_OUTPUT_PATH = PROJECT_ROOT / "data/marts/mart_customers_rfm.parquet"
RFM_REPORT_PATH = PROJECT_ROOT / "reports/customer_rfm_report.md"


def build_customer_rfm(
    mart: pd.DataFrame,
    analysis_date: pd.Timestamp | None = None,
) -> pd.DataFrame:
    valid_sales = filter_valid_sales(mart)

    if analysis_date is None:
        analysis_date = valid_sales["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

    customer_profile = (
        valid_sales.sort_values("order_purchase_timestamp")
        .groupby("customer_unique_id", as_index=False)
        .agg(
            customer_state=("customer_state", "last"),
            customer_city=("customer_city", "last"),
            first_purchase_date=("order_purchase_timestamp", "min"),
            last_purchase_date=("order_purchase_timestamp", "max"),
            frequency=("order_id", "nunique"),
            monetary=("item_price", "sum"),
            freight_total=("item_freight_value", "sum"),
            items_total=("order_item_key", "count"),
            avg_review_score=("review_score_avg", "mean"),
        )
    )
    customer_profile["analysis_date"] = analysis_date.normalize()
    customer_profile["recency"] = (
        analysis_date - customer_profile["last_purchase_date"]
    ).dt.days
    customer_profile["avg_order_value"] = (
        customer_profile["monetary"] / customer_profile["frequency"]
    )
    customer_profile["customer_lifetime_days"] = (
        customer_profile["last_purchase_date"] - customer_profile["first_purchase_date"]
    ).dt.days

    ordered_columns = [
        "customer_unique_id",
        "customer_state",
        "customer_city",
        "analysis_date",
        "first_purchase_date",
        "last_purchase_date",
        "recency",
        "frequency",
        "monetary",
        "avg_order_value",
        "freight_total",
        "items_total",
        "avg_review_score",
        "customer_lifetime_days",
    ]
    return customer_profile.loc[:, ordered_columns].sort_values(
        ["monetary", "frequency"], ascending=[False, False]
    )


def build_rfm_quality_summary(rfm: pd.DataFrame, mart: pd.DataFrame) -> pd.DataFrame:
    valid_sales = filter_valid_sales(mart)
    expected_customers = valid_sales["customer_unique_id"].nunique()
    expected_revenue = valid_sales["item_price"].sum()
    expected_orders = valid_sales["order_id"].nunique()

    rows = [
        {
            "controle": "Granularite client",
            "statut": rfm["customer_unique_id"].is_unique,
            "detail": "La table contient 1 ligne par customer_unique_id.",
        },
        {
            "controle": "Nombre de clients",
            "statut": len(rfm) == expected_customers,
            "detail": f"rfm={len(rfm):,}, attendu={expected_customers:,}",
        },
        {
            "controle": "CA client coherent",
            "statut": abs(rfm["monetary"].sum() - expected_revenue) < 0.01,
            "detail": f"rfm={rfm['monetary'].sum():,.2f}, ventes={expected_revenue:,.2f}",
        },
        {
            "controle": "Commandes client coherentes",
            "statut": int(rfm["frequency"].sum()) == expected_orders,
            "detail": f"somme frequency={int(rfm['frequency'].sum()):,}, commandes={expected_orders:,}",
        },
        {
            "controle": "Recency non negative",
            "statut": rfm["recency"].ge(0).all(),
            "detail": "Recency = date max dataset + 1 jour - derniere date d'achat.",
        },
        {
            "controle": "Frequency positive",
            "statut": rfm["frequency"].ge(1).all(),
            "detail": "Tous les clients RFM ont au moins une commande valide.",
        },
        {
            "controle": "Monetary non negatif",
            "statut": rfm["monetary"].ge(0).all(),
            "detail": "Le CA client est positif ou nul.",
        },
    ]
    summary = pd.DataFrame(rows)
    summary["statut"] = summary["statut"].map({True: "OK", False: "A verifier"})

    info_rows = pd.DataFrame(
        [
            {
                "controle": "Date d'analyse",
                "statut": "INFO",
                "detail": str(rfm["analysis_date"].iloc[0].date()),
            },
            {
                "controle": "Clients RFM",
                "statut": "INFO",
                "detail": f"{len(rfm):,}",
            },
            {
                "controle": "Commandes distinctes",
                "statut": "INFO",
                "detail": f"{expected_orders:,}",
            },
            {
                "controle": "CA total",
                "statut": "INFO",
                "detail": f"{rfm['monetary'].sum():,.2f}",
            },
        ]
    )
    return pd.concat([summary, info_rows], ignore_index=True)


def save_customer_rfm(
    rfm: pd.DataFrame,
    output_path: Path = RFM_OUTPUT_PATH,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rfm.to_parquet(output_path, index=False)
    print(f"Table RFM sauvegardee: {output_path} ({len(rfm):,} clients)")
    return output_path


def save_rfm_report(
    quality_summary: pd.DataFrame,
    rfm: pd.DataFrame,
    output_path: Path = RFM_REPORT_PATH,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# EcomVision - Rapport table client RFM",
        "",
        "Ce rapport controle la table `data/marts/mart_customers_rfm.parquet`.",
        "",
        "## Formules",
        "",
        "- `recency` = date max du dataset + 1 jour - derniere date d'achat client.",
        "- `frequency` = nombre de commandes distinctes du client.",
        "- `monetary` = somme du chiffre d'affaires produit du client.",
        "",
        "## Controles",
        "",
        _dataframe_to_markdown(quality_summary),
        "",
        "## Top 10 clients par monetary",
        "",
        _dataframe_to_markdown(
            rfm.head(10).loc[
                :,
                [
                    "customer_unique_id",
                    "recency",
                    "frequency",
                    "monetary",
                    "avg_order_value",
                    "customer_state",
                ],
            ]
        ),
        "",
    ]
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rapport RFM sauvegarde: {output_path}")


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
    mart = load_mart(MART_PATH)
    rfm = build_customer_rfm(mart)
    output_path = save_customer_rfm(rfm)
    quality_summary = build_rfm_quality_summary(rfm, mart)
    save_rfm_report(quality_summary, rfm)

    print(f"\nSegmentation RFM terminee: {output_path}")


if __name__ == "__main__":
    main()
