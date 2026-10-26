# User guide

Start the portal using README instructions. The startup terminal prints a random demo password unless DEMO_PASSWORD is set. Sign in with one of three demo accounts; all use that configured password.

- Manager: overview, all requests, full inventory, supplier summaries, request submission, delivery updates and CSV export.
- Customer: Northline Manufacturing (customer 1) requests, catalog, new requests and scoped export. Cannot see other customers' requests or operational KPIs.
- Supplier: Kern Components (supplier 1) requests and catalog, scoped export, expected delivery updates. Cannot change fulfillment stage or access full operational KPIs.

Use Customer requests to search by number, customer or part and filter status/priority. New request requires a part, positive quantity, priority and a delivery date today or later. Managers can choose a customer; customers can only submit for themselves. Updates validate chronology and quantities. Managers use Record delivery to enter each delivered quantity, date and unique reference. This deducts stock. Partial deliveries remain Dispatched and visible in backlog; the final shipment closes the request. The Update form changes the stage or expected date without changing stock. History lists shipment events recorded after ledger activation. The attention queue includes overdue open requests and all critical open requests, with the earliest ten displayed. All requests remain available in the request view.

Exports respect account scope. Inventory reflects receipts, shipments and manual adjustments. Stock movements lists the dated ledger with a source and reason. KPI definitions and limitations are in KPIS.md. A session lasts eight hours; restarting the app signs everyone out.

## Excel

Run the pipeline and open reports/weekly_report.xlsx. It has KPIs, Orders, Parts, Suppliers, Purchase orders, Shipments and Movements sheets and can be used without macros. To use automation, save a copy as .xlsm in desktop Excel, open the VBA editor and import excel/Automation.bas. ImportOperationalData loads orders.csv and highlights overdue/critical rows. RefreshKPIs loads newly calculated kpis.csv. WeeklyReport imports both without prompts from the workbook folder (or an explicit folder argument) and exports the KPI sheet as a dated PDF. These macros are supplied as source and have not been executed in desktop Excel. The Python pipeline produces a PDF independently. Macros do not launch Python; schedule the pipeline before refreshing Excel.

## Purchase orders and stock movements

Managers create purchase orders by selecting the part, quantity, total procurement cost and expected receipt date. The supplier is derived from the part catalog. Managers and the assigned supplier can edit an unreceived PO promise. Only managers can Receive goods; this receives the full PO once and increases stock. Duplicate receipts are rejected. Customers have no procurement access.

Managers can adjust stock by a positive or negative quantity with a reason. Stock cannot become negative. Receipts, adjustments and customer deliveries are committed transactionally. Shipment references are unique, so retrying the same reference cannot deduct stock twice. Excess quantities and delivery dates before request creation or after today are rejected.

Reports & dashboards offers managers the latest pipeline-generated PDF and XLSX, with generation timestamps. Customers and suppliers use their scoped CSV export. Dashboard links appear only for configured roles; the destination service must enforce its own permissions.

For automated native Excel creation and verification, run `powershell -File excel/Build-And-Validate.ps1` on a Windows machine with Microsoft Excel. The script refuses to overwrite an existing .xlsm, imports the VBA module, runs WeeklyReport, compares imported row counts and KPI values, verifies an embedded VBA project and writes excel-validation.json only after success. It does not change Excel security settings.
