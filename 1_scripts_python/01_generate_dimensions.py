import polars as pl
import numpy as np

# Pour que la simulation soit reproductible à chaque exécution
np.random.seed(42)

def generate_product_dimension(num_items=50):
    """Génère un référentiel produit enrichi de données logistiques et financières."""
    categories = ['Électronique', 'Alimentaire', 'Vêtements', 'Maison', 'Sports']
    
    # Simulation des données de manière déterministe
    item_ids = list(range(1, num_items + 1))
    item_cats = [categories[i % len(categories)] for i in range(num_items)]
    
    # Coûts d'achat entre 5 et 150 unités, et prix de vente avec une marge de 30% à 60%
    cost_prices = np.round(np.random.uniform(5, 150, num_items), 2)
    selling_prices = np.round(cost_prices * np.random.uniform(1.3, 1.6, num_items), 2)
    
    # Variables logistiques fondamentales
    lead_times = [int(np.random.choice([3, 5, 7, 10, 14])) for _ in range(num_items)]
    safety_stocks = [int(np.random.randint(50, 300)) for _ in range(num_items)]
    
    df_product = pl.DataFrame({
        "item_id": item_ids,
        "product_name": [f"Produit_{i}" for i in item_ids],
        "category": item_cats,
        "cost_price": cost_prices,
        "selling_price": selling_prices,
        "lead_time_days": lead_times,
        "safety_stock_level": safety_stocks
    })
    
    return df_product

def generate_store_dimension(num_stores=10):
    """Génère un référentiel pour les magasins avec localisation locale."""
    villes = ['Yaoundé', 'Douala', 'Garoua', 'Bafoussam', 'Bamenda']
    store_ids = list(range(1, num_stores + 1))
    
    df_store = pl.DataFrame({
        "store_id": store_ids,
        "store_name": [f"Boutique_{i}" for i in store_ids],
        "city": [villes[i % len(villes)] for i in range(num_stores)],
        "surface_area_m2": [int(np.random.choice([150, 300, 500, 1200])) for _ in range(num_stores)]
    })
    
    return df_store

if __name__ == "__main__":
    print("⏳ Génération des dimensions logistiques...")
    
    df_prod = generate_product_dimension()
    df_store = generate_store_dimension()
    
    # Sauvegarde dans le dossier Data
    df_prod.write_csv("Data/Dim_Produit.csv")
    df_store.write_csv("Data/Dim_Magasin.csv")
    
    print("✅ Dimensions générées avec succès dans le dossier 'Data/' !")
    print(df_prod.head(3))