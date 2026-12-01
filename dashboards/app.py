from pathlib import Path
import sys

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.warehouse.database import Warehouse

st.set_page_config(page_title="Financial Data Platform", layout="wide")
st.title("Synthetic Kenyan Financial Data Platform")
st.caption("All displayed records are generated synthetic educational data.")

warehouse = Warehouse()
warehouse.initialize()

with warehouse.connect() as connection:
    summary = connection.execute(
        """SELECT COUNT(*) transactions,
                  COALESCE(SUM(amount), 0) transaction_value,
                  COALESCE(SUM(fee), 0) fees
           FROM gold.fact_transactions"""
    ).fetchdf()
    status = connection.execute(
        """SELECT transaction_status, COUNT(*) transaction_count
           FROM gold.fact_transactions GROUP BY 1 ORDER BY 2 DESC"""
    ).fetchdf()
    daily = connection.execute(
        """SELECT transaction_date, SUM(transaction_volume) transaction_volume
           FROM gold.daily_transaction_summary GROUP BY 1 ORDER BY 1"""
    ).fetchdf()
    quality = connection.execute(
        """SELECT
               (SELECT COUNT(*) FROM bronze.transactions) valid_and_ingested,
               (SELECT COUNT(*) FROM bronze.rejected_transactions) rejected,
               (SELECT COUNT(*) FROM bronze.ingestion_runs) ingestion_runs"""
    ).fetchdf()
    reconciliation = connection.execute(
        """SELECT outcome, COUNT(*) outcome_count
           FROM audit.reconciliation_results
           GROUP BY 1 ORDER BY 2 DESC"""
    ).fetchdf()
    quality_history = connection.execute(
        """SELECT check_name, dimension, passed, records_evaluated,
                  records_failed, evaluated_at
           FROM audit.data_quality_results
           ORDER BY evaluated_at DESC LIMIT 100"""
    ).fetchdf()

columns = st.columns(3)
columns[0].metric("Transactions", f"{int(summary.iloc[0]['transactions']):,}")
columns[1].metric("Transaction value (KES)", f"{float(summary.iloc[0]['transaction_value']):,.2f}")
columns[2].metric("Fees (KES)", f"{float(summary.iloc[0]['fees']):,.2f}")

if not status.empty:
    st.subheader("Transaction status")
    st.bar_chart(status.set_index("transaction_status"))
if not daily.empty:
    st.subheader("Daily transaction volume")
    st.line_chart(daily.set_index("transaction_date"))

st.subheader("Data quality")
st.dataframe(quality, hide_index=True)
if not reconciliation.empty:
    st.subheader("Reconciliation outcomes")
    st.bar_chart(reconciliation.set_index("outcome"))
if not quality_history.empty:
    st.subheader("Quality history")
    st.dataframe(quality_history, hide_index=True)
