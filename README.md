# Supply Chain Operations

An industrial supply-chain analytics and operations portal for tracking customer requests, spare parts, procurement, inventory and deliveries. Built with FastAPI, SQLAlchemy, Pandas and vanilla JavaScript, with PostgreSQL support and a SQLite demo.

All companies, requests and transactions are synthetic. This project has no affiliation with Airbus or any other industrial company.

## Features

- Role-scoped workspaces for operational managers, customers and suppliers.
- Customer request submission, priority filters, status tracking and scoped CSV exports.
- Purchase-order creation, supplier promise updates and full goods receipts.
- Partial customer deliveries, shipment history and duplicate-reference protection.
- Transactional inventory movements, adjustments and negative-stock prevention.
- Ten documented supply-chain KPIs, supplier comparisons, workload analysis and delivery trends.
- Validated ingestion with rejected-record reports and protection for shipment-backed requests.
- Excel and PDF reports, VBA automation source and a Windows Excel builder/validator.
- A native Google Sheets stakeholder workbook and atomic aggregate publication.
- Power Query/DAX source for Power BI and a Looker Studio setup guide.
- Late-delivery prediction compared with a statistical baseline, plus supplier lead-time anomaly flags.

## Quick start

Requires Python 3.12 or 3.13. From the project root:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pipeline.seed
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. The startup terminal prints a randomly generated demo password. Sign in as `manager`, `customer` or `supplier`. Set `DEMO_PASSWORD` before starting if you need a fixed password. API documentation is at `/docs`.

The customer demo represents Northline Manufacturing; the supplier demo represents Kern Components. Both have server-enforced access restrictions. The shared-password accounts and in-memory sessions are intended for a local demonstration.

## Generate data and reports

```bash
.venv/bin/python -m pipeline.run
.venv/bin/python -m pipeline.analytics
```

The reproducible dataset contains 360 requests, 120 purchase orders, 12 spare parts, four suppliers and six customers. Dates are relative to the seed date. Seeding leaves an existing database intact.

`reports/` contains relational CSV exports, KPI summaries, quality/reject reports, `weekly_report.xlsx`, `weekly_report.pdf` and analytics results. The workbook uses numeric KPI cells, frozen headers and conditional formatting for overdue and critical requests. The synthetic classifier did not outperform the simple baseline; its evaluation report records that result.

To ingest a trusted orders snapshot:

```bash
.venv/bin/python -m pipeline.ingest /path/to/orders.csv
.venv/bin/python -m pipeline.run
```

Ingestion upserts valid records and retains rejected rows. Requests with recorded shipment events are protected from bulk overwrites.

## PostgreSQL and Docker

```bash
cp .env.example .env
# Replace both example passwords in .env.
docker compose up --build
```

Compose starts PostgreSQL and serves the portal on localhost port 8000. To use an existing PostgreSQL server, set `DATABASE_URL` to a `postgresql+psycopg://...` URL before starting the application or pipeline. The schema is [docs/schema.sql](docs/schema.sql).

## Reporting integrations

| Integration | Included | Execution status |
|---|---|---|
| Google Sheets | Native stakeholder workbook with four tabs and three charts; aggregate publisher | Initial publication API-verified; scheduled refresh needs credentials |
| Power BI | Power Query transformation and DAX measures | Native dashboard authoring/publishing pending |
| Looker Studio | Source spreadsheet and report setup guide | Native report authoring/publishing pending |
| Excel | XLSX report, VBA module, native Windows build-and-validation script | Workbook structure verified; Excel/VBA execution pending |
| Browser demo | Playwright verification and WebM recording script | Runtime execution pending |

The manager Reports view links to the verified Google Sheet. Dashboard destinations enforce their own access; a portal link does not grant access to an external service.

For Sheets refresh:

```bash
.venv/bin/pip install -r requirements-integrations.txt
.venv/bin/python -m pipeline.publish_sheets --dry-run
# Configure Google application credentials and share the target Sheet with that identity.
.venv/bin/python -m pipeline.publish_sheets
```

The weekly workflow runs Mondays at 05:00 UTC once the GitHub repository, operational database secret and Google service-account secret are configured. See [BI setup](docs/BI_SETUP.md) and [delivery status](docs/DELIVERY_STATUS.md).

On Windows with Microsoft Excel, generate and validate an actual macro-enabled workbook:

```powershell
powershell -File excel/Build-And-Validate.ps1
```

The script embeds the VBA project, runs unattended imports and PDF export, compares row counts/KPIs and records validation evidence only after success. Organization-approved VBA project access is required; the script does not change security settings.

## Validation

```bash
.venv/bin/python -m unittest discover -s tests -v
node --check app/static/app.js
node --check app/static/operations.js
```

Twenty local API, data and publication tests have passed. They cover role isolation, CSRF, request validation, stock rollback, duplicate receipts/shipments, partial delivery completion, ingestion protection and Sheets publication request construction.

CI is configured to run tests against SQLite and PostgreSQL, generate reports, and execute the browser walkthrough with screenshots and a WebM artifact. Configured jobs are not evidence of a successful CI run; PostgreSQL and browser execution still require verification.

For browser verification on a permitted local runner, start the portal with `DEMO_PASSWORD` set, then:

```bash
npm install --no-save playwright
npx playwright install chromium
node scripts/record_demo.mjs
```

Use the same password environment for the portal and script. Outputs appear in `reports/browser/`.

## Structure

| Path | Purpose |
|---|---|
| `app/` | FastAPI API, transactional operations and web interface |
| `pipeline/` | Synthetic data, ingestion, validation, KPIs, reports and analytics |
| `data/` | Inspectable synthetic CSV snapshots |
| `bi/` | Power Query and DAX source |
| `excel/` | VBA module and native Excel build/verification script |
| `config/` | Authorized dashboard-link configuration |
| `docs/` | Requirements, KPI definitions, schema, BPMN and guides |
| `tests/` | API, data and publication tests |
| `.github/workflows/` | Validation, recording and scheduled-report jobs |

## Documentation

- [Workflow diagram](docs/workflow.svg) and [BPMN 2.0 model](docs/workflow.bpmn).
- [User guide](docs/USER_GUIDE.md) and [maintenance guide](docs/MAINTENANCE.md).
- [KPI formulas and limitations](docs/KPIS.md).
- [Business requirements, milestones and acceptance](docs/PROJECT.md).
- [Verified deliverables and outstanding dependencies](docs/DELIVERY_STATUS.md).
- [Demonstration walkthrough](docs/DEMO.md).
- [Commit-history provenance](docs/HISTORY.md).

Create a distributable source-and-report archive with `python scripts/package_release.py`. Its SHA-256 manifest can be used to verify the bundled files. Secrets, databases and installed dependencies are excluded.

## Scope and limitations

This is a local MVP. Production identity management, persistent sessions and audit trails need further work. Supplier receipts currently arrive in full; customer requests support partial shipments. Inventory turnover uses an opening/current-value approximation. Delivery adherence is measured against the current promise. Full external delivery is incomplete until the native BI reports, Excel execution, PostgreSQL/browser checks, scheduling and repository publication are verified.
