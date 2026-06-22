"""
app.py
Local Food Wastage Management System - Streamlit App

Run with:
    streamlit run app.py
"""

import streamlit as st
import sqlite3
import pandas as pd

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="Local Food Wastage Management System",
    page_icon="🍲",
    layout="wide"
)

# ============================================================
# DATABASE CONNECTION
# ============================================================
# @st.cache_resource keeps one shared connection alive across reruns,
# instead of opening a new connection every time the user clicks something.
@st.cache_resource
def get_connection():
    return sqlite3.connect("wastemgmt.db", check_same_thread=False)

conn = get_connection()

def run_query(query, params=None):
    """Helper: runs a SELECT query and returns a pandas DataFrame."""
    return pd.read_sql_query(query, conn, params=params)

def run_action(query, params=None):
    """Helper: runs an INSERT/UPDATE/DELETE and commits the change."""
    cursor = conn.cursor()
    cursor.execute(query, params or [])
    conn.commit()

# ============================================================
# SIDEBAR NAVIGATION
# ============================================================
st.sidebar.title("🍲 Food Wastage System")
page = st.sidebar.radio(
    "Navigate",
    ["Overview", "Browse & Filter Listings", "Manage Listings (CRUD)", "Analysis & Insights"]
)

# ============================================================
# PAGE 1: OVERVIEW
# ============================================================
if page == "Overview":
    st.title("Local Food Wastage Management System")
    st.write("Connecting surplus food providers with people and organizations who need it.")

    # Quick top-level numbers across the whole dataset
    col1, col2, col3, col4 = st.columns(4)
    total_providers = run_query("SELECT COUNT(*) AS c FROM providers")["c"][0]
    total_receivers = run_query("SELECT COUNT(*) AS c FROM receivers")["c"][0]
    total_food = run_query("SELECT SUM(Quantity) AS c FROM food_listings")["c"][0]
    total_claims = run_query("SELECT COUNT(*) AS c FROM claims")["c"][0]

    col1.metric("Total Providers", total_providers)
    col2.metric("Total Receivers", total_receivers)
    col3.metric("Total Food Quantity", int(total_food))
    col4.metric("Total Claims", total_claims)

    st.subheader("Claim Status Breakdown")
    status_df = run_query("""
        SELECT Status, COUNT(*) AS count
        FROM claims
        GROUP BY Status
    """)
    st.bar_chart(status_df.set_index("Status"))

# ============================================================
# PAGE 2: BROWSE & FILTER LISTINGS
# ============================================================
elif page == "Browse & Filter Listings":
    st.title("Browse Food Listings")
    st.write("Filter available food by city, provider, food type, and meal type.")

    # Pull distinct filter options straight from the data, so the dropdowns
    # always match what's actually in the database.
    cities = ["All"] + sorted(run_query("SELECT DISTINCT Location FROM food_listings")["Location"].tolist())
    providers_list = ["All"] + sorted(run_query("SELECT DISTINCT Name FROM providers")["Name"].tolist())
    food_types = ["All"] + sorted(run_query("SELECT DISTINCT Food_Type FROM food_listings")["Food_Type"].tolist())
    meal_types = ["All"] + sorted(run_query("SELECT DISTINCT Meal_Type FROM food_listings")["Meal_Type"].tolist())

    col1, col2, col3, col4 = st.columns(4)
    sel_city = col1.selectbox("City", cities)
    sel_provider = col2.selectbox("Provider", providers_list)
    sel_food_type = col3.selectbox("Food Type", food_types)
    sel_meal_type = col4.selectbox("Meal Type", meal_types)

    # Build the query dynamically based on which filters are active.
    # We join to providers so we can show contact details alongside each listing.
    query = """
        SELECT f.Food_ID, f.Food_Name, f.Quantity, f.Expiry_Date,
               f.Location, f.Food_Type, f.Meal_Type,
               p.Name AS Provider_Name, p.Type AS Provider_Type, p.Contact
        FROM food_listings f
        JOIN providers p ON f.Provider_ID = p.Provider_ID
        WHERE 1=1
    """
    params = []
    if sel_city != "All":
        query += " AND f.Location = ?"
        params.append(sel_city)
    if sel_provider != "All":
        query += " AND p.Name = ?"
        params.append(sel_provider)
    if sel_food_type != "All":
        query += " AND f.Food_Type = ?"
        params.append(sel_food_type)
    if sel_meal_type != "All":
        query += " AND f.Meal_Type = ?"
        params.append(sel_meal_type)

    results = run_query(query, params)
    st.write(f"**{len(results)} listings found**")
    st.dataframe(results, use_container_width=True)

# ============================================================
# PAGE 3: MANAGE LISTINGS (CRUD)
# ============================================================
elif page == "Manage Listings (CRUD)":
    st.title("Manage Food Listings")
    tab1, tab2, tab3 = st.tabs(["➕ Add Listing", "✏️ Update Listing", "🗑️ Delete Listing"])

    # ---- ADD ----
    with tab1:
        st.subheader("Add a new food listing")
        with st.form("add_form"):
            food_name = st.text_input("Food Name")
            quantity = st.number_input("Quantity", min_value=1, step=1)
            expiry_date = st.date_input("Expiry Date")
            provider_id = st.number_input("Provider ID", min_value=1, step=1)
            provider_type = st.text_input("Provider Type")
            location = st.text_input("Location (City)")
            food_type = st.selectbox("Food Type", ["Vegetarian", "Non-Vegetarian", "Vegan"])
            meal_type = st.selectbox("Meal Type", ["Breakfast", "Lunch", "Dinner", "Snacks"])
            submitted = st.form_submit_button("Add Listing")

            if submitted:
                # Check the Provider_ID actually exists before inserting,
                # since food_listings has a foreign key to providers.
                exists = run_query("SELECT 1 FROM providers WHERE Provider_ID = ?", [provider_id])
                if exists.empty:
                    st.error(f"Provider_ID {provider_id} doesn't exist. Check the providers table.")
                else:
                    run_action("""
                        INSERT INTO food_listings
                        (Food_Name, Quantity, Expiry_Date, Provider_ID, Provider_Type, Location, Food_Type, Meal_Type)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, [food_name, quantity, str(expiry_date), provider_id, provider_type, location, food_type, meal_type])
                    st.success(f"Added '{food_name}' to listings.")

    # ---- UPDATE ----
    with tab2:
        st.subheader("Update an existing listing")
        food_ids = run_query("SELECT Food_ID FROM food_listings ORDER BY Food_ID")["Food_ID"].tolist()
        sel_id = st.selectbox("Select Food_ID to update", food_ids)

        current = run_query("SELECT * FROM food_listings WHERE Food_ID = ?", [sel_id]).iloc[0]

        with st.form("update_form"):
            new_quantity = st.number_input("Quantity", min_value=0, step=1, value=int(current["Quantity"]))
            new_location = st.text_input("Location", value=current["Location"])
            new_food_type = st.selectbox(
                "Food Type", ["Vegetarian", "Non-Vegetarian", "Vegan"],
                index=["Vegetarian", "Non-Vegetarian", "Vegan"].index(current["Food_Type"])
            )
            update_submitted = st.form_submit_button("Update Listing")

            if update_submitted:
                run_action("""
                    UPDATE food_listings
                    SET Quantity = ?, Location = ?, Food_Type = ?
                    WHERE Food_ID = ?
                """, [new_quantity, new_location, new_food_type, sel_id])
                st.success(f"Updated Food_ID {sel_id}.")

    # ---- DELETE ----
    with tab3:
        st.subheader("Delete a listing")
        food_ids_del = run_query("SELECT Food_ID FROM food_listings ORDER BY Food_ID")["Food_ID"].tolist()
        del_id = st.selectbox("Select Food_ID to delete", food_ids_del, key="delete_select")

        if st.button("Delete Listing", type="primary"):
            run_action("DELETE FROM food_listings WHERE Food_ID = ?", [del_id])
            st.success(f"Deleted Food_ID {del_id}.")
            st.rerun()

# ============================================================
# PAGE 4: ANALYSIS & INSIGHTS (the 15 SQL queries)
# ============================================================
elif page == "Analysis & Insights":
    st.title("Analysis & Insights")
    st.write("Results from the 15 SQL queries answering the project's key business questions.")

    # Each entry: (display name, SQL query)
    queries = {
        "1. Providers per city": "SELECT City, COUNT(*) AS provider_count FROM providers GROUP BY City ORDER BY provider_count DESC",
        "1b. Receivers per city": "SELECT City, COUNT(*) AS receiver_count FROM receivers GROUP BY City ORDER BY receiver_count DESC",
        "2. Food contributed by provider type": "SELECT Provider_Type, SUM(Quantity) AS total_quantity FROM food_listings GROUP BY Provider_Type ORDER BY total_quantity DESC",
        "4. Top receivers by claim count": """
            SELECT r.Name, r.Type, COUNT(c.Claim_ID) AS total_claims
            FROM claims c JOIN receivers r ON c.Receiver_ID = r.Receiver_ID
            GROUP BY r.Receiver_ID ORDER BY total_claims DESC LIMIT 10
        """,
        "5. Total food quantity available": "SELECT SUM(Quantity) AS total_food_available FROM food_listings",
        "6. Top cities by listing count": "SELECT Location, COUNT(*) AS listing_count FROM food_listings GROUP BY Location ORDER BY listing_count DESC LIMIT 10",
        "7. Most common food types": "SELECT Food_Type, COUNT(*) AS count FROM food_listings GROUP BY Food_Type ORDER BY count DESC",
        "8. Claims per food item": """
            SELECT f.Food_Name, COUNT(c.Claim_ID) AS claim_count
            FROM claims c JOIN food_listings f ON c.Food_ID = f.Food_ID
            GROUP BY f.Food_Name ORDER BY claim_count DESC
        """,
        "9. Top providers by successful claims": """
            SELECT p.Name, p.Type, COUNT(c.Claim_ID) AS successful_claims
            FROM claims c
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            JOIN providers p ON f.Provider_ID = p.Provider_ID
            WHERE c.Status = 'Completed'
            GROUP BY p.Provider_ID ORDER BY successful_claims DESC LIMIT 10
        """,
        "10. Claim status percentage breakdown": """
            SELECT Status, COUNT(*) AS count,
                   ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM claims), 2) AS percentage
            FROM claims GROUP BY Status
        """,
        "11. Avg quantity claimed per receiver": """
            SELECT r.Name, ROUND(AVG(f.Quantity), 2) AS avg_quantity_claimed
            FROM claims c
            JOIN food_listings f ON c.Food_ID = f.Food_ID
            JOIN receivers r ON c.Receiver_ID = r.Receiver_ID
            GROUP BY r.Receiver_ID ORDER BY avg_quantity_claimed DESC LIMIT 10
        """,
        "12. Most claimed meal type": """
            SELECT f.Meal_Type, COUNT(c.Claim_ID) AS claim_count
            FROM claims c JOIN food_listings f ON c.Food_ID = f.Food_ID
            GROUP BY f.Meal_Type ORDER BY claim_count DESC
        """,
        "13. Total food donated by provider": """
            SELECT p.Name, p.Type, SUM(f.Quantity) AS total_donated
            FROM food_listings f JOIN providers p ON f.Provider_ID = p.Provider_ID
            GROUP BY p.Provider_ID ORDER BY total_donated DESC LIMIT 10
        """,
        "14. Listings expiring within 3 days": """
            SELECT f.Food_Name, f.Quantity, f.Expiry_Date, p.Name AS Provider, f.Location
            FROM food_listings f JOIN providers p ON f.Provider_ID = p.Provider_ID
            WHERE date(f.Expiry_Date) <= date('now', '+3 days')
            ORDER BY f.Expiry_Date ASC
        """,
        "15. Listings never claimed (wastage)": """
            SELECT f.Food_Name, f.Quantity, f.Location, p.Name AS Provider
            FROM food_listings f JOIN providers p ON f.Provider_ID = p.Provider_ID
            WHERE f.Food_ID NOT IN (SELECT Food_ID FROM claims)
            ORDER BY f.Quantity DESC
        """,
    }

    selected_query = st.selectbox("Select a query to view", list(queries.keys()))
    result_df = run_query(queries[selected_query])
    st.dataframe(result_df, use_container_width=True)

    # Show a simple chart automatically when the result has exactly 2 columns
    # (one category, one number) — covers most of the queries above.
    if result_df.shape[1] == 2 and pd.api.types.is_numeric_dtype(result_df.iloc[:, 1]):
        st.bar_chart(result_df.set_index(result_df.columns[0]))
