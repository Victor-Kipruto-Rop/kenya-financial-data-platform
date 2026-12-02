# Security Audit

No real secret or private key was found in working files or recent Git history. `pip-audit` found no known vulnerabilities.

Findings:
- The default Metabase Postgres password has been removed. `METABASE_DB_PASSWORD` must be injected when enabling the analytics profile.
- Docker runs a non-root application user.
- Core SQL uses parameters rather than string interpolation.
- Compose configuration for all profiles confirms that Streamlit, Metabase and Prometheus host ports bind to loopback by default ([evidence](evidence/security/localhost_bindings.txt)). No application-level authentication is implemented; remote access requires an authenticated reverse proxy or equivalent access control.
- Local backup files use owner-only permissions; encrypt and access-control off-host backups.
