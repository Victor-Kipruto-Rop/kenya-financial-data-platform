# Medallion Audit

Bronze preserves source payload and ingestion metadata. Invalid records go to `bronze.rejected_transactions`.

Silver refreshes validity status and gold refreshes fact and summary tables. The gold refresh deleted and rebuilt summaries and facts, while preserving duplicate-safe upstream bronze records.

No explicit upstream success gate prevents gold publication if a refresh task fails; exceptions normally propagate, but orchestration should enforce stage dependencies and status gates.
