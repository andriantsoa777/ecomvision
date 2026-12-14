from pathlib import Path

import pandas as pd


RAW_DIR = Path("data/raw")

RAW_FILES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}


def load_raw_tables(raw_dir: Path = RAW_DIR, verbose: bool = True) -> dict[str, pd.DataFrame]:
    tables = {}

    for table_name, filename in RAW_FILES.items():
        file_path = raw_dir / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Fichier introuvable pour la table '{table_name}': {file_path}"
            )

        df = pd.read_csv(file_path)
        tables[table_name] = df

        if verbose:
            print(
                f"Table chargee: {table_name} "
                f"({len(df):,} lignes, {df.shape[1]} colonnes)"
            )

    return tables


if __name__ == "__main__":
    loaded_tables = load_raw_tables()
    print(f"\nChargement termine: {len(loaded_tables)} tables chargees.")
