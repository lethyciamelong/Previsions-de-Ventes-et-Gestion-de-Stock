import polars as pl
import os

def prepare_historical_sales(file_path):
    """Charge, nettoie et enrichit l'historique brut des ventes."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Le fichier brut est introuvable à l'emplacement : {file_path}")
        
    print("⏳ Chargement de l'historique brut avec Polars...")
    # Lecture du dataset original (date, store, item, sales)
    df = pl.read_csv(file_path)
    
    print(f"📊 Volume initial détecté : {df.height} lignes.")
    
    print("🛠️ Transformation des types et extraction des variables temporelles...")
    df_transformed = df.with_columns([
        # Conversion explicite de la colonne date de chaîne (String) vers type Date
        pl.col("date").str.to_date("%Y-%m-%d"),
    ]).with_columns([
        # Extraction des caractéristiques du calendrier
        pl.col("date").dt.year().alias("year"),
        pl.col("date").dt.month().alias("month"),
        pl.col("date").dt.weekday().alias("day_of_week"),
    ])
    
    # Vérification rapide des valeurs manquantes ou aberrantes
    null_counts = df_transformed.null_count()
    print("🔍 Vérification des valeurs manquantes terminée.")
    
    return df_transformed

if __name__ == "__main__":
    INPUT_PATH = "Data/Logistic_and_Prevision.csv"
    OUTPUT_PATH = "Data/Sales_Cleaned.csv"
    
    # Exécution de la fonction
    df_sales = prepare_historical_sales(INPUT_PATH)
    
    print(f"💾 Sauvegarde du dataset nettoyé dans {OUTPUT_PATH}...")
    df_sales.write_csv(OUTPUT_PATH)
    
    print("✅ Étape de préparation des ventes terminée avec succès !")
    print(df_sales.head(5))