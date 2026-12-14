from pathlib import Path

import pandas as pd


PROCESSED_DIR = Path("data/processed")
MARTS_DIR = Path("data/marts")
MAIN_ANALYTICS_TABLE = "main_analytics_table"


def load_processed_tables(
    processed_dir: Path = PROCESSED_DIR,
    verbose: bool = True,
) -> dict[str, pd.DataFrame]:
    table_names = [
        "orders",
        "order_items",
        "customers",
        "products",
        "payments",
        "reviews",
        "sellers",
        "geolocation",
    ]
    tables = {}

    for table_name in table_names:
        file_path = processed_dir / f"{table_name}.parquet"
        if not file_path.exists():
            raise FileNotFoundError(
                f"Fichier introuvable pour la table nettoyee '{table_name}': {file_path}"
            )

        df = pd.read_parquet(file_path)
        tables[table_name] = df

        if verbose:
            print(
                f"Table nettoyee chargee: {table_name} "
                f"({len(df):,} lignes, {df.shape[1]} colonnes)"
            )

    return tables


def aggregate_payments(payments: pd.DataFrame) -> pd.DataFrame:
    primary_payment = (
        payments.sort_values(
            ["order_id", "payment_value", "payment_sequential"],
            ascending=[True, False, True],
        )
        .drop_duplicates("order_id")
        .loc[:, ["order_id", "payment_type"]]
        .rename(columns={"payment_type": "primary_payment_type"})
    )

    payment_summary = (
        payments.groupby("order_id", as_index=False)
        .agg(
            payment_total_value=("payment_value", "sum"),
            payment_count=("payment_sequential", "count"),
            payment_type_count=("payment_type", "nunique"),
            payment_installments_max=("payment_installments", "max"),
        )
        .merge(primary_payment, on="order_id", how="left")
    )

    payment_types = (
        payments.groupby("order_id")["payment_type"]
        .agg(lambda values: ", ".join(sorted(set(values.dropna()))))
        .rename("payment_types")
        .reset_index()
    )
    payment_summary = payment_summary.merge(payment_types, on="order_id", how="left")
    payment_summary["has_multiple_payment_types"] = (
        payment_summary["payment_type_count"] > 1
    )

    return payment_summary


def aggregate_reviews(reviews: pd.DataFrame) -> pd.DataFrame:
    return reviews.groupby("order_id", as_index=False).agg(
        review_score_avg=("review_score", "mean"),
        review_score_min=("review_score", "min"),
        review_score_max=("review_score", "max"),
        review_count=("review_id", "count"),
        has_review_comment=("has_review_comment", "max"),
        latest_review_creation_date=("review_creation_date", "max"),
    )


def aggregate_geolocation(geolocation: pd.DataFrame) -> pd.DataFrame:
    return geolocation.groupby("geolocation_zip_code_prefix", as_index=False).agg(
        geolocation_lat=("geolocation_lat", "median"),
        geolocation_lng=("geolocation_lng", "median"),
    )


def build_order_totals(order_items: pd.DataFrame) -> pd.DataFrame:
    order_totals = order_items.groupby("order_id", as_index=False).agg(
        order_items_count=("order_item_id", "count"),
        order_product_value=("price", "sum"),
        order_freight_value=("freight_value", "sum"),
    )
    order_totals["order_total_item_value"] = (
        order_totals["order_product_value"] + order_totals["order_freight_value"]
    )
    return order_totals


def build_main_analytics_table(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    orders = tables["orders"]
    order_items = tables["order_items"]
    customers = tables["customers"]
    products = tables["products"]
    sellers = tables["sellers"]
    payments = aggregate_payments(tables["payments"])
    reviews = aggregate_reviews(tables["reviews"])
    geolocation = aggregate_geolocation(tables["geolocation"])
    order_totals = build_order_totals(order_items)

    customer_geo = geolocation.rename(
        columns={
            "geolocation_zip_code_prefix": "customer_zip_code_prefix",
            "geolocation_lat": "customer_lat",
            "geolocation_lng": "customer_lng",
        }
    )
    seller_geo = geolocation.rename(
        columns={
            "geolocation_zip_code_prefix": "seller_zip_code_prefix",
            "geolocation_lat": "seller_lat",
            "geolocation_lng": "seller_lng",
        }
    )

    mart = (
        order_items.merge(orders, on="order_id", how="left", validate="many_to_one")
        .merge(customers, on="customer_id", how="left", validate="many_to_one")
        .merge(products, on="product_id", how="left", validate="many_to_one")
        .merge(sellers, on="seller_id", how="left", validate="many_to_one")
        .merge(order_totals, on="order_id", how="left", validate="many_to_one")
        .merge(payments, on="order_id", how="left", validate="many_to_one")
        .merge(reviews, on="order_id", how="left", validate="many_to_one")
        .merge(customer_geo, on="customer_zip_code_prefix", how="left", validate="many_to_one")
        .merge(seller_geo, on="seller_zip_code_prefix", how="left", validate="many_to_one")
    )

    mart = mart.rename(
        columns={
            "price": "item_price",
            "freight_value": "item_freight_value",
        }
    )
    mart["order_item_key"] = (
        mart["order_id"].astype("string") + "-" + mart["order_item_id"].astype("string")
    )
    mart["item_total_value"] = mart["item_price"] + mart["item_freight_value"]
    mart["purchase_year"] = mart["order_purchase_timestamp"].dt.year
    mart["purchase_quarter"] = mart["order_purchase_timestamp"].dt.to_period("Q").astype("string")
    mart["purchase_date"] = mart["order_purchase_timestamp"].dt.date
    mart["purchase_weekday"] = mart["order_purchase_timestamp"].dt.day_name()
    mart["is_delivered"] = mart["order_status"].eq("delivered")
    mart["is_canceled"] = mart["order_status"].eq("canceled")
    mart["seller_shipping_delay_days"] = (
        mart["order_delivered_carrier_date"] - mart["shipping_limit_date"]
    ).dt.total_seconds() / 86400
    mart["seller_shipped_late"] = pd.Series(pd.NA, index=mart.index, dtype="boolean")
    has_shipping_dates = (
        mart["order_delivered_carrier_date"].notna() & mart["shipping_limit_date"].notna()
    )
    mart.loc[has_shipping_dates, "seller_shipped_late"] = (
        mart.loc[has_shipping_dates, "order_delivered_carrier_date"]
        > mart.loc[has_shipping_dates, "shipping_limit_date"]
    ).astype("boolean")
    mart["payment_vs_item_total_gap"] = (
        mart["payment_total_value"] - mart["order_total_item_value"]
    )

    ordered_columns = [
        "order_item_key",
        "order_id",
        "order_item_id",
        "customer_id",
        "customer_unique_id",
        "product_id",
        "seller_id",
        "order_status",
        "is_delivered",
        "is_canceled",
        "order_purchase_timestamp",
        "purchase_date",
        "purchase_month",
        "purchase_quarter",
        "purchase_year",
        "purchase_weekday",
        "order_approved_at",
        "shipping_limit_date",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
        "delivery_days",
        "delivery_delay_days",
        "delivered_late",
        "seller_shipping_delay_days",
        "seller_shipped_late",
        "item_price",
        "item_freight_value",
        "item_total_value",
        "order_items_count",
        "order_product_value",
        "order_freight_value",
        "order_total_item_value",
        "payment_total_value",
        "payment_vs_item_total_gap",
        "payment_count",
        "payment_type_count",
        "payment_types",
        "primary_payment_type",
        "payment_installments_max",
        "has_multiple_payment_types",
        "review_score_avg",
        "review_score_min",
        "review_score_max",
        "review_count",
        "has_review_comment",
        "latest_review_creation_date",
        "product_category_name",
        "product_category_name_english",
        "product_name_length",
        "product_description_length",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
        "customer_zip_code_prefix",
        "customer_city",
        "customer_state",
        "customer_lat",
        "customer_lng",
        "seller_zip_code_prefix",
        "seller_city",
        "seller_state",
        "seller_lat",
        "seller_lng",
    ]
    return mart.loc[:, ordered_columns]


def build_mart_quality_summary(
    mart: pd.DataFrame,
    source_tables: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    checks = [
        {
            "controle": "Granularite table analytique",
            "statut": len(mart) == len(source_tables["order_items"]),
            "detail": "La table garde 1 ligne par order_id + order_item_id.",
        },
        {
            "controle": "Cle order_item_key unique",
            "statut": mart["order_item_key"].is_unique,
            "detail": "La cle technique de ligne de commande ne contient pas de doublons.",
        },
        {
            "controle": "Commandes jointes",
            "statut": mart["order_status"].notna().all(),
            "detail": "Chaque ligne de commande est rattachee a une commande.",
        },
        {
            "controle": "Clients joints",
            "statut": mart["customer_unique_id"].notna().all(),
            "detail": "Chaque ligne de commande est rattachee a un client unique.",
        },
        {
            "controle": "Produits joints",
            "statut": mart["product_category_name_english"].notna().all(),
            "detail": "Chaque ligne de commande est rattachee a une categorie produit.",
        },
        {
            "controle": "Vendeurs joints",
            "statut": mart["seller_state"].notna().all(),
            "detail": "Chaque ligne de commande est rattachee a un vendeur.",
        },
        {
            "controle": "CA ligne non negatif",
            "statut": mart["item_price"].ge(0).all() and mart["item_freight_value"].ge(0).all(),
            "detail": "Les montants item_price et item_freight_value sont positifs ou nuls.",
        },
        {
            "controle": "Pas de multiplication par paiements",
            "statut": len(mart) == len(source_tables["order_items"]),
            "detail": "Les paiements sont agreges par order_id avant jointure.",
        },
        {
            "controle": "Pas de multiplication par avis",
            "statut": len(mart) == len(source_tables["order_items"]),
            "detail": "Les avis sont agreges par order_id avant jointure.",
        },
    ]

    summary = pd.DataFrame(checks)
    summary["statut"] = summary["statut"].map({True: "OK", False: "A verifier"})

    row_counts = pd.DataFrame(
        [
            {
                "controle": "Lignes table analytique",
                "statut": "INFO",
                "detail": f"{len(mart):,} lignes, {mart.shape[1]} colonnes",
            },
            {
                "controle": "Commandes distinctes",
                "statut": "INFO",
                "detail": f"{mart['order_id'].nunique():,} commandes",
            },
            {
                "controle": "Clients uniques distincts",
                "statut": "INFO",
                "detail": f"{mart['customer_unique_id'].nunique():,} clients uniques",
            },
            {
                "controle": "CA produits",
                "statut": "INFO",
                "detail": f"{mart['item_price'].sum():,.2f}",
            },
            {
                "controle": "Frais de livraison",
                "statut": "INFO",
                "detail": f"{mart['item_freight_value'].sum():,.2f}",
            },
            {
                "controle": "Lignes sans paiement joint",
                "statut": "INFO",
                "detail": f"{mart['payment_total_value'].isna().sum():,} lignes",
            },
            {
                "controle": "Lignes sans avis joint",
                "statut": "INFO",
                "detail": f"{mart['review_score_avg'].isna().sum():,} lignes",
            },
            {
                "controle": "Lignes sans geolocalisation client",
                "statut": "INFO",
                "detail": f"{mart['customer_lat'].isna().sum():,} lignes",
            },
            {
                "controle": "Lignes sans geolocalisation vendeur",
                "statut": "INFO",
                "detail": f"{mart['seller_lat'].isna().sum():,} lignes",
            },
        ]
    )

    return pd.concat([summary, row_counts], ignore_index=True)


def save_main_analytics_table(
    mart: pd.DataFrame,
    marts_dir: Path = MARTS_DIR,
    table_name: str = MAIN_ANALYTICS_TABLE,
) -> Path:
    marts_dir.mkdir(parents=True, exist_ok=True)
    output_path = marts_dir / f"{table_name}.parquet"
    mart.to_parquet(output_path, index=False)
    print(f"Table analytique sauvegardee: {output_path} ({len(mart):,} lignes)")
    return output_path


def save_mart_report(
    quality_summary: pd.DataFrame,
    output_path: Path = Path("reports/analytics_mart_report.md"),
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# EcomVision - Rapport table analytique principale",
        "",
        "Ce rapport resume les controles effectues apres la creation de la table analytique principale de l'etape 6.",
        "",
        "## Granularite",
        "",
        "La table `data/marts/main_analytics_table.parquet` contient 1 ligne par ligne de commande Olist (`order_id` + `order_item_id`).",
        "",
        "Les paiements, avis et coordonnees geographiques sont agreges avant jointure pour eviter la multiplication des lignes.",
        "",
        "## Controles",
        "",
        _dataframe_to_markdown(quality_summary),
        "",
        "## Utilisation analytique",
        "",
        "- Chiffre d'affaires produits : sommer `item_price`.",
        "- Frais de livraison : sommer `item_freight_value`.",
        "- Montant total ligne : sommer `item_total_value`.",
        "- Nombre de commandes : compter les `order_id` distincts.",
        "- Nombre de clients : compter les `customer_unique_id` distincts.",
        "- Satisfaction : moyenner `review_score_avg` en tenant compte de la granularite commande.",
        "- Paiements : les champs `payment_*` sont au niveau commande et sont repetes sur chaque ligne produit de la commande.",
        "",
    ]
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rapport table analytique sauvegarde: {output_path}")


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
    tables = load_processed_tables(verbose=True)
    mart = build_main_analytics_table(tables)
    output_path = save_main_analytics_table(mart)
    quality_summary = build_mart_quality_summary(mart, tables)
    save_mart_report(quality_summary)

    print(f"\nModelisation analytique terminee: {output_path}")


if __name__ == "__main__":
    main()
