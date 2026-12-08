# Simple Website Sessions Dashboard
# Streamlit for the page, DuckDB (raw SQL) for the data. No pandas.

import duckdb
import streamlit as st
import plotly.graph_objects as go

# ---------- 1. Page setup ----------
st.set_page_config(page_title="Website Sessions Dashboard", layout="wide")
st.title("Website Sessions Dashboard")
st.write("Data comes from the gold layer (gold_sessions.parquet).")

# ---------- 2. Connect to DuckDB ----------
con = duckdb.connect()

# ---------- 3. Filter (sidebar) ----------
st.sidebar.header("Filter")

# Get the list of stores using a SQL query
store_rows = con.execute(
    "SELECT DISTINCT store_id FROM 'gold_sessions.parquet' ORDER BY store_id"
).fetchall()
store_list = [row[0] for row in store_rows]

chosen_stores = st.sidebar.multiselect("Store", store_list, default=store_list)

if len(chosen_stores) == 0:
    st.warning("Please choose at least one store.")
    st.stop()

# ---------- 4. KPI cards ----------
kpi = con.execute("""
    SELECT
        COUNT(*)                              AS total_sessions,
        SUM(purchase_flag)                    AS total_purchases,
        ROUND(100.0 * AVG(purchase_flag), 2)  AS conversion_rate,
        ROUND(AVG(duration_min), 1)           AS avg_duration
    FROM 'gold_sessions.parquet'
    WHERE list_contains(?, store_id)
""", [chosen_stores]).fetchone()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Sessions", kpi[0])
col2.metric("Total Purchases", kpi[1])
col3.metric("Conversion Rate", str(kpi[2]) + "%")
col4.metric("Avg Duration (min)", kpi[3])

st.divider()

# ---------- 5. Chart 1: Conversion rate by device ----------
st.subheader("Conversion Rate by Device")

device_rows = con.execute("""
    SELECT device, ROUND(100.0 * AVG(purchase_flag), 2) AS conversion_rate
    FROM 'gold_sessions.parquet'
    WHERE list_contains(?, store_id)
    GROUP BY device
    ORDER BY device
""", [chosen_stores]).fetchall()

fig1 = go.Figure(go.Bar(
    x=[row[0] for row in device_rows],   # device names
    y=[row[1] for row in device_rows],   # conversion rates
))
fig1.update_layout(yaxis_title="Conversion Rate (%)")
st.plotly_chart(fig1)

# ---------- 6. Chart 2: Sessions per month ----------
st.subheader("Sessions per Month")

month_rows = con.execute("""
    SELECT month, COUNT(*) AS sessions
    FROM 'gold_sessions.parquet'
    WHERE list_contains(?, store_id)
    GROUP BY month
    ORDER BY month
""", [chosen_stores]).fetchall()

fig2 = go.Figure(go.Scatter(
    x=[row[0] for row in month_rows],
    y=[row[1] for row in month_rows],
    mode="lines+markers",
))
fig2.update_layout(yaxis_title="Sessions")
st.plotly_chart(fig2)

# ---------- 7. Chart 3: Sessions per store ----------
st.subheader("Sessions per Store")

store_count_rows = con.execute("""
    SELECT CAST(store_id AS VARCHAR) AS store, COUNT(*) AS sessions
    FROM 'gold_sessions.parquet'
    WHERE list_contains(?, store_id)
    GROUP BY store_id
    ORDER BY store_id
""", [chosen_stores]).fetchall()

fig3 = go.Figure(go.Bar(
    x=[row[0] for row in store_count_rows],
    y=[row[1] for row in store_count_rows],
))
fig3.update_layout(xaxis_title="Store ID", yaxis_title="Sessions")
st.plotly_chart(fig3)

# ---------- 8. Data table ----------
st.subheader("Sample Data (first 20 rows)")

cursor = con.execute("""
    SELECT session_id, session_date, store_id, device, browser, os,
           purchase, duration_min, pages_visited
    FROM 'gold_sessions.parquet'
    WHERE list_contains(?, store_id)
    ORDER BY session_date
    LIMIT 20
""", [chosen_stores])

column_names = [d[0] for d in cursor.description]
table_rows = cursor.fetchall()
st.table([dict(zip(column_names, row)) for row in table_rows])
