# Project Report: Emergency Shelter Capacity and Supply Monitoring System

## 1. Introduction
This project demonstrates how a disaster-response organization can monitor emergency shelter occupancy and essential supply movements using a small synthetic dataset.

## 2. Objectives
- Compare current shelter occupancy with capacity.
- Reconcile supply receipts and distributions.
- Estimate stock remaining from recorded movements.
- Detect duplicate requests and transaction IDs.
- Flag low-stock and stale-update records.
- Present results in an interactive dashboard.

## 3. Tools and Technologies
Python, Pandas, Streamlit, Plotly, SQLite, CSV and Visual Studio Code.

## 4. Data Sources
Five synthetic CSV files are included: shelters, occupancy, deliveries, distributions and requests. No real personal or operational data is used.

## 5. Methodology
The CSV files are loaded and validated. Numeric and date columns are converted to appropriate types. Invalid rows and duplicate transaction IDs are excluded from calculations. The latest occupancy record is selected for each shelter. Stock is calculated as total receipts less total distributions. The cleaned records and calculated summaries are stored in SQLite.

## 6. Summary Measures
1. Overall occupancy percentage = total latest occupancy / total shelter capacity × 100.
2. Available beds = shelter capacity − latest occupancy.
3. Available stock by shelter and item = recorded receipts − recorded distributions.
4. Low-stock lines = stock balances below the selected threshold.
5. Stale updates = latest occupancy timestamps older than the selected freshness limit.
6. Possible duplicate requests = same shelter, item, quantity and date with different request IDs.

## 7. Interpretation
The dashboard helps identify shelters with limited remaining capacity, supplies below the configured threshold, and records requiring verification. Duplicate request flags reduce the risk of overstating demand. Stock values are estimates from recorded movements and should be checked against physical counts.

## 8. Limitations
The dataset is synthetic. The application does not connect to live field devices, verify physical stock, optimize delivery routes or authenticate operational users. It should be treated as an academic prototype.

## 9. Conclusion
The prototype combines data cleaning, reconciliation, database storage and visualization in one application. It provides a practical foundation for monitoring shelter capacity and supply records.
