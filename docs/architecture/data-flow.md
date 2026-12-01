# Data Flow

1. Generator creates labeled synthetic transaction files under `data/raw/`.
2. Ingestion discovers supported files and processes bounded batches.
3. Valid records enter `bronze.transactions`; malformed records enter `bronze.rejected_transactions`.
4. Silver refresh standardizes currencies, statuses, timestamps, and validation state.
5. Gold refresh builds facts, dimensions, and daily summaries using DECIMAL sums.
6. dbt independently builds staging, intermediate, and mart models.
7. Streamlit reads gold facts and summaries.
