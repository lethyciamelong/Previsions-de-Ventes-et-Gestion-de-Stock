import psycopg2
import polars as pl
from datetime import datetime, timedelta

# ⚙️ CONFIGURATION DE LA CONNEXION POSTGRESQL (À adapter avec tes identifiants)
DB_CONFIG = {
    "host": "localhost",
    "database": "logistique_db",
    "user": "postgres",
    "password": "je suis lethycia",
    "port": "5432"
}

def execute_sql_file(cursor, file_path):
    """Lit et exécute un fichier .sql pour structurer la base."""
    print(f" Exécution du script de structure : {file_path}")
    with open(file_path, 'r', encoding='utf-8') as f:
        sql_script = f.read()
    cursor.execute(sql_script)

def bulk_insert_polars_to_postgres(conn, df, table_name, columns):
    """Méthode optimisée pour insérer rapidement un DataFrame Polars dans Postgres."""
    cursor = conn.cursor()
    # Conversion du DataFrame Polars en liste de tuples Python
    records = df.select(columns).iter_rows()
    
    # Préparation de la requête d'insertion
    placeholders = ", ".join(["%s"] * len(columns))
    query = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"
    
    # Exécution groupée
    cursor.executemany(query, list(records))
    print(f" {df.height} lignes insérées avec succès dans {table_name}.")

if __name__ == "__main__":
    print(" Connexion à la base de données PostgreSQL...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = False # Gestion manuelle de la transaction pour plus de sécurité
        cursor = conn.cursor()
        
        # 1. Création des tables à partir du fichier SQL
        execute_sql_file(cursor, "2_sql_queries/01_create_tables.sql")
        
        # 2. Chargement et insertion de la Dimension Magasin
        print(" Chargement de la Dimension Magasin...")
        df_magasin = pl.read_csv("Data/Dim_Magasin.csv").rename({
            "store_id": "store_id", "store_name": "store_name", 
            "city": "city", "surface_area_m2": "surface_area_m2"
        })
        bulk_insert_polars_to_postgres(conn, df_magasin, "Dim_Magasin", ["store_id", "store_name", "city", "surface_area_m2"])
        
        # 3. Chargement et insertion de la Dimension Produit
        print(" Chargement de la Dimension Produit...")
        df_produit = pl.read_csv("Data/Dim_Produit.csv")
        bulk_insert_polars_to_postgres(conn, df_produit, "Dim_Produit", [
            "item_id", "product_name", "category", "cost_price", "selling_price", "lead_time_days", "safety_stock_level"
        ])
        
   
        
        # 4. Génération et insertion de la Dimension Temps (Calendrier)
        print("📅 Génération de la Dimension Temps...")
        start_date = datetime(2013, 1, 1)
        end_date = datetime(2026, 12, 31)
        delta = end_date - start_date
        
        dates = [start_date + timedelta(days=i) for i in range(delta.days + 1)]
        df_temps = pl.DataFrame({"date_id": [d.date() for d in dates]}).with_columns([
            pl.col("date_id").dt.year().alias("year"),
            pl.col("date_id").dt.month().alias("month"),
            pl.col("date_id").dt.weekday().alias("day_of_week"),
            # --- MODIFICATION ICI : Remplacement de pl.where par pl.when ---
            pl.when(pl.col("date_id").dt.weekday().is_in([6, 7])).then(1).otherwise(0).alias("is_weekend")
        ])
        bulk_insert_polars_to_postgres(conn, df_temps, "Dim_Temps", ["date_id", "year", "month", "day_of_week", "is_weekend"])





        # 5. Chargement et insertion de l'Historique des Ventes (Table de Faits - Partie Réelle)
        print("📊 Chargement de la Table de Faits (Ventes Historiques)...")
        df_sales = pl.read_csv("Data/Sales_Cleaned.csv").with_columns([
            pl.col("date").str.to_date("%Y-%m-%d").alias("date_id"),
            pl.lit(0).alias("is_prediction") # 0 signifie données réelles du passé
        ]).rename({
            "sales": "quantity_sold",
            "store": "store_id",  # <-- ON AJOUTE CELA
            "item": "item_id"     # <-- ON AJOUTE CELA POUR SÉCURISER L'ITEM
        })
        
        bulk_insert_polars_to_postgres(conn, df_sales, "Fact_Ventes_Stocks", ["date_id", "store_id", "item_id", "quantity_sold", "is_prediction"])



        # Validation de l'ensemble de la transaction
        conn.commit()
        print(" Tout l'entrepôt de données PostgreSQL a été alimenté avec succès !")
        
    except Exception as e:
        if 'conn' in locals():
            conn.rollback()
        print(f" Une erreur est survenue, rollback effectué : {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()