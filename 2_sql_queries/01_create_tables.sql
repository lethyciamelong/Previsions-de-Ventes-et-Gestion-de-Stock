-- ============================================================================
-- SCRIPT DE CRÉATION DE L'ENTREPÔT DE DONNÉES (SCHÉMA EN ÉTOILE)
-- ============================================================================

-- 1. Suppression des tables existantes en cas de réinitialisation (Respect des contraintes)
DROP TABLE IF EXISTS Fact_Ventes_Stocks;
DROP TABLE IF EXISTS Dim_Produit;
DROP TABLE IF EXISTS Dim_Magasin;
DROP TABLE IF EXISTS Dim_Temps;

-- 2. Création de la Dimension Magasin
CREATE TABLE Dim_Magasin (
    store_id INT PRIMARY KEY,
    store_name VARCHAR(50) NOT NULL,
    city VARCHAR(50) NOT NULL,
    surface_area_m2 INT NOT NULL
);

-- 3. Création de la Dimension Produit
CREATE TABLE Dim_Produit (
    item_id INT PRIMARY KEY,
    product_name VARCHAR(50) NOT NULL,
    category VARCHAR(50) NOT NULL,
    cost_price DECIMAL(10, 2) NOT NULL,
    selling_price DECIMAL(10, 2) NOT NULL,
    lead_time_days INT NOT NULL,
    safety_stock_level INT NOT NULL
);

-- 4. Création de la Dimension Temps (Calendrier complet pour la BI)
CREATE TABLE Dim_Temps (
    date_id DATE PRIMARY KEY,
    year INT NOT NULL,
    month INT NOT NULL,
    day_of_week INT NOT NULL,
    is_weekend INT NOT NULL -- 1 pour week-end, 0 sinon
);

-- 5. Création de la Table de Faits Centrale
CREATE TABLE Fact_Ventes_Stocks (
    fact_id SERIAL PRIMARY KEY, -- Clé primaire technique (auto-incrémentée)
    date_id DATE NOT NULL,
    store_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity_sold INT NOT NULL,
    is_prediction INT NOT NULL, -- 0 = Donnée Historique Réelle, 1 = Prévision du Modèle ML
    
    -- Définition des clés étrangères pour garantir l'intégrité référentielle
    FOREIGN KEY (date_id) REFERENCES Dim_Temps(date_id),
    FOREIGN KEY (store_id) REFERENCES Dim_Magasin(store_id),
    FOREIGN KEY (item_id) REFERENCES Dim_Produit(item_id)
);

-- Création d'index pour accélérer les requêtes de jointures futures dans Power BI
CREATE INDEX idx_fact_date ON Fact_Ventes_Stocks(date_id);
CREATE INDEX idx_fact_store ON Fact_Ventes_Stocks(store_id);
CREATE INDEX idx_fact_item ON Fact_Ventes_Stocks(item_id);