# Project: Supply Chain Performance & Spare Parts Management Portal

## Objective

Build an end-to-end data analytics and operational monitoring platform for an industrial supply chain department responsible for managing customer requests, spare parts, suppliers, inventory and deliveries.

The platform should help operational managers identify bottlenecks, monitor performance, prioritize requests and improve communication between stakeholders.

## 1. Data and business processes

Generate a realistic synthetic industrial dataset containing:

- Customer requests and purchase orders.
- Spare parts and inventory levels.
- Suppliers and customers.
- Expected and actual delivery dates.
- Order processing stages.
- Request priorities and statuses.
- Procurement costs and lead times.

Design a relational PostgreSQL database and create a BPMN diagram mapping the complete supply chain workflow, from customer request to final delivery.

## 2. Data engineering and automation

Use Python, Pandas and SQL to:

- Clean, transform and validate operational data.
- Identify missing, duplicated and inconsistent records.
- Automate data ingestion and transformation.
- Calculate business performance indicators.
- Generate periodic operational reports.

## 3. Supply chain KPIs

Implement and document the following indicators:

- On-Time Delivery (OTD).
- On-Time In-Full (OTIF).
- Average order processing time.
- Supplier lead time.
- Order backlog.
- Stockout rate.
- Supplier reliability.
- Workload by operational team.
- Customer request resolution time.
- Inventory turnover.

Define the calculation method and business significance of each KPI.

## 4. Power BI dashboards

Create an interactive Power BI dashboard containing:

- Executive performance overview.
- Supplier performance analysis.
- Inventory monitoring.
- Customer request tracking.
- Operational workload analysis.
- Bottleneck identification.
- Historical performance trends.

Use Power Query for data transformation and DAX for KPI calculations.

Include interactive filters, drill-down capabilities and conditional formatting.

## 5. Google Workspace and Looker Studio

Create a complementary reporting dashboard using Google Sheets and Looker Studio.

Automate the publication of aggregated operational data from the Python pipeline to Google Sheets.

The dashboard should provide a simplified performance overview for external stakeholders.

## 6. Excel and VBA automation

Develop an Excel reporting workbook with VBA macros that:

- Import operational data.
- Refresh KPI tables.
- Highlight delayed and critical orders.
- Automatically generate weekly performance reports.
- Export reports as PDF files.

## 7. Operational communication portal

Develop a lightweight web portal using Python/FastAPI or Java/Spring Boot, HTML, CSS and JavaScript.

The portal should allow stakeholders to:

- Submit customer requests.
- Track request status.
- Update delivery information.
- Identify critical orders.
- Access performance dashboards or authorized dashboard links.
- Export operational reports.

Implement basic role-based access for customers, suppliers and operational managers.

## 8. Advanced analytics

Use machine learning as a complementary feature, not the central objective:

- Predict the risk of late deliveries.
- Detect abnormal supplier lead times.
- Identify high-risk customer requests.

Compare predictive results against simple statistical baselines.

## 9. Project management

Organize the project using:

- Business requirements documentation.
- User stories.
- Kanban board.
- Project milestones.
- Acceptance criteria.
- Functional and integration tests.

## 10. Final deliverables

- GitHub repository.
- PostgreSQL database schema.
- Synthetic dataset.
- BPMN process diagram.
- Automated Python ETL pipeline.
- Power BI dashboard and DAX measures.
- Looker Studio dashboard.
- Excel/VBA reporting workbook.
- Operational web portal.
- User guide.
- Technical maintenance guide.
- Short demonstration video.

## Implementation constraints

Keep the project realistic, modular and achievable. Prioritize functional business features over unnecessary architectural complexity.

Use synthetic industrial data without claiming any affiliation with Airbus.

Build a functional minimum viable product before implementing advanced analytics. Every component must address a concrete supply chain business requirement.
