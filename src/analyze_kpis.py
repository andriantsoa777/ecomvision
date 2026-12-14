from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.kpis import create_connection


REPORT_PATH = Path("reports/kpi_analysis_report.md")
FIGURES_DIR = Path("reports/figures")


def load_analysis_tables() -> dict[str, pd.DataFrame]:
    with create_connection() as connection:
        return {
            "global_summary": connection.execute(
                """
                WITH late AS (
                    SELECT
                        COUNT(*) AS delivered_orders,
                        SUM(CASE WHEN delivered_late THEN 1 ELSE 0 END) AS late_orders,
                        AVG(delivery_days) AS avg_delivery_days
                    FROM mart_valid_orders
                    WHERE is_delivered = true
                ),
                status AS (
                    SELECT
                        COUNT(*) AS total_orders,
                        SUM(CASE WHEN is_canceled THEN 1 ELSE 0 END) AS canceled_orders
                    FROM mart_orders
                )
                SELECT
                    g.revenue,
                    g.freight_revenue,
                    g.total_revenue_with_freight,
                    g.orders,
                    g.customers,
                    g.items_sold,
                    g.avg_order_value,
                    g.avg_review_score,
                    ROUND(100.0 * late.late_orders / NULLIF(late.delivered_orders, 0), 2) AS late_delivery_rate_pct,
                    ROUND(late.avg_delivery_days, 2) AS avg_delivery_days,
                    status.total_orders,
                    status.canceled_orders,
                    ROUND(100.0 * status.canceled_orders / NULLIF(status.total_orders, 0), 2) AS canceled_order_rate_pct
                FROM kpi_global_summary AS g
                CROSS JOIN late
                CROSS JOIN status;
                """
            ).fetchdf(),
            "monthly_revenue": connection.execute(
                "SELECT * FROM kpi_monthly_revenue ORDER BY month;"
            ).fetchdf(),
            "top_categories": connection.execute(
                "SELECT * FROM kpi_top_categories LIMIT 20;"
            ).fetchdf(),
            "late_delivery": connection.execute(
                "SELECT * FROM kpi_late_delivery_rate ORDER BY month;"
            ).fetchdf(),
            "review_score": connection.execute(
                "SELECT * FROM kpi_average_review_score ORDER BY month;"
            ).fetchdf(),
            "payment_methods": connection.execute(
                "SELECT * FROM kpi_payment_methods;"
            ).fetchdf(),
            "state_revenue": connection.execute(
                "SELECT * FROM kpi_revenue_by_customer_state LIMIT 15;"
            ).fetchdf(),
            "category_satisfaction": connection.execute(
                "SELECT * FROM kpi_satisfaction_by_category LIMIT 15;"
            ).fetchdf(),
            "state_delivery": connection.execute(
                "SELECT * FROM kpi_delivery_by_customer_state LIMIT 15;"
            ).fetchdf(),
        }


def build_insights(tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    global_summary = tables["global_summary"].iloc[0]
    monthly = tables["monthly_revenue"]
    full_months = monthly[monthly["orders"] >= 100].copy()
    top_categories = tables["top_categories"]
    late_delivery = tables["late_delivery"]
    reviewed_months = tables["review_score"]
    payment_methods = tables["payment_methods"]

    best_month = full_months.sort_values("revenue", ascending=False).iloc[0]
    weakest_full_month = full_months.sort_values("revenue", ascending=True).iloc[0]
    top_category = top_categories.iloc[0]
    top_5_share = top_categories.head(5)["revenue"].sum() / global_summary["revenue"] * 100
    late_months_with_volume = late_delivery[late_delivery["delivered_orders"] >= 100]
    worst_late_month = late_months_with_volume.sort_values(
        "late_delivery_rate_pct", ascending=False
    ).iloc[0]
    reviewed_months_with_volume = reviewed_months[reviewed_months["reviewed_orders"] >= 100]
    lowest_review_month = reviewed_months_with_volume.sort_values(
        "avg_review_score", ascending=True
    ).iloc[0]
    main_payment = payment_methods.iloc[0]
    payment_share = main_payment["orders"] / payment_methods["orders"].sum() * 100

    return {
        "global": (
            f"Le CA hors commandes annulees atteint {global_summary['revenue']:,.2f}, "
            f"pour {int(global_summary['orders']):,} commandes et "
            f"{int(global_summary['customers']):,} clients uniques."
        ),
        "sales": (
            f"Le meilleur mois complet est {best_month['month']} avec "
            f"{best_month['revenue']:,.2f} de CA. Le mois complet le plus faible est "
            f"{weakest_full_month['month']} avec {weakest_full_month['revenue']:,.2f}."
        ),
        "categories": (
            f"La categorie la plus contributrice est {top_category['category']} "
            f"avec {top_category['revenue']:,.2f} de CA. Les 5 premieres categories "
            f"representent {top_5_share:.2f}% du CA total."
        ),
        "delivery": (
            f"Le taux de retard global est {global_summary['late_delivery_rate_pct']:.2f}%. "
            f"Le mois avec le taux de retard le plus eleve est {worst_late_month['month']} "
            f"avec {worst_late_month['late_delivery_rate_pct']:.2f}%."
        ),
        "satisfaction": (
            f"La note moyenne globale est {global_summary['avg_review_score']:.2f}/5. "
            f"Le mois avec la note moyenne la plus faible est {lowest_review_month['month']} "
            f"avec {lowest_review_month['avg_review_score']:.2f}/5."
        ),
        "payment": (
            f"Le moyen de paiement principal est {main_payment['primary_payment_type']} "
            f"avec {payment_share:.2f}% des commandes payees."
        ),
    }


def save_figures(tables: dict[str, pd.DataFrame]) -> dict[str, Path]:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    figure_paths = {
        "monthly_revenue": FIGURES_DIR / "kpi_monthly_revenue.png",
        "top_categories": FIGURES_DIR / "kpi_top_categories.png",
        "late_delivery": FIGURES_DIR / "kpi_late_delivery_rate.png",
        "review_score": FIGURES_DIR / "kpi_average_review_score.png",
    }

    _plot_monthly_revenue(tables["monthly_revenue"], figure_paths["monthly_revenue"])
    _plot_top_categories(tables["top_categories"].head(10), figure_paths["top_categories"])
    _plot_late_delivery(tables["late_delivery"], figure_paths["late_delivery"])
    _plot_review_score(tables["review_score"], figure_paths["review_score"])

    return figure_paths


def _plot_monthly_revenue(df: pd.DataFrame, output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(df["month"], df["revenue"], marker="o", linewidth=2)
    ax.set_title("Chiffre d'affaires mensuel")
    ax.set_xlabel("Mois")
    ax.set_ylabel("CA")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def _plot_top_categories(df: pd.DataFrame, output_path: Path) -> None:
    plot_df = df.sort_values("revenue", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(plot_df["category"], plot_df["revenue"])
    ax.set_title("Top 10 categories par chiffre d'affaires")
    ax.set_xlabel("CA")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def _plot_late_delivery(df: pd.DataFrame, output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(df["month"], df["late_delivery_rate_pct"], marker="o", color="#b23a48")
    ax.set_title("Taux de retard mensuel")
    ax.set_xlabel("Mois")
    ax.set_ylabel("Retard (%)")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def _plot_review_score(df: pd.DataFrame, output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(df["month"], df["avg_review_score"], marker="o", color="#2f6f4e")
    ax.set_title("Note moyenne mensuelle")
    ax.set_xlabel("Mois")
    ax.set_ylabel("Note / 5")
    ax.set_ylim(0, 5)
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def save_analysis_report(
    tables: dict[str, pd.DataFrame],
    insights: dict[str, str],
    figure_paths: dict[str, Path],
    output_path: Path = REPORT_PATH,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    relative_figures = {
        name: path.relative_to(output_path.parent).as_posix()
        for name, path in figure_paths.items()
    }
    global_summary = tables["global_summary"].copy()
    global_summary = global_summary.T.reset_index()
    global_summary.columns = ["kpi", "value"]
    global_summary["value"] = [
        _format_kpi_value(kpi, value)
        for kpi, value in zip(global_summary["kpi"], global_summary["value"], strict=True)
    ]

    lines = [
        "# EcomVision - Analyse des KPI principaux",
        "",
        "Ce rapport est genere par `python -m src.analyze_kpis` a partir des vues DuckDB de `sql/kpi_queries.sql`.",
        "",
        "## Synthese executive",
        "",
        *[f"- {insight}" for insight in insights.values()],
        "",
        "## KPI globaux",
        "",
        _dataframe_to_markdown(global_summary),
        "",
        "## Graphiques",
        "",
        f"![Chiffre d'affaires mensuel]({relative_figures['monthly_revenue']})",
        "",
        f"![Top categories]({relative_figures['top_categories']})",
        "",
        f"![Taux de retard mensuel]({relative_figures['late_delivery']})",
        "",
        f"![Note moyenne mensuelle]({relative_figures['review_score']})",
        "",
        "## Top categories",
        "",
        _dataframe_to_markdown(tables["top_categories"].head(10)),
        "",
        "## Geographie - Top etats clients",
        "",
        _dataframe_to_markdown(tables["state_revenue"].head(10)),
        "",
        "## Logistique - Etats les plus en retard",
        "",
        _dataframe_to_markdown(tables["state_delivery"].head(10)),
        "",
        "## Satisfaction - Categories a surveiller",
        "",
        _dataframe_to_markdown(tables["category_satisfaction"].head(10)),
        "",
        "## Moyens de paiement",
        "",
        _dataframe_to_markdown(tables["payment_methods"]),
        "",
    ]
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rapport d'analyse KPI sauvegarde: {output_path}")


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


def _format_kpi_value(kpi: str, value: object) -> str:
    if pd.isna(value):
        return ""

    integer_kpis = {
        "orders",
        "customers",
        "items_sold",
        "total_orders",
        "canceled_orders",
    }
    percent_kpis = {
        "late_delivery_rate_pct",
        "canceled_order_rate_pct",
    }
    score_kpis = {
        "avg_review_score",
    }
    days_kpis = {
        "avg_delivery_days",
    }

    numeric_value = float(value)
    if kpi in integer_kpis:
        return f"{numeric_value:,.0f}"
    if kpi in percent_kpis:
        return f"{numeric_value:.2f}%"
    if kpi in score_kpis:
        return f"{numeric_value:.2f}/5"
    if kpi in days_kpis:
        return f"{numeric_value:.2f} jours"
    return f"{numeric_value:,.2f}"


def main() -> None:
    tables = load_analysis_tables()
    insights = build_insights(tables)
    figure_paths = save_figures(tables)
    save_analysis_report(tables, insights, figure_paths)

    print("\nAnalyse KPI terminee:")
    for insight in insights.values():
        print(f"- {insight}")


if __name__ == "__main__":
    main()
