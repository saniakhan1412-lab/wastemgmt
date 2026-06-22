"""
build_db.py
Creates a local SQLite database file (wastemgmt.db) from the 4 clean CSVs,
with proper table structure and primary keys.

Run this from inside your wastemgmt project folder, with the venv active,
AFTER running clean_data.py (the clean_*.csv files must already exist).

    python build_db.py
"""

import sqlite3
import pandas as pd

# ---- 1. Connect to (or create) the database file ----
# This creates a real .db file in your project folder if it doesn't already exist.
conn = sqlite3.connect("wastemgmt.db")
cursor = conn.cursor()

# ---- 2. Create the 4 tables with proper structure ----
# Doing this manually (instead of letting pandas auto-create tables) means we keep
# correct data types and PRIMARY KEY / FOREIGN KEY constraints, just like the
# schema we built on sqliteonline.com.
cursor.executescript("""
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS food_listings;
DROP TABLE IF EXISTS receivers;
DROP TABLE IF EXISTS providers;

CREATE TABLE providers (
    Provider_ID INTEGER PRIMARY KEY,
    Name TEXT,
    Type TEXT,
    Address TEXT,
    City TEXT,
    Contact TEXT
);

CREATE TABLE receivers (
    Receiver_ID INTEGER PRIMARY KEY,
    Name TEXT,
    Type TEXT,
    City TEXT,
    Contact TEXT
);

CREATE TABLE food_listings (
    Food_ID INTEGER PRIMARY KEY,
    Food_Name TEXT,
    Quantity INTEGER,
    Expiry_Date TEXT,
    Provider_ID INTEGER,
    Provider_Type TEXT,
    Location TEXT,
    Food_Type TEXT,
    Meal_Type TEXT,
    FOREIGN KEY (Provider_ID) REFERENCES providers(Provider_ID)
);

CREATE TABLE claims (
    Claim_ID INTEGER PRIMARY KEY,
    Food_ID INTEGER,
    Receiver_ID INTEGER,
    Status TEXT,
    Timestamp TEXT,
    FOREIGN KEY (Food_ID) REFERENCES food_listings(Food_ID),
    FOREIGN KEY (Receiver_ID) REFERENCES receivers(Receiver_ID)
);
""")

# ---- 3. Load each clean CSV and insert into its matching table ----
# pandas' to_sql() with if_exists="append" inserts rows into the tables we
# already created above (instead of letting pandas make its own table).
providers = pd.read_csv("clean_providers.csv")
receivers = pd.read_csv("clean_receivers.csv")
food = pd.read_csv("clean_food_listings.csv")
claims = pd.read_csv("clean_claims.csv")

providers.to_sql("providers", conn, if_exists="append", index=False)
receivers.to_sql("receivers", conn, if_exists="append", index=False)
food.to_sql("food_listings", conn, if_exists="append", index=False)
claims.to_sql("claims", conn, if_exists="append", index=False)

conn.commit()

# ---- 4. Verify row counts ----
for table in ["providers", "receivers", "food_listings", "claims"]:
    count = cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {count} rows")

conn.close()
print("\nDone. wastemgmt.db created in this folder.")
