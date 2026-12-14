from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.kpis import PROJECT_ROOT, filter_valid_sales, get_order_level, load_mart


FIGURES_DIR = PROJECT_ROOT / "reports/figures"
REPORT_PATH = PROJECT_ROOT / "reports/business_eda_insights.md"


def build_eda_tables(mart: pd.DataFrame) -> dict[str, pd.DataFrame]:
    valid_sales = filter_valid_sales(mart)
    valid_orders = get_order_level(valid_sales)

    monthly = (
        valid_sales.groupby("purchase_month")
        .agg(
            revenue=("item_price", "sum"),
            orders=("order_id", "nunique"),
            avg_order_value=("item_price", lambda values: values.sum()),
        )
        .reset_index()
        .rename(columns={"purchase_month": "month"})
        .sort_values("month")
    )
    monthly["avg_order_value"] = monthly["revenue"] / monthly["orders"]

    top_categories = (
        valid_sales.groupby("product_category_name_english")
        .agg(
            revenue=("item_price", "sum"),
            orders=("order_id", "nunique"),
            items=("order_item_key", "count"),
            avg_review_score=("review_score_avg", "mean"),
        )
        .reset_index()
        .rename(columns={"product_category_name_english": "category"})
        .sort_values("revenue", ascending=False)
    )

    top_products = (
        valid_sales.groupby(["product_id", "product_category_name_english"])
        .agg(
            items=("order_item_key", "count"),
            revenue=("item_price", "sum"),
            orders=("order_id", "nunique"),
        )
        .reset_index()
        .rename(columns={"product_category_name_english": "category"})
        .sort_values("items", ascending=False)
    )

    bad_categories = (
        valid_sales.loc[valid_sales["review_score_avg"].notna()]
        .groupby("product_category_name_english")
        .agg(
            avg_review_score=("review_score_avg", "mean"),
            bad_review_rate=("review_score_avg", lambda values: (values <= 2).mean()),
            orders=("order_id", "nunique"),
            revenue=("item_price", "sum"),
        )
        .reset_index()
        .rename(columns={"product_category_name_english": "category"})
        .query("orders >= 100")
        .sort_values("avg_review_score", ascending=True)
    )

    state_revenue = (
        valid_sales.groupby("customer_state")
        .agg(
            revenue=("item_price", "sum"),
            orders=("order_id", "nunique"),
            customers=("customer_unique_id", "nunique"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )

    city_orders = (
        valid_sales.groupby(["customer_state", "customer_city"])
        .agg(
            orders=("order_id", "nunique"),
            revenue=("item_price", "sum"),
            customers=("customer_unique_id", "nunique"),
        )
        .reset_index()
        .sort_values("orders", ascending=False)
    )
    city_orders["city_state"] = (
        city_orders["customer_city"].astype(str) + " / " + city_orders["customer_state"]
    )

    seller_performance = (
        valid_sales.groupby("seller_id")
        .agg(
            revenue=("item_price", "sum"),
            orders=("order_id", "nunique"),
            items=("order_item_key", "count"),
            late_rate=("delivered_late", lambda values: values.fillna(False).mean()),
            avg_review_score=("review_score_avg", "mean"),
            seller_state=("seller_state", "first"),
        )
        .reset_index()
        .sort_values("revenue", ascending=False)
    )

    delivered_orders = valid_orders.loc[valid_orders["is_delivered"].fillna(False)].copy()
    delay_review = delivered_orders.loc[
        delivered_orders["delivery_delay_days"].notna()
        & delivered_orders["review_score_avg"].notna()
    ].copy()

    return {
        "monthly": monthly,
        "top_categories": top_categories,
        "top_products": top_products,
        "bad_categories": bad_categories,
        "state_revenue": state_revenue,
        "city_orders": city_orders,
        "seller_performance": seller_performance,
        "delivered_orders": delivered_orders,
        "delay_review": delay_review,
    }


def build_insights(tables: dict[str, pd.DataFrame]) -> list[dict[str, str]]:
    monthly = tables["monthly"]
    top_categories = tables["top_categories"]
    top_products = tables["top_products"]
    bad_categories = tables["bad_categories"]
    state_revenue = tables["state_revenue"]
    city_orders = tables["city_orders"]
    seller_performance = tables["seller_performance"]
    delivered_orders = tables["delivered_orders"]
    delay_review = tables["delay_review"]

    complete_months = monthly.loc[monthly["orders"] >= 100]
    best_month = complete_months.sort_values("revenue", ascending=False).iloc[0]
    top_category = top_categories.iloc[0]
    top_5_category_share = top_categories.head(5)["revenue"].sum() / top_categories["revenue"].sum()
    top_product = top_products.iloc[0]
    worst_category = bad_categories.iloc[0]
    top_state = state_revenue.iloc[0]
    weakest_state = state_revenue.sort_values("revenue").iloc[0]
    top_city = city_orders.iloc[0]
    top_seller = seller_performance.iloc[0]
    risky_sellers = seller_performance.loc[seller_performance["orders"] >= 50].sort_values(
        ["late_rate", "revenue"], ascending=[False, False]
    )
    risky_seller = risky_sellers.iloc[0]
    late_rate = delivered_orders["delivered_late"].fillna(False).mean()
    review_by_late = delivered_orders.groupby(
        delivered_orders["delivered_late"].fillna(False)
    )["review_score_avg"].mean()
    on_time_review = review_by_late.get(False)
    late_review = review_by_late.get(True)
    delay_corr = delay_review["delivery_delay_days"].corr(delay_review["review_score_avg"])

    return [
        {
            "priority": "P1",
            "theme": "Saisonnalite",
            "chart": "eda_temporal_kpis.png",
            "observation": (
                f"Le meilleur mois complet est {best_month['month']} avec "
                f"{best_month['revenue']:,.2f} de CA et {int(best_month['orders']):,} commandes."
            ),
            "interpretation": (
                "Le business connait un pic fort en fin d'annee, probablement lie aux campagnes "
                "commerciales et a la saisonnalite type Black Friday."
            ),
            "action": "Preparer stock, vendeurs et campagnes marketing avant novembre.",
        },
        {
            "priority": "P1",
            "theme": "Categories fortes",
            "chart": "eda_top_categories_revenue.png",
            "observation": (
                f"La categorie {top_category['category']} est premiere avec "
                f"{top_category['revenue']:,.2f} de CA. Les 5 premieres categories pesent "
                f"{top_5_category_share:.1%} du CA."
            ),
            "interpretation": "Le CA est concentre sur quelques familles produit structurantes.",
            "action": "Prioriser ces categories pour les promotions, le stock et les analyses de marge.",
        },
        {
            "priority": "P2",
            "theme": "Produits volume",
            "chart": "eda_top_products_volume.png",
            "observation": (
                f"Le produit le plus vendu en volume est {top_product['product_id']} "
                f"avec {int(top_product['items']):,} articles vendus."
            ),
            "interpretation": "Quelques produits peuvent porter une part importante du volume operationnel.",
            "action": "Surveiller les ruptures et negocier les conditions avec les vendeurs de ces produits.",
        },
        {
            "priority": "P1",
            "theme": "Satisfaction produit",
            "chart": "eda_low_rated_categories.png",
            "observation": (
                f"La categorie {worst_category['category']} a la note moyenne la plus faible "
                f"({worst_category['avg_review_score']:.2f}/5) parmi les categories significatives."
            ),
            "interpretation": "Certaines categories generent plus de friction client que la moyenne.",
            "action": "Auditer les fiches produit, la qualite fournisseur et les delais sur ces categories.",
        },
        {
            "priority": "P2",
            "theme": "Geographie",
            "chart": "eda_revenue_by_state.png",
            "observation": (
                f"L'etat {top_state['customer_state']} domine avec {top_state['revenue']:,.2f} de CA, "
                f"alors que {weakest_state['customer_state']} est tres faible."
            ),
            "interpretation": "La demande est concentree geographiquement, avec des zones fortes et faibles.",
            "action": "Adapter les campagnes regionales et analyser les freins dans les zones faibles.",
        },
        {
            "priority": "P2",
            "theme": "Villes",
            "chart": "eda_top_cities_orders.png",
            "observation": (
                f"La ville la plus active est {top_city['city_state']} avec "
                f"{int(top_city['orders']):,} commandes."
            ),
            "interpretation": "Les grands centres urbains concentrent une part importante de l'activite.",
            "action": "Renforcer les offres locales et optimiser la livraison dans ces villes.",
        },
        {
            "priority": "P1",
            "theme": "Vendeurs",
            "chart": "eda_top_sellers_revenue.png",
            "observation": (
                f"Le vendeur leader genere {top_seller['revenue']:,.2f} de CA "
                f"sur {int(top_seller['orders']):,} commandes."
            ),
            "interpretation": "Une partie du CA depend fortement de quelques vendeurs.",
            "action": "Suivre les vendeurs strategiques et securiser leur qualite de service.",
        },
        {
            "priority": "P1",
            "theme": "Risque vendeur",
            "chart": "eda_seller_late_rate_review.png",
            "observation": (
                f"Parmi les vendeurs avec au moins 50 commandes, {risky_seller['seller_id']} "
                f"a un taux de retard de {risky_seller['late_rate']:.1%}."
            ),
            "interpretation": "Certains vendeurs combinent volume significatif et risque logistique.",
            "action": "Mettre en place un suivi vendeur avec seuils de retard et plan correctif.",
        },
        {
            "priority": "P1",
            "theme": "Logistique",
            "chart": "eda_delivery_delay_distribution.png",
            "observation": f"Le taux de retard global sur commandes livrees est {late_rate:.1%}.",
            "interpretation": "La livraison reste un levier majeur de qualite operationnelle.",
            "action": "Suivre le taux de retard chaque mois et traiter les zones ou vendeurs responsables.",
        },
        {
            "priority": "P1",
            "theme": "Retard et satisfaction",
            "chart": "eda_delay_vs_review.png",
            "observation": (
                f"Les commandes en retard ont une note moyenne de {late_review:.2f}/5 contre "
                f"{on_time_review:.2f}/5 pour les commandes a l'heure. Correlation delai-note : {delay_corr:.2f}."
            ),
            "interpretation": "Le retard de livraison est associe a une baisse de satisfaction client.",
            "action": "Prioriser les actions logistiques car elles impactent directement les avis clients.",
        },
    ]


def save_figures(tables: dict[str, pd.DataFrame], figures_dir: Path = FIGURES_DIR) -> dict[str, Path]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "temporal": figures_dir / "eda_temporal_kpis.png",
        "top_categories": figures_dir / "eda_top_categories_revenue.png",
        "top_products": figures_dir / "eda_top_products_volume.png",
        "bad_categories": figures_dir / "eda_low_rated_categories.png",
        "state_revenue": figures_dir / "eda_revenue_by_state.png",
        "city_orders": figures_dir / "eda_top_cities_orders.png",
        "seller_revenue": figures_dir / "eda_top_sellers_revenue.png",
        "seller_risk": figures_dir / "eda_seller_late_rate_review.png",
        "delivery_delay": figures_dir / "eda_delivery_delay_distribution.png",
        "delay_review": figures_dir / "eda_delay_vs_review.png",
    }

    _plot_temporal(tables["monthly"], paths["temporal"])
    _plot_barh(
        tables["top_categories"].head(12),
        label_column="category",
        value_column="revenue",
        title="Top categories par chiffre d'affaires",
        xlabel="CA",
        output_path=paths["top_categories"],
    )
    top_products = tables["top_products"].head(12).copy()
    top_products["product_label"] = top_products["product_id"].str.slice(0, 8)
    _plot_barh(
        top_products,
        label_column="product_label",
        value_column="items",
        title="Top produits par volume",
        xlabel="Articles vendus",
        output_path=paths["top_products"],
    )
    _plot_barh(
        tables["bad_categories"].head(12).sort_values("avg_review_score", ascending=False),
        label_column="category",
        value_column="avg_review_score",
        title="Categories avec les moins bonnes notes",
        xlabel="Note moyenne",
        output_path=paths["bad_categories"],
    )
    _plot_barh(
        tables["state_revenue"].head(15),
        label_column="customer_state",
        value_column="revenue",
        title="CA par etat client",
        xlabel="CA",
        output_path=paths["state_revenue"],
    )
    _plot_barh(
        tables["city_orders"].head(15),
        label_column="city_state",
        value_column="orders",
        title="Commandes par ville",
        xlabel="Commandes",
        output_path=paths["city_orders"],
    )
    seller_revenue = tables["seller_performance"].head(15).copy()
    seller_revenue["seller_label"] = seller_revenue["seller_id"].str.slice(0, 8)
    _plot_barh(
        seller_revenue,
        label_column="seller_label",
        value_column="revenue",
        title="Top vendeurs par CA",
        xlabel="CA",
        output_path=paths["seller_revenue"],
    )
    _plot_seller_risk(tables["seller_performance"], paths["seller_risk"])
    _plot_delivery_delay(tables["delivered_orders"], paths["delivery_delay"])
    _plot_delay_review(tables["delay_review"], paths["delay_review"])

    return paths


def _plot_temporal(monthly: pd.DataFrame, output_path: Path) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
    axes[0].plot(monthly["month"], monthly["revenue"], marker="o", linewidth=2)
    axes[0].set_title("CA mensuel")
    axes[0].set_ylabel("CA")
    axes[1].bar(monthly["month"], monthly["orders"])
    axes[1].set_title("Commandes mensuelles")
    axes[1].set_ylabel("Commandes")
    axes[2].plot(monthly["month"], monthly["avg_order_value"], marker="o", color="#2f6f4e")
    axes[2].set_title("Panier moyen mensuel")
    axes[2].set_ylabel("Panier moyen")
    axes[2].set_xlabel("Mois")
    for axis in axes:
        axis.grid(axis="y", alpha=0.25)
        axis.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def _plot_barh(
    df: pd.DataFrame,
    label_column: str,
    value_column: str,
    title: str,
    xlabel: str,
    output_path: Path,
) -> None:
    plot_df = df.sort_values(value_column, ascending=True)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(plot_df[label_column], plot_df[value_column])
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def _plot_seller_risk(seller_performance: pd.DataFrame, output_path: Path) -> None:
    plot_df = seller_performance.loc[seller_performance["orders"] >= 20].copy()
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(
        plot_df["late_rate"] * 100,
        plot_df["avg_review_score"],
        s=(plot_df["revenue"] / plot_df["revenue"].max() * 300).clip(lower=20),
        alpha=0.45,
    )
    ax.set_title("Vendeurs : retard vs note moyenne")
    ax.set_xlabel("Taux de retard (%)")
    ax.set_ylabel("Note moyenne")
    ax.set_ylim(0, 5)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def _plot_delivery_delay(delivered_orders: pd.DataFrame, output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 6))
    values = delivered_orders["delivery_delay_days"].dropna().clip(lower=-50, upper=60)
    ax.hist(values, bins=45, color="#4f6f8f")
    ax.axvline(0, color="#b23a48", linestyle="--", linewidth=2)
    ax.set_title("Distribution du retard de livraison")
    ax.set_xlabel("Jours vs date estimee")
    ax.set_ylabel("Commandes")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def _plot_delay_review(delay_review: pd.DataFrame, output_path: Path) -> None:
    plot_df = delay_review.copy()
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hexbin(
        plot_df["delivery_delay_days"].clip(lower=-40, upper=50),
        plot_df["review_score_avg"],
        gridsize=35,
        cmap="Blues",
        mincnt=1,
    )
    ax.axvline(0, color="#b23a48", linestyle="--", linewidth=2)
    ax.set_title("Relation entre retard et note client")
    ax.set_xlabel("Jours de retard vs estimation")
    ax.set_ylabel("Note client")
    ax.set_ylim(0.5, 5.5)
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)


def save_insights_report(
    insights: list[dict[str, str]],
    output_path: Path = REPORT_PATH,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# EcomVision - EDA business",
        "",
        "Ce rapport priorise les conclusions business issues de l'exploration.",
        "",
        "## Insights prioritaires",
        "",
    ]
    for insight in insights:
        lines.extend(
            [
                f"### {insight['priority']} - {insight['theme']}",
                "",
                f"Graphique : `reports/figures/{insight['chart']}`",
                "",
                f"Observation : {insight['observation']}",
                "",
                f"Interpretation : {insight['interpretation']}",
                "",
                f"Action : {insight['action']}",
                "",
            ]
        )
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rapport EDA sauvegarde: {output_path}")


def main() -> None:
    mart = load_mart()
    tables = build_eda_tables(mart)
    insights = build_insights(tables)
    save_figures(tables)
    save_insights_report(insights)

    print("\nEDA business terminee:")
    for insight in insights:
        print(f"- {insight['priority']} {insight['theme']}: {insight['action']}")


if __name__ == "__main__":
    main()
