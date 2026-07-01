import psycopg2
import joblib
import polars as pl
from datetime import datetime, timedelta

#  CONFIGURATION POSTGRESQL (Identique au script précédent)
DB_CONFIG = {
    "host": "localhost",
    "database": "logistique_db",
    "user": "postgres",
    "password": "je suis lethycia",
    "port": "5432"
}

if __name__ == "__main__":
    print(" Chargement du modèle prédictif champion...")
    # On charge le modèle que tu as sauvegardé au chaud
    model = joblib.load("./Modeles/modele_ensembliste_logistique.joblib")
    
    print("⏳ Connexion à PostgreSQL pour récupérer le contexte...")
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    # 1. Détermination de la plage future (90 jours après la dernière date historique)
    # Dans un cas réel, on va chercher max(date_id) dans la table de faits.
    # Ici, nous allons générer les fonctionnalités futures du 01/07/2026 au 28/09/2026.
    start_forecast = datetime(2026, 7, 1)
    end_forecast = start_forecast + timedelta(days=89)
    
    print(f" Génération du framework de prévision du {start_forecast.date()} au {end_forecast.date()}...")
    
    # Récupération des couples Magasins / Produits pour créer notre grille vide
    cursor.execute("SELECT store_id FROM Dim_Magasin;")
    stores = [r[0] for r in cursor.fetchall()]
    
    cursor.execute("SELECT item_id FROM Dim_Produit;")
    items = [r[0] for r in cursor.fetchall()]
    
    # Création de toutes les dates futures
    delta = end_forecast - start_forecast
    future_dates = [(start_forecast + timedelta(days=i)).date() for i in range(delta.days + 1)]
    
    # Construction du produit cartésien (Grille complète : chaque jour X chaque magasin X chaque produit)
    grid = []
    for d in future_dates:
        for s in stores:
            for i in items:
                grid.append((d, s, i))

    # 🎯 CORRECTION ICI : Initialisation manquante de df_future
    df_future = pl.DataFrame(grid, schema=["date_id", "store_id", "item_id"])           
    print(f"🛠️ Construction des features logistiques pour les {df_future.height} combinaisons futures...")
    
    # 1. Ajout des composantes temporelles de base
    df_features = df_future.with_columns([
        pl.col("date_id").dt.year().alias("year"),
        pl.col("date_id").dt.month().alias("month"),
        pl.col("date_id").dt.weekday().alias("day_of_week")
    ])
    
    # 2. Récupération des dernières tendances de ventes depuis PostgreSQL pour calculer les Lags/Rolling
    # On va chercher la moyenne des ventes récentes par couple (Magasin, Produit) pour servir de base stable
    print("📈 Calcul des niveaux de ventes récents pour les variables dynamiques...")
   
    # --- MODIFICATION ICI : On enlève le filtre sur la date pour éviter un résultat vide ---
    cursor.execute("""
        SELECT store_id, item_id, AVG(quantity_sold) as baseline_sales
        FROM Fact_Ventes_Stocks
        WHERE is_prediction = 0
        GROUP BY store_id, item_id;
    """)
    
    # On force explicitement les types i64 et Float32 lors de la création du DataFrame pour Polars
    df_baseline = pl.DataFrame(
        cursor.fetchall(), 
        schema={
            "store_id": pl.Int64,
            "item_id": pl.Int64,
            "baseline_sales": pl.Float32
        }
    )
   
    
    # Joindre cette tendance de base à notre grille future
    df_features = df_features.join(df_baseline, on=["store_id", "item_id"], how="left")
    
    # Si un couple magasin/produit n'a pas de ventes en juin, on met 0 par sécurité
    df_features = df_features.with_columns(pl.col("baseline_sales").fill_null(0))
    
    # 3. Remplissage des 4 features manquantes avec nos approximations de continuité
    df_features = df_features.with_columns([
        pl.col("baseline_sales").alias("sales_lag_1"),
        pl.col("baseline_sales").alias("sales_lag_7"),
        pl.col("baseline_sales").alias("sales_lag_14"),
        pl.col("baseline_sales").alias("sales_roll_mean_7")
    ])
    
    # 🎯 ALIGNEMENT STRICT : Renommer pour coller au script d'entraînement et ordonner
    # Ton modèle attend "store" et "item" au lieu de "store_id" et "item_id"
    df_features = df_features.rename({
        "store_id": "store",
        "item_id": "item"
    })
    
    # L'ordre exact que tu viens de me donner !
    exact_model_cols = [
        "store", "item", "year", "month", "day_of_week", 
        "sales_lag_1", "sales_lag_7", "sales_lag_14", "sales_roll_mean_7"
    ]
    
    X_future = df_features.select(exact_model_cols).to_pandas()
    print(" Calcul des prévisions de ventes avec le modèle...")
    # Prédiction et arrondissement (car on vend des quantités entières de produits)
    predictions = model.predict(X_future)
    predictions = [max(0, int(round(p))) for p in predictions] # Pas de ventes négatives (a eviter)
    
   
    
    # Ajout des prédictions et de l'indicateur d'état dans notre DataFrame
    df_forecasts = df_features.with_columns([
        pl.Series(name="quantity_sold", values=predictions),
        pl.lit(1).alias("is_prediction") # 1 indique que c'est une prévision future
    ])
    
    # 🎯 CORRECTION ICI : On remet les noms attendus par la table PostgreSQL
    df_forecasts = df_forecasts.rename({
        "store": "store_id",
        "item": "item_id"
    })
    
    print("📤 Injection des prévisions dans la table de faits PostgreSQL...")
    columns_to_insert = ["date_id", "store_id", "item_id", "quantity_sold", "is_prediction"]
    records = df_forecasts.select(columns_to_insert).iter_rows()



  
    
    placeholders = ", ".join(["%s"] * len(columns_to_insert))
    query = f"INSERT INTO Fact_Ventes_Stocks ({', '.join(columns_to_insert)}) VALUES ({placeholders})"
    
    try:
        cursor.executemany(query, list(records))
        conn.commit()
        print(f" Succès ! {df_forecasts.height} prévisions logistiques ont été ajoutées à la table de faits.")
    except Exception as e:
        conn.rollback()
        print(f" Échec de l'insertion des prévisions, rollback effectué : {e}")
    finally:
        cursor.close()
        conn.close()