# Website Sessions ETL Pipeline + Dashboard

Final project: complete ETL pipeline (Bronze → Silver → Gold) with a Streamlit
dashboard. All data access uses **raw SQL through DuckDB — no pandas**.

## 1. Dataset
`website_sessions.csv` — 714 raw rows of e-commerce website sessions (Mar–Jun 2024).

| Column | Description |
|---|---|
| session_id | Unique session ID |
| session_date | Date of session |
| customer_id | Customer (112 distinct) |
| store_id | Store (402, 403, 404) |
| device_type | mobile / desktop / tablet |
| browser_os | `Browser|OS`, e.g. `Chrome|Windows` |
| session_purchase_made | Whether the session ended in a purchase |
| session_duration_minutes | Session length |
| session_pages_visited | Pages viewed |
| session_quality_score | 0.0 – 0.62 (21 values are NULL) |

## 2. Architecture
```
website_sessions.csv ─► extract.py ─► bronze.parquet ─► transform.py ─► silver.parquet ─► gold.py ─► gold_*.parquet ─► app.py (Streamlit)
```

| Layer | File | What happens |
|---|---|---|
| Bronze | `extract.py` | Raw CSV copied as-is to Parquet (714 rows) |
| Silver | `transform.py` | `DISTINCT` removes duplicates (714 → 700); `browser_os` split into `browser` and `os`; `device_type` trimmed; NULL purchase flags → false |
| Gold | `gold.py` | Business-level tables (below) |

### Gold tables
| Table | Grain | Purpose |
|---|---|---|
| `gold_sessions.parquet` | 1 row / session | Curated fact table: month, weekday, device, browser/OS label, `purchase_flag`, `duration_bucket` |
| `gold_daily_kpis.parquet` | 1 row / day | Sessions, purchases, conversion %, avg duration/pages/quality |
| `gold_customer_summary.parquet` | 1 row / customer | Sessions, purchases, conversion %, total minutes, first/last session |

## 3. Dashboard (`app.py`)
Sidebar filters: date range, store, device. Every chart runs a raw SQL query
(parameterised with `?`) against the gold Parquet files.

- KPI cards: sessions, unique customers, purchases, conversion rate, avg duration, avg pages
- Sessions + conversion trend (daily / weekly / monthly)
- Conversion by device; sessions & purchases by store
- Top browser/OS combinations; conversion by session duration; sessions by weekday
- Top 10 customers table

### Key findings (unfiltered)
- Overall conversion is **19.57%** (137 purchases / 700 sessions).
- **Mobile converts best (24.4%)**, desktop 18.9%, tablet lowest (10.3%).
- Shorter sessions convert better: 24.5% for 20–39 min vs 15.6% for 60+ min.
- Stores are similar: 402 = 18.6%, 403 = 19.7%, 404 = 20.4%.

## 4. How to run
```bash
pip install -r requirements.txt
python extract.py      # bronze
python transform.py    # silver
python gold.py         # gold
streamlit run app.py
```
Run the scripts from the project folder (they use relative paths).

## 5. Data quality notes
- 14 exact duplicate rows were removed in Silver.
- `session_quality_score` has 21 NULLs; they are left as NULL and ignored by `AVG`.
- Silver contains a stray extra column `device_type_1` (a duplicate of `device_type`);
  Gold does not use it. Consider removing it from `transform.py`.

## 6. Team
Rodel P. Badilla Jr.
Renell Josh I. Cuerquis
Jose Gabriel Yana
