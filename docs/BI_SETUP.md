# Power BI and Looker Studio handoff

Native Power BI and Looker Studio dashboards are not published by this repository. These require Power BI Desktop and an authenticated Google account respectively.

## Power BI Desktop

1. Run the pipeline. Import orders, customers, parts, suppliers and purchase_orders CSV files from reports. Use `bi/orders.pq` for the orders query, defining the ReportFolder parameter. Set IDs and counts to whole numbers, monetary fields to decimal, all dates to Date. Blank actual/received dates must become null.
2. Create single-direction one-to-many relationships: customers.id → orders.customer_id; parts.id → orders.part_id; suppliers.id → parts.supplier_id; suppliers.id → purchase_orders.supplier_id. Do not additionally relate parts to POs, which would create ambiguous supplier filter paths.
3. Create measures from `bi/measures.dax`. Default dataset dates must not include future actual deliveries. Create a calendar and relate it to orders.created_date for submission cohort analysis; use a separate delivery calendar for actual_date trends, and label the date basis clearly.
4. Executive page: OTD/OTIF/backlog/stockout cards, team workload bars, delivery-month OTD line. Supplier page: reliability/lead-time table and supplier → part → request drill-down. Inventory page: stock versus reorder point with zero-stock red and below-reorder amber. Requests page: request/customer/status/priority/dates table with overdue conditional formatting. Workload page: team/status matrix and overdue counts.
5. Add customer, supplier, priority and status slicers. Use drill-through on customer and supplier IDs. Validate unfiltered totals against reports/kpis.json before sharing. Desktop local files require an on-premises gateway or a different data source for service refresh. Do not share operational detail with external viewers without row-level security.

## Google Sheets → Looker Studio

1. Install optional dependencies with `pip install -r requirements-integrations.txt`. The project stakeholder spreadsheet now exists (see DELIVERY_STATUS.md), with tabs KPIs, Suppliers, Trends and Workload. Share only this spreadsheet with the service-account email as Editor. Configure GOOGLE_APPLICATION_CREDENTIALS pointing outside the repository.
2. Run `python -m pipeline.publish_sheets --spreadsheet-id YOUR_ID`. It uploads the single reports/kpis.json aggregate snapshot using one atomic batch, clears stale rows in these dedicated tabs and extends native chart ranges. It never uploads customer requests. Schedule publishing after a successful pipeline run; .github/workflows/weekly-report.yml provides a Monday 05:00 UTC job once repository secrets are configured.
3. In Looker Studio connect each tab as a data source. Use KPIs as a metric/value table (cast value to numeric), supplier reliability and lead time as bar charts, Trends as monthly OTD line. Keep 0–100 values as numbers with a % suffix, not a percent type that multiplies by 100. Add supplier/month filters to the relevant charts; KPIs are a snapshot and do not respond to those chart filters.
4. Label the report Synthetic data and include the extraction date. Configure viewer access and review data credential sharing before distributing its URL.

No credentials or fabricated native dashboard files are bundled. The verified native spreadsheet ID and manager dashboard link are included in configuration.
