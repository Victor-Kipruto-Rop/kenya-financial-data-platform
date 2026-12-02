# Analytics Audit

The Streamlit dashboard reads gold facts and summaries. Financial overview metrics now group by currency in a warehouse query helper; a regression test confirms KES and USD totals remain separate and monetary values retain Decimal precision. Status, daily activity, quality and reconciliation panels also query warehouse tables.

Metabase and PostgreSQL containers are present, but no dashboard export or configured dashboards were verified. The currency-separated Streamlit metric is independently tested at its query seam; the other dashboard figures and Metabase panels still need end-to-end SQL comparison and operational verification.
