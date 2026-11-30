# Emergency Shelter Capacity and Supply Monitoring System

A complete academic demonstration project built with Python, Pandas, Streamlit, Plotly and SQLite. It uses synthetic data and is not intended to replace verified emergency-response systems.

## Features
- Shelter capacity and latest occupancy monitoring
- Available-bed and occupancy percentage calculations
- Supply receipt/distribution reconciliation
- Low-stock and negative-stock alerts
- Stale occupancy update detection
- Duplicate request ID cleanup and possible duplicate request flags
- CSV downloads and supporting record inspection
- SQLite persistence of cleaned records and calculated summaries
- Optional upload of a complete set of replacement CSV files

## Requirements
- Python 3.9 or newer
- VS Code
- Internet connection only for initial package installation

## Run in VS Code

1. Extract the ZIP file.
2. Open the `Emergency_Shelter_Monitoring` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:

   Windows:
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   ```

   macOS/Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

5. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

6. Start the app:
   ```bash
   streamlit run app.py
   ```

7. Streamlit will show a local address, normally `http://localhost:8501`. Open it in your browser.

## Deploy to Streamlit Community Cloud

1. Push this project folder to a GitHub repository. Keep `.venv`, Python cache files and the generated SQLite database out of Git; `.gitignore` is provided.
2. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub and authorize access to the repository.
3. Create a new app and select the repository, branch, and `app.py` as the app file.
4. Deploy. The app installs dependencies from `requirements.txt`; share the generated app URL.

The app uses synthetic sample records by default. Uploaded replacement CSVs are session inputs, and the SQLite database on the hosted instance should be treated as temporary rather than durable storage. Do not upload sensitive operational records or secrets to a public repository or demo deployment.

## Folder structure

```text
Emergency_Shelter_Monitoring/
├── app.py
├── analysis.py
├── data_cleaning.py
├── database.py
├── requirements.txt
├── README.md
├── data/
│   ├── shelters.csv
│   ├── occupancy.csv
│   ├── deliveries.csv
│   ├── distributions.csv
│   └── requests.csv
├── database/
└── reports/
```

The SQLite database file `database/shelter_monitoring.db` is created automatically when the app runs.

## Dataset columns

- shelters: shelter_id, name, location, capacity, status
- occupancy: record_id, shelter_id, occupied, updated_at
- deliveries: delivery_id, shelter_id, item, quantity, received_at
- distributions: distribution_id, shelter_id, item, quantity, distributed_at
- requests: request_id, shelter_id, item, quantity, request_date

## Calculation definitions

- Available beds = capacity − latest recorded occupancy
- Occupancy percentage = latest occupancy ÷ capacity × 100
- Available stock = sum of valid receipts − sum of valid distributions
- Low stock = available stock below the dashboard threshold
- Stale update = latest occupancy timestamp older than the selected number of hours
- Possible duplicate request = same shelter, item, quantity and date but a different request ID

## Important data handling notes

- Duplicate transaction IDs are removed from movement totals.
- Duplicate request IDs are counted once.
- Similar requests with different IDs are flagged for manual review, not automatically deleted.
- A negative stock balance is shown as a data-reconciliation warning.
- The app uses the latest occupancy record per shelter.
- This demo does not infer unrecorded movements or prove that physical stock matches the ledger.

## Expected interpretation for the included synthetic dataset

The sample intentionally includes a repeated delivery transaction ID, a repeated request ID, a possible duplicate request, and an old occupancy update. These demonstrate the cleaning and alert features. Actual dashboard counts depend on the time at which the application is run and the chosen thresholds.
