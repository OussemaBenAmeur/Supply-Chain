# Completion evidence and remaining dependencies

## Verified deliverables

Twenty local API/data/publication tests pass. The pipeline processed all 360 requests without rejects. Generated workbook XML was checked for numeric KPI cells, frozen headers and operational conditional rules; this is structural validation, not Microsoft Excel execution.

The local operational implementation is complete for the documented MVP: request tracking, procurement, full PO receipts, stock ledger, partial customer deliveries, scoped access, KPI calculations, ETL validation, synthetic data, Excel/PDF reporting and baseline-compared analytics.

A native Google Sheets stakeholder workbook was created in the connected account's ChatGPT folder:
https://docs.google.com/spreadsheets/d/1LxJwVJfTPMZ56xVeH1jQ9o9fgMm9P0vTRE_XzWIJu5U/edit

The KPIs tab contains 12 metrics plus snapshot date. Suppliers, Trends and Workload contain four suppliers, six delivery months and four operational teams respectively. Native supplier-reliability, monthly-OTD and team-workload charts were created. All values, sheet IDs and chart presence were verified through the Google Sheets API. Native visual rendering is unverified because browser execution is restricted. This workbook has not been publicly shared and is not a Looker Studio report.

The publisher now uses one atomic Sheets batch update, preserves formatting, removes stale data, extends chart ranges and writes typed numeric values. Its transformations and request construction have four dedicated tests. The initial snapshot was published using the connected Google Sheets tools. Scheduled publication is configured as code, not activated.

## Work that requires access or another runtime

| Deliverable | Concrete remaining dependency |
|---|---|
| Power BI dashboard | Connect Microsoft Power BI and select a writable workspace/report. Power Query and DAX are ready; there is no finished native report yet. |
| Looker Studio dashboard | Editable report/browser access is needed. The real source Sheet now exists and BI_SETUP.md specifies the report. |
| Scheduled Sheets refresh | Publish repository and configure an operational DATABASE_URL and service-account credential secret. Share the source workbook with that service-account email. Workflow runs Monday at 05:00 UTC once configured. |
| Macro-enabled workbook | Run excel/Build-And-Validate.ps1 on Windows with Excel and organization-approved VBA project access. It embeds the source, runs import/refresh/PDF macros and writes evidence only on success. No .xlsm is claimed yet. |
| PostgreSQL validation | PostgreSQL/Docker runtime is absent locally. CI runs API tests on PostgreSQL and SQLite plus the PostgreSQL reporting pipeline once the repository is published. |
| Browser verification and video | Browser startup and loopback sockets are restricted here. CI runs scripts/record_demo.mjs and retains actual screenshots/WebM once published. |
| GitHub repository | No project repository is exposed by the connected GitHub account. The tool can write existing repos but cannot create one. A destination URL/connection is required; unrelated repositories were not modified. The local .git directory is read-only and contains no repository metadata. |

The release ZIP is a source-and-artifact handoff, not evidence of GitHub publication. It excludes passwords, database files, credentials, caches and installed dependencies. No external dashboards, CI run, Excel execution or demonstration recording are represented as complete without their actual results.
