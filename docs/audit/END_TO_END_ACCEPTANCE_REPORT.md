# End-to-End Acceptance Report

The isolated acceptance run generated all four supported formats and ingested 1000 records from each format with a fresh DuckDB database.

Result:
- Valid unique CSV records: 953.
- Invalid records: 46.
- Last-record duplicate: 1.
- Gold fact rows: 953.
- Daily summary rows: 168.
- Pipeline completion was recorded.

The actual independent expected result for the first file was 953 valid unique rows from 1000 records, matching the implementation.
