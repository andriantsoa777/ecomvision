from pathlib import Path
from shutil import copy2

import kagglehub


DATASET_ID = "olistbr/brazilian-ecommerce"
RAW_DIR = Path("data/raw")


def download_olist_dataset() -> Path:
    dataset_path = Path(kagglehub.dataset_download(DATASET_ID))
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    csv_files = sorted(dataset_path.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"Aucun fichier CSV trouve dans {dataset_path}")

    for csv_file in csv_files:
        copy2(csv_file, RAW_DIR / csv_file.name)

    return RAW_DIR


if __name__ == "__main__":
    path = download_olist_dataset()
    print("Path to dataset files:", path)
