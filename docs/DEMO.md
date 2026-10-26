# Three-minute demonstration script

A recording is not bundled: browser execution and loopback binding are restricted in the build environment.

0:00 Start the portal; sign in as manager. Explain fictional data and the report date.
0:20 Show OTD, OTIF, backlog and stockouts; compare monthly delivery trend and team workload.
0:45 Open the attention queue, filter Critical requests and update a delivery. Use Record delivery with today's actual date, a valid quantity and a unique reference. Show partial completion and the stock movement.
1:15 Sign out; sign in as customer. Submit a new request for Northline and export the scoped CSV. Show that other customers are absent.
1:45 Sign in as supplier; demonstrate assigned-part requests and expected-date update.
2:05 Run pipeline.run and open weekly_report.xlsx and weekly_report.pdf. Inspect quality.json and rejected_orders.csv.
2:35 Open analytics.json, explaining that the baseline wins on randomized data. Show BPMN preview.
2:50 Explain the Power BI/Looker/VBA handoffs and pending account-specific setup.

Record with your desktop screen recorder at 1280×800. Do not show configured credentials or service-account files.

An automated browser walkthrough is provided in scripts/record_demo.mjs; see MAINTENANCE.md for setup. It generates a real WebM when run in an environment permitting browsers and loopback sockets.
