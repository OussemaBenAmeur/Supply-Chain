# Maintenance

Python/FastAPI serves HTML/CSS/JS and a JSON API. SQLAlchemy models are shared by SQLite and PostgreSQL. Pandas reporting reads relational snapshots; the optional classifier has a strictly chronological split and only submission-time features. PostgreSQL DDL is docs/schema.sql; ORM metadata creates tables on a fresh database. The shipment and movement tables are additive and created on startup without resetting existing data. Existing deployments with other schema changes require reviewed schema migrations; create_all does not migrate.

## Jobs and recovery

For a trusted operational source, run `python -m pipeline.ingest source_orders.csv` to validate and transactionally upsert valid request IDs. Invalid rows are retained in reports/ingestion_rejects.csv; foreign keys must already exist. Ingestion replaces all order attributes for matching IDs, so use only an authoritative source and back up before loading. Then run `python -m pipeline.run` after ingestion or daily. It exports a complete snapshot and rejects bad orders into rejected_orders.csv. `--input path.csv` validates an alternative orders snapshot for reporting without changing portal records. It normalizes date/numeric types, detects duplicate IDs, checks FK references, date/quantity consistency and required fields. It keeps the first occurrence of duplicate IDs and rejects later ones. Fix rejected source records and rerun; never silently discard the rejection report. Output files are overwritten, so do not serve them during a run; use timestamped --out directories when retaining audit history. The quality JSON reconciles accepted + rejected to source count.

Example crontab (replace paths and use an environment file loaded by your scheduler):
`0 6 * * 1 cd /path/supply-chain && .venv/bin/python -m pipeline.run >> /path/logs/supply-chain.log 2>&1`

Run analytics after the default reports directory has been created. Inspect analytics.json rather than assuming ML improves on the baseline. MAD anomalies are statistical flags, not confirmed supplier failures.

Back up PostgreSQL using pg_dump and test restores in a separate database. For SQLite, stop writers before copying supply_chain.db. Delete the demo DB only when intentionally resetting all records. Seed is deterministic relative to its as-of date and only runs on an empty customer table. Pin transitive dependencies for a deployed environment after validation.

## Deployment limits

The app is a local MVP. Demo accounts share a password; real deployment needs individual identities, secure password storage, throttling, durable sessions, audit trails and an identity provider. In-memory sessions require one worker. Set COOKIE_SECURE=true behind HTTPS; never publish the demo endpoint directly. Mutations require a same-session CSRF token. Entity identity is assigned server-side, not taken from client role headers. Docker binds the portal to loopback. Purchase-order creation, promise editing, full receipts, stock adjustments and multi-shipment delivery are implemented. Partial supplier receipts, cancellations, original-promise audit history and published third-party dashboards remain pending. Ledger-backed requests are rejected by bulk ingestion to preserve operational delivery history.

Validation performed in the supplied sandbox uses the existing ML Python environment because internet package installation is unavailable. Loopback sockets are blocked here, including asyncio thread wake-ups; the API test run used a temporary selector heartbeat wrapper outside the repository. Browser rendering is also blocked by sandbox socket restrictions. Initial Google Sheets publication was completed and verified through the connected API. PostgreSQL/Docker, Excel VBA, Power BI Desktop, scheduled Sheets refresh and Looker Studio still require their respective runtimes/accounts and remain unverified integrations.

## Dashboard links and automated verification

Set DASHBOARD_LINKS to a JSON list of `{ "name": "Report", "url": "https://...", "roles": ["manager"] }` entries. Only HTTPS URLs with explicitly allowed roles are returned by the API. These links do not grant authorization at the destination. Reports are files from the last CLI pipeline run and require manager access; they are not generated on download.

GitHub Actions configuration runs the test suite on SQLite and PostgreSQL, JavaScript syntax checks and a PostgreSQL pipeline smoke test when the repository is published. This workflow has not run in the restricted local workspace. Optional browser verification/recording: install Playwright (`npm install --no-save playwright`, `npx playwright install chromium`), start the portal with DEMO_PASSWORD set, and run `node scripts/record_demo.mjs` with the same password environment. It checks manager/customer/supplier navigation and a mobile overflow condition, saving desktop/mobile screenshots and a WebM walkthrough in reports/browser. This requires browser and socket permissions absent here.

PostgreSQL seeding and explicit-ID ingestion synchronize primary-key sequences before commit, so subsequent portal inserts do not collide with imported IDs. External ingestion is an administrative job and should run without concurrent bulk loads.
