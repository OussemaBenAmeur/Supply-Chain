# Delivery plan and acceptance

Business goal: give industrial operations a single request queue, delivery accountability, visibility of stock exposure, supplier adherence and workload. All companies and data are fictional and unaffiliated with Airbus.

| Milestone | User story / acceptance | State |
|---|---|---|
| M1 Data foundation | Analyst can reproduce six months of linked customers, suppliers, parts, requests and POs; foreign keys and quantities validated | Implemented; SQLite tested, PostgreSQL DDL provided |
| M2 Operational MVP | Customer submits/reads own requests; supplier sees assigned parts only; manager updates deliveries; invalid values rejected | Implemented, API tests |
| M3 Performance | Manager sees ten defined KPIs, historical trends, supplier summaries and backlog by team; hand calculations match | Implemented, arithmetic tested |
| M4 Reporting | Analyst generates CSV, XLSX, PDF, quality report and rejects without desktop tools | Executed locally |
| M5 BI integrations | Analyst imports Power Query/DAX, publishes aggregate-only Sheets and builds external Looker overview | Native Google Sheet published and API-verified; Power BI/Looker and scheduled credentials pending |
| M6 Excel automation | User imports VBA into a macro-enabled workbook, refreshes snapshots and exports weekly PDF | Workbook and VBA ready; desktop execution pending |
| M7 Complementary analytics | Analyst compares time-separated classifier to baseline and flags lead-time outliers | Executed; baseline outperformed model |
| M8 Delivery | Maintainer can run setup, tests, backups and demo | Guides provided; GitHub publication and video recording pending |

Kanban: Done — M1–M4 local implementation, M7. Ready for external validation — PostgreSQL container, M5 and M6. To do — GitHub publication, production identity/audit/rate limiting, dashboard publishing and demonstration recording. Twenty API/data/publication tests cover authentication, CSRF, role scope, request creation, partial delivery completion, duplicate reference protection, insufficient-stock rollback, stock adjustments, PO receipts, supplier promises, report access, ingestion protection, KPI arithmetic and dirty data handling. Account-side outputs require validation before marking their milestones complete.

Implemented continuation: procurement and movement portal views, transactional receipt and delivery ledger, partial customer shipments, delivery history, scoped report downloads, role-filtered dashboard links, additive schema update, PostgreSQL CI smoke configuration and an executable browser-demo recording script. Power BI/Looker artifacts, scheduled Sheets publishing, desktop VBA validation, actual browser/video execution and GitHub publication remain pending. Initial native Sheets publication is complete.

Final continuation: a real native Google Sheet with four tabs and three charts was created and API-verified. Atomic aggregate refresh, a weekly publishing workflow, Excel unattended refresh plus a native build/verification script, and CI browser/video artifacts are implemented as source. See DELIVERY_STATUS.md for unresolved service/runtime dependencies.
