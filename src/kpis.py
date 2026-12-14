from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SQL_PATH = PROJECT_ROOT / "sql/kpi_queries.sql"
MART_PATH = PROJECT_ROOT / "data/marts/main_analytics_table.parquet"
REPORT_PATH = PROJECT_ROOT / "reports/kpi_results.md"

KPI_PREVIEWS = {
    "Synthese globale": "SELECT * FROM kpi_global_summary;",
    "CA mensuel": "SELECT * FROM kpi_monthly_revenue ORDER BY month;",
    "Top categories": "SELECT * FROM kpi_top_categories LIMIT 20;",
    "Taux de retard mensuel": "SELECT * FROM kpi_late_delivery_rate ORDER BY month;",
    "Note moyenne mensuelle": "SELECT * FROM kpi_average_review_score ORDER BY month;",
    "Moyens de paiement": "SELECT * FROM kpi_payment_methods;",
    "CA par etat client": "SELECT * FROM kpi_revenue_by_customer_state LIMIT 15;",
    "Satisfaction par categorie": "SELECT * FROM kpi_satisfaction_by_category LIMIT 15;",
    "Retard par etat client": "SELECT * FROM kpi_delivery_by_customer_state LIMIT 15;",
}


def load_mart(mart_path: Path = MART_PATH) -> pd.DataFrame:
    if not mart_path.exists():
        raise FileNotFoundError(
            f"Table analytique introuvable: {mart_path}. "
            "Lancer d'abord `python -m src.build_marts`."
        )
    return pd.read_parquet(mart_path)


def filter_valid_sales(df: pd.DataFrame) -> pd.DataFrame:
    return df.loc[~df["is_canceled"].fillna(False)].copy()


def get_order_level(df: pd.DataFrame) -> pd.DataFrame:
    order_columns = [
        "order_id",
        "customer_unique_id",
        "seller_id",
        "order_status",
        "is_delivered",
        "is_canceled",
        "order_purchase_timestamp",
        "purchase_month",
        "purchase_year",
        "order_product_value",
        "order_freight_value",
        "order_total_item_value",
        "delivery_days",
        "delivery_delay_days",
        "delivered_late",
        "review_score_avg",
        "customer_state",
        "seller_state",
    ]
    available_columns = [column for column in order_columns if column in df.columns]
    return df.loc[:, available_columns].drop_duplicates("order_id").copy()


def compute_revenue(df: pd.DataFrame, price_column: str = "item_price") -> float:
    return float(df[price_column].sum())


def compute_orders(df: pd.DataFrame) -> int:
    return int(df["order_id"].nunique())


def compute_avg_order_value(df: pd.DataFrame) -> float:
    orders = compute_orders(df)
    if orders == 0:
        return np.nan
    return compute_revenue(df) / orders


def compute_avg_freight(df: pd.DataFrame, freight_column: str = "item_freight_value") -> float:
    return float(df[freight_column].mean())


def compute_avg_review_score(order_df: pd.DataFrame) -> float:
    return float(order_df["review_score_avg"].mean())


def compute_late_rate(order_df: pd.DataFrame) -> float:
    delivered_orders = order_df.loc[order_df["is_delivered"].fillna(False)].copy()
    if len(delivered_orders) == 0:
        return np.nan
    late_orders = delivered_orders["delivered_late"].fillna(False).sum()
    return float(late_orders / len(delivered_orders))


def compute_global_kpis(df: pd.DataFrame) -> pd.DataFrame:
    valid_sales = filter_valid_sales(df)
    valid_orders = get_order_level(valid_sales)

    rows = [
        {
            "kpi": "Chiffre d'affaires",
            "value": compute_revenue(valid_sales),
            "formula": "sum(item_price)",
            "interpretation": "Volume total vendu hors frais de livraison.",
        },
        {
            "kpi": "Commandes",
            "value": compute_orders(valid_sales),
            "formula": "count distinct order_id",
            "interpretation": "Activite commerciale reelle.",
        },
        {
            "kpi": "Panier moyen",
            "value": compute_avg_order_value(valid_sales),
            "formula": "CA / commandes",
            "interpretation": "Valeur moyenne par achat.",
        },
        {
            "kpi": "Frais de livraison moyens",
            "value": compute_avg_freight(valid_sales),
            "formula": "mean(item_freight_value)",
            "interpretation": "Poids logistique moyen par ligne de commande.",
        },
        {
            "kpi": "Note moyenne",
            "value": compute_avg_review_score(valid_orders),
            "formula": "mean(review_score_avg) au niveau commande",
            "interpretation": "Satisfaction client.",
        },
        {
            "kpi": "Taux de retard",
            "value": compute_late_rate(valid_orders),
            "formula": "commandes livrees en retard / commandes livrees",
            "interpretation": "Qualite operationnelle.",
        },
    ]
    return pd.DataFrame(rows)


def compute_monthly_kpis(df: pd.DataFrame) -> pd.DataFrame:
    valid_sales = filter_valid_sales(df)
    grouped = (
        valid_sales.groupby("purchase_month", dropna=False)
        .agg(
            revenue=("item_price", "sum"),
            freight=("item_freight_value", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_unique_id", "nunique"),
            items=("order_item_key", "count"),
        )
        .reset_index()
        .rename(columns={"purchase_month": "month"})
        .sort_values("month")
    )
    grouped["avg_order_value"] = grouped["revenue"] / grouped["orders"]
    return grouped


def compute_category_kpis(df: pd.DataFrame) -> pd.DataFrame:
    valid_sales = filter_valid_sales(df)
    grouped = (
        valid_sales.groupby("product_category_name_english", dropna=False)
        .agg(
            revenue=("item_price", "sum"),
            orders=("order_id", "nunique"),
            items=("order_item_key", "count"),
            avg_item_price=("item_price", "mean"),
        )
        .reset_index()
        .rename(columns={"product_category_name_english": "category"})
        .sort_values("revenue", ascending=False)
    )
    grouped["avg_order_value"] = grouped["revenue"] / grouped["orders"]
    return grouped


def compute_state_kpis(df: pd.DataFrame) -> pd.DataFrame:
    valid_sales = filter_valid_sales(df)
    grouped = (
        valid_sales.groupby("customer_state", dropna=False)
        .agg(
            revenue=("item_price", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_unique_id", "nunique"),
            items=("order_item_key", "count"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    grouped["avg_order_value"] = grouped["revenue"] / grouped["orders"]
    return grouped


def compute_seller_kpis(df: pd.DataFrame) -> pd.DataFrame:
    valid_sales = filter_valid_sales(df)
    grouped = (
        valid_sales.groupby("seller_id", dropna=False)
        .agg(
            revenue=("item_price", "sum"),
            orders=("order_id", "nunique"),
            items=("order_item_key", "count"),
            avg_review_score=("review_score_avg", "mean"),
            late_item_rate=("delivered_late", lambda values: values.fillna(False).mean()),
            seller_state=("seller_state", "first"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    grouped["avg_order_value"] = grouped["revenue"] / grouped["orders"]
    return grouped


def compute_rfm(df: pd.DataFrame, analysis_date: pd.Timestamp | None = None) -> pd.DataFrame:
    valid_sales = filter_valid_sales(df)
    if analysis_date is None:
        analysis_date = valid_sales["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

    rfm = (
        valid_sales.groupby("customer_unique_id")
        .agg(
            last_purchase=("order_purchase_timestamp", "max"),
            frequency=("order_id", "nunique"),
            monetary=("item_price", "sum"),
        )
        .reset_index()
    )
    rfm["recency"] = (analysis_date - rfm["last_purchase"]).dt.days
    return rfm.loc[
        :,
        ["customer_unique_id", "recency", "frequency", "monetary", "last_purchase"],
    ].sort_values("monetary", ascending=False)


def compare_pandas_sql(global_kpis: pd.DataFrame) -> pd.DataFrame:
    with create_connection() as connection:
        sql_global = connection.execute("SELECT * FROM kpi_global_summary;").fetchdf().iloc[0]
        sql_late_rate = connection.execute(
            """
            SELECT
                SUM(CASE WHEN delivered_late THEN 1 ELSE 0 END)::DOUBLE
                / NULLIF(COUNT(*), 0) AS late_rate
            FROM mart_valid_orders
            WHERE is_delivered = true;
            """
        ).fetchdf().iloc[0]["late_rate"]

    pandas_values = global_kpis.set_index("kpi")["value"]
    rows = [
        {
            "metric": "revenue",
            "pandas_value": pandas_values["Chiffre d'affaires"],
            "sql_value": float(sql_global["revenue"]),
        },
        {
            "metric": "orders",
            "pandas_value": pandas_values["Commandes"],
            "sql_value": float(sql_global["orders"]),
        },
        {
            "metric": "avg_order_value",
            "pandas_value": pandas_values["Panier moyen"],
            "sql_value": float(sql_global["avg_order_value"]),
        },
        {
            "metric": "avg_review_score",
            "pandas_value": pandas_values["Note moyenne"],
            "sql_value": float(sql_global["avg_review_score"]),
        },
        {
            "metric": "late_rate",
            "pandas_value": pandas_values["Taux de retard"],
            "sql_value": float(sql_late_rate),
        },
    ]
    comparison = pd.DataFrame(rows)
    comparison["absolute_gap"] = (
        comparison["pandas_value"] - comparison["sql_value"]
    ).abs()
    comparison["is_coherent"] = comparison["absolute_gap"] < 0.01
    return comparison


def create_connection() -> duckdb.DuckDBPyConnection:
    if not MART_PATH.exists():
        raise FileNotFoundError(
            f"Table analytique introuvable: {MART_PATH}. "
            "Lancer d'abord `python -m src.build_marts`."
        )

    if not SQL_PATH.exists():
        raise FileNotFoundError(f"Fichier SQL introuvable: {SQL_PATH}")

    connection = duckdb.connect(database=":memory:")
    sql = SQL_PATH.read_text(encoding="utf-8")
    sql = sql.replace(
        "read_parquet('data/marts/main_analytics_table.parquet')",
        f"read_parquet('{MART_PATH.as_posix()}')",
    )
    connection.execute(sql)
    return connection


def run_kpi_queries(
    connection: duckdb.DuckDBPyConnection,
) -> dict[str, pd.DataFrame]:
    return {
        title: connection.execute(query).fetchdf()
        for title, query in KPI_PREVIEWS.items()
    }


def save_kpi_report(
    results: dict[str, pd.DataFrame],
    output_path: Path = REPORT_PATH,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# EcomVision - Resultats KPI DuckDB",
        "",
        "Ce rapport est genere par `python -m src.kpis` a partir des vues definies dans `sql/kpi_queries.sql`.",
        "",
    ]

    for title, df in results.items():
        lines.extend(
            [
                f"## {title}",
                "",
                _dataframe_to_markdown(df),
                "",
            ]
        )

    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rapport KPI sauvegarde: {output_path}")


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
    with create_connection() as connection:
        results = run_kpi_queries(connection)
        save_kpi_report(results)

        print("\nApercu KPI:")
        for title, df in results.items():
            print(f"- {title}: {len(df):,} lignes")


if __name__ == "__main__":
    main()
