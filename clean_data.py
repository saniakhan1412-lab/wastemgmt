"""
clean_data.py
Cleans the 4 raw CSVs for the Local Food Wastage Management System project
and exports clean versions ready to import into SQLite Online.

Run this from inside your wastemgmt project folder, with the venv active:
    python clean_data.py
"""

import pandas as pd

# ---- 1. Load the 4 raw datasets ----
# These must be in the same folder as this script.
providers = pd.read_csv("providers_data.csv")
receivers = pd.read_csv("receivers_data.csv")
food = pd.read_csv("food_listings_data.csv")
claims = pd.read_csv("claims_data.csv")

# ---- 2. Strip whitespace from all text columns ----
# Prevents issues like "New Jessica " vs "New Jessica" being treated as different cities later.
for df in [providers, receivers, food, claims]:
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

# ---- 3. Convert dates to ISO format (YYYY-MM-DD) ----
# SQLite stores dates as text, but ISO format sorts and filters correctly.
# Source format is M/D/YYYY (e.g. "3/17/2025"), so we tell pandas that explicitly.
food["Expiry_Date"] = pd.to_datetime(food["Expiry_Date"], format="%m/%d/%Y").dt.strftime("%Y-%m-%d")

# Timestamp has a time component too (e.g. "3/5/2025 5:26"), so we keep hours:minutes.
claims["Timestamp"] = pd.to_datetime(claims["Timestamp"], format="%m/%d/%Y %H:%M").dt.strftime("%Y-%m-%d %H:%M:%S")

# ---- 4. Quick sanity check before saving ----
print("Providers:", providers.shape)
print("Receivers:", receivers.shape)
print("Food listings:", food.shape)
print("Claims:", claims.shape)
print()
print("Sample Expiry_Date after cleaning:", food["Expiry_Date"].head(3).tolist())
print("Sample Timestamp after cleaning:", claims["Timestamp"].head(3).tolist())

# ---- 5. Export cleaned CSVs ----
# These are the files you'll import into SQLite Online.
providers.to_csv("clean_providers.csv", index=False)
receivers.to_csv("clean_receivers.csv", index=False)
food.to_csv("clean_food_listings.csv", index=False)
claims.to_csv("clean_claims.csv", index=False)

print("\nDone. 4 clean_*.csv files saved in this folder.")
