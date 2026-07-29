# KPI definitions

The default reporting population is all recorded activity through the snapshot date, approximately six months in the demo. Filters on the portal request table do not change overview KPIs. Null means no eligible observations. Rates in Python are percentages (0–100); DAX ratios are fractions formatted as percentages.

| Indicator | Calculation | Operational use |
|---|---|---|
| OTD | Delivered orders with actual date ≤ promise / delivered orders | Delivery commitment adherence |
| OTIF | Delivered on time AND delivered quantity = requested quantity / delivered orders | Complete fulfillment of promise |
| Processing time | Mean days from submission to first recorded processing date | Detect internal handling delays |
| Supplier lead time | Mean goods receipt date − PO issue date, received POs only | Replenishment planning |
| Backlog | Requests not Delivered | Outstanding workload |
| Stockout rate | Parts with current stock = 0 / catalog parts | Catalog availability exposure; not demand-based fill rate |
| Supplier reliability | Received POs received by promised date / received POs | Supplier commitment adherence |
| Team workload | Open request count grouped by current responsible team | Staffing and handoff bottlenecks |
| Resolution time | Mean actual delivery date − request creation date | Customer wait time |
| Inventory turnover | Delivered quantity × part cost / mean opening and current inventory value | Period stock utilization; not annualized |

Historical seeded Delivered requests may include partial final quantities so OTIF reflects the source snapshot. New portal deliveries are individual shipment events: partial quantities remain Dispatched, count in backlog, and close only once the total requested quantity is delivered. OTD and resolution use the final delivery date. Turnover includes dated partial shipments in addition to completed requests. The stock ledger begins when the new workflows are activated; pre-existing seeded stock and deliveries are a historical baseline, not replayed movements.

Each new delivery deducts stock and each PO receipt adds stock in the same transaction as its inventory movement. Manual adjustments require a reason and cannot make stock negative. Historical inventory snapshots are still unavailable; opening/current inventory approximates average inventory value. Purchase orders are received in full; partial supplier receipts remain outside this version. Expected dates can be revised while an order is open; adherence is against the current promise, not the first contractual promise. Closed promises are immutable.
