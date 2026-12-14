from pathlib import Path

import pandas as pd

from src.load_data import load_raw_tables


PROCESSED_DIR = Path("data/processed")

ORDER_DATE_COLUMNS = [
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

REVIEW_DATE_COLUMNS = [
    "review_creation_date",
    "review_answer_timestamp",
]


def _convert_datetime_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    df = df.copy()
    for column in columns:
        df[column] = pd.to_datetime(df[column], errors="coerce")
    return df


def _standardize_city_state(df: pd.DataFrame, city_column: str, state_column: str) -> pd.DataFrame:
    df = df.copy()
    df[city_column] = df[city_column].astype("string").str.strip().str.lower()
    df[state_column] = df[state_column].astype("string").str.strip().str.upper()
    return df


def clean_orders(orders: pd.DataFrame) -> pd.DataFrame:
    orders = _convert_datetime_columns(orders, ORDER_DATE_COLUMNS)
    orders = orders.drop_duplicates(subset=["order_id"]).copy()

    orders["purchase_month"] = orders["order_purchase_timestamp"].dt.strftime("%Y-%m")
    orders["delivery_days"] = (
        orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400
    orders["delivery_delay_days"] = (
        orders["order_delivered_customer_date"] - orders["order_estimated_delivery_date"]
    ).dt.days
    has_delivery_dates = (
        orders["order_delivered_customer_date"].notna()
        & orders["order_estimated_delivery_date"].notna()
    )
    orders["delivered_late"] = pd.Series(pd.NA, index=orders.index, dtype="boolean")
    orders.loc[has_delivery_dates, "delivered_late"] = (
        orders.loc[has_delivery_dates, "order_delivered_customer_date"]
        > orders.loc[has_delivery_dates, "order_estimated_delivery_date"]
    ).astype("boolean")

    return orders


def clean_order_items(order_items: pd.DataFrame) -> pd.DataFrame:
    order_items = _convert_datetime_columns(order_items, ["shipping_limit_date"])
    order_items = order_items.drop_duplicates(subset=["order_id", "order_item_id"]).copy()
    return order_items


def clean_customers(customers: pd.DataFrame) -> pd.DataFrame:
    customers = customers.drop_duplicates(subset=["customer_id"]).copy()
    customers = _standardize_city_state(customers, "customer_city", "customer_state")
    return customers


def clean_products(
    products: pd.DataFrame,
    category_translation: pd.DataFrame,
) -> pd.DataFrame:
    products = products.rename(
        columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        }
    )
    products = products.drop_duplicates(subset=["product_id"]).copy()
    products["product_category_name"] = products["product_category_name"].fillna("unknown")

    category_translation = category_translation.drop_duplicates(
        subset=["product_category_name"]
    ).copy()

    products = products.merge(
        category_translation,
        on="product_category_name",
        how="left",
    )
    products["product_category_name_english"] = products[
        "product_category_name_english"
    ].fillna(products["product_category_name"])

    return products


def clean_sellers(sellers: pd.DataFrame) -> pd.DataFrame:
    sellers = sellers.drop_duplicates(subset=["seller_id"]).copy()
    sellers = _standardize_city_state(sellers, "seller_city", "seller_state")
    return sellers


def clean_payments(payments: pd.DataFrame) -> pd.DataFrame:
    payments = payments.drop_duplicates(subset=["order_id", "payment_sequential"]).copy()
    payments["payment_type"] = payments["payment_type"].astype("string").str.strip().str.lower()
    return payments


def clean_reviews(reviews: pd.DataFrame) -> pd.DataFrame:
    reviews = _convert_datetime_columns(reviews, REVIEW_DATE_COLUMNS)
    reviews = reviews.drop_duplicates().copy()
    reviews["review_comment_title"] = reviews["review_comment_title"].fillna("")
    reviews["review_comment_message"] = reviews["review_comment_message"].fillna("")
    reviews["has_review_comment"] = reviews["review_comment_message"].str.strip().ne("")
    return reviews


def clean_geolocation(geolocation: pd.DataFrame) -> pd.DataFrame:
    geolocation = geolocation.drop_duplicates().copy()
    geolocation = _standardize_city_state(
        geolocation,
        "geolocation_city",
        "geolocation_state",
    )
    return geolocation


def clean_category_translation(category_translation: pd.DataFrame) -> pd.DataFrame:
    category_translation = category_translation.drop_duplicates(
        subset=["product_category_name"]
    ).copy()
    category_translation["product_category_name"] = (
        category_translation["product_category_name"].astype("string").str.strip()
    )
    category_translation["product_category_name_english"] = (
        category_translation["product_category_name_english"].astype("string").str.strip()
    )
    return category_translation


def clean_all_tables(
    raw_tables: dict[str, pd.DataFrame] | None = None,
) -> dict[str, pd.DataFrame]:
    if raw_tables is None:
        raw_tables = load_raw_tables(verbose=False)

    category_translation = clean_category_translation(raw_tables["category_translation"])

    return {
        "orders": clean_orders(raw_tables["orders"]),
        "order_items": clean_order_items(raw_tables["order_items"]),
        "customers": clean_customers(raw_tables["customers"]),
        "products": clean_products(raw_tables["products"], category_translation),
        "payments": clean_payments(raw_tables["payments"]),
        "reviews": clean_reviews(raw_tables["reviews"]),
        "sellers": clean_sellers(raw_tables["sellers"]),
        "geolocation": clean_geolocation(raw_tables["geolocation"]),
        "category_translation": category_translation,
    }


def save_processed_tables(
    tables: dict[str, pd.DataFrame],
    processed_dir: Path = PROCESSED_DIR,
) -> None:
    processed_dir.mkdir(parents=True, exist_ok=True)
    for table_name, df in tables.items():
        output_path = processed_dir / f"{table_name}.parquet"
        df.to_parquet(output_path, index=False)
        print(f"Table sauvegardee: {output_path} ({len(df):,} lignes)")


def build_quality_summary(
    raw_tables: dict[str, pd.DataFrame],
    clean_tables: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    checks = [
        {
            "controle": "Dates orders converties",
            "statut": all(
                pd.api.types.is_datetime64_any_dtype(clean_tables["orders"][column])
                for column in ORDER_DATE_COLUMNS
            ),
            "detail": "Toutes les colonnes de dates de commandes sont en datetime.",
        },
        {
            "controle": "Date shipping_limit_date convertie",
            "statut": pd.api.types.is_datetime64_any_dtype(
                clean_tables["order_items"]["shipping_limit_date"]
            ),
            "detail": "La date limite d'expedition est en datetime.",
        },
        {
            "controle": "Dates reviews converties",
            "statut": all(
                pd.api.types.is_datetime64_any_dtype(clean_tables["reviews"][column])
                for column in REVIEW_DATE_COLUMNS
            ),
            "detail": "Les dates d'avis sont en datetime.",
        },
        {
            "controle": "CA non negatif",
            "statut": (
                clean_tables["order_items"]["price"].ge(0).all()
                and clean_tables["order_items"]["freight_value"].ge(0).all()
            ),
            "detail": "price et freight_value sont superieurs ou egaux a 0.",
        },
        {
            "controle": "Paiements non negatifs",
            "statut": clean_tables["payments"]["payment_value"].ge(0).all(),
            "detail": "payment_value est superieur ou egal a 0.",
        },
        {
            "controle": "order_id non vide dans order_items",
            "statut": clean_tables["order_items"]["order_id"].notna().all(),
            "detail": "Toutes les lignes order_items ont un order_id.",
        },
        {
            "controle": "Granularite orders",
            "statut": clean_tables["orders"]["order_id"].is_unique,
            "detail": "orders garde 1 ligne par order_id.",
        },
        {
            "controle": "Granularite order_items",
            "statut": not clean_tables["order_items"].duplicated(
                ["order_id", "order_item_id"]
            ).any(),
            "detail": "order_items garde 1 ligne par order_id + order_item_id.",
        },
        {
            "controle": "Granularite customers",
            "statut": clean_tables["customers"]["customer_id"].is_unique,
            "detail": "customers garde 1 ligne par customer_id.",
        },
        {
            "controle": "Granularite products",
            "statut": clean_tables["products"]["product_id"].is_unique,
            "detail": "products garde 1 ligne par product_id.",
        },
        {
            "controle": "Granularite sellers",
            "statut": clean_tables["sellers"]["seller_id"].is_unique,
            "detail": "sellers garde 1 ligne par seller_id.",
        },
        {
            "controle": "Granularite payments",
            "statut": not clean_tables["payments"].duplicated(
                ["order_id", "payment_sequential"]
            ).any(),
            "detail": "payments garde 1 ligne par order_id + payment_sequential.",
        },
        {
            "controle": "Granularite category_translation",
            "statut": clean_tables["category_translation"][
                "product_category_name"
            ].is_unique,
            "detail": "category_translation garde 1 ligne par categorie.",
        },
        {
            "controle": "Categories produits gerees",
            "statut": clean_tables["products"]["product_category_name"].notna().all(),
            "detail": "Les categories manquantes sont remplacees par unknown.",
        },
        {
            "controle": "Commentaires avis geres",
            "statut": (
                clean_tables["reviews"]["review_comment_title"].notna().all()
                and clean_tables["reviews"]["review_comment_message"].notna().all()
            ),
            "detail": "Les commentaires vides sont remplaces par une chaine vide.",
        },
    ]

    summary = pd.DataFrame(checks)
    summary["statut"] = summary["statut"].map({True: "OK", False: "A verifier"})

    row_counts = pd.DataFrame(
        [
            {
                "controle": f"Lignes {table_name}",
                "statut": "INFO",
                "detail": f"raw={len(raw_tables[table_name]):,}, clean={len(clean_tables[table_name]):,}",
            }
            for table_name in clean_tables
        ]
    )

    return pd.concat([summary, row_counts], ignore_index=True)


def build_missing_summary(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []

    for table_name, df in tables.items():
        missing_counts = df.isna().sum()
        missing_counts = missing_counts[missing_counts > 0].sort_values(ascending=False)

        for column, missing in missing_counts.items():
            rows.append(
                {
                    "table": table_name,
                    "column": column,
                    "missing": int(missing),
                    "missing_pct": round(float(missing / len(df) * 100), 2),
                }
            )

    if not rows:
        return pd.DataFrame(columns=["table", "column", "missing", "missing_pct"])

    return pd.DataFrame(rows)


def save_quality_report(
    quality_summary: pd.DataFrame,
    missing_summary: pd.DataFrame | None = None,
    output_path: Path = Path("reports/cleaning_quality_report.md"),
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# EcomVision - Rapport qualite nettoyage",
        "",
        "Ce rapport resume les controles effectues apres le nettoyage de l'etape 5.",
        "",
        _dataframe_to_markdown(quality_summary),
        "",
    ]

    if missing_summary is not None:
        lines.extend(
            [
                "## Valeurs manquantes restantes",
                "",
                "Certaines valeurs restent manquantes volontairement quand elles ont un sens business, par exemple une date de livraison absente pour une commande non livree.",
                "",
                _dataframe_to_markdown(missing_summary)
                if len(missing_summary) > 0
                else "Aucune valeur manquante restante.",
                "",
            ]
        )

    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rapport qualite sauvegarde: {output_path}")


def _dataframe_to_markdown(df: pd.DataFrame) -> str:
    columns = list(df.columns)
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    rows = []

    for _, row in df.iterrows():
        values = [str(row[column]).replace("|", "/") for column in columns]
        rows.append("| " + " | ".join(values) + " |")

    return "\n".join([header, separator, *rows])


def main() -> None:
    raw_tables = load_raw_tables(verbose=True)
    clean_tables = clean_all_tables(raw_tables)
    save_processed_tables(clean_tables)

    quality_summary = build_quality_summary(raw_tables, clean_tables)
    missing_summary = build_missing_summary(clean_tables)
    save_quality_report(quality_summary, missing_summary)

    print("\nNettoyage termine.")


if __name__ == "__main__":
    main()
