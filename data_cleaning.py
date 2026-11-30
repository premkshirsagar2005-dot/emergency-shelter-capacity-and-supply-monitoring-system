"""Load, validate, and clean the synthetic shelter monitoring CSV files."""
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"

REQUIRED = {
    "shelters": ["shelter_id", "name", "location", "capacity", "status"],
    "occupancy": ["record_id", "shelter_id", "occupied", "updated_at"],
    "deliveries": ["delivery_id", "shelter_id", "item", "quantity", "received_at"],
    "distributions": ["distribution_id", "shelter_id", "item", "quantity", "distributed_at"],
    "requests": ["request_id", "shelter_id", "item", "quantity", "request_date"],
}

def _read(name, upload=None):
    if upload is not None:
        upload.seek(0)
        return pd.read_csv(upload)
    return pd.read_csv(DATA_DIR / f"{name}.csv")

def load_and_clean(uploaded=None):
    uploaded = uploaded or {}
    raw = {name: _read(name, uploaded.get(name)) for name in REQUIRED}
    issues = []

    for name, required in REQUIRED.items():
        missing = [c for c in required if c not in raw[name].columns]
        if missing:
            raise ValueError(f"{name}.csv is missing required columns: {', '.join(missing)}")

    shelters = raw["shelters"].copy()
    for c in ["shelter_id", "name", "location", "status"]:
        shelters[c] = shelters[c].astype("string").str.strip()
    shelters["capacity"] = pd.to_numeric(shelters["capacity"], errors="coerce")
    shelters = shelters.dropna(subset=["shelter_id", "capacity"])
    shelters = shelters[shelters["capacity"] > 0]
    shelters = shelters.drop_duplicates("shelter_id", keep="last")

    valid_ids = set(shelters["shelter_id"].dropna())

    occupancy = raw["occupancy"].copy()
    occupancy["occupied"] = pd.to_numeric(occupancy["occupied"], errors="coerce")
    occupancy["updated_at"] = pd.to_datetime(occupancy["updated_at"], errors="coerce")
    occupancy = occupancy.dropna(subset=["record_id", "shelter_id", "occupied", "updated_at"])
    occupancy = occupancy[occupancy["shelter_id"].isin(valid_ids)]
    occupancy = occupancy[occupancy["occupied"] >= 0]
    occupancy = occupancy.drop_duplicates("record_id", keep="last")
    capacity_map = shelters.set_index("shelter_id")["capacity"].to_dict()
    occupancy["capacity"] = occupancy["shelter_id"].map(capacity_map)
    occupancy["over_capacity"] = occupancy["occupied"] > occupancy["capacity"]
    if occupancy["over_capacity"].any():
        issues.append(f"{int(occupancy['over_capacity'].sum())} occupancy row(s) exceed shelter capacity; flagged for review.")

    def clean_movement(name, id_col, date_col):
        df = raw[name].copy()
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df["item"] = df["item"].astype("string").str.strip()
        df = df.dropna(subset=[id_col, "shelter_id", "item", "quantity", date_col])
        df = df[df["shelter_id"].isin(valid_ids)]
        df = df[(df["quantity"] > 0) & (df["item"] != "")]
        before = len(df)
        df = df.drop_duplicates(id_col, keep="last")
        if before > len(df):
            issues.append(f"{before-len(df)} duplicate {name} transaction ID(s) removed from calculations.")
        return df

    deliveries = clean_movement("deliveries", "delivery_id", "received_at")
    distributions = clean_movement("distributions", "distribution_id", "distributed_at")

    requests = raw["requests"].copy()
    requests["quantity"] = pd.to_numeric(requests["quantity"], errors="coerce")
    requests["request_date"] = pd.to_datetime(requests["request_date"], errors="coerce")
    requests["item"] = requests["item"].astype("string").str.strip()
    requests = requests.dropna(subset=["request_id", "shelter_id", "item", "quantity", "request_date"])
    requests = requests[requests["shelter_id"].isin(valid_ids)]
    requests = requests[(requests["quantity"] > 0) & (requests["item"] != "")]
    duplicate_id_mask = requests.duplicated("request_id", keep="first")
    duplicate_ids = int(duplicate_id_mask.sum())
    requests = requests.drop_duplicates("request_id", keep="first")
    # A same-day request with same shelter/item/quantity but a different ID is a possible duplicate.
    requests["possible_duplicate"] = requests.duplicated(
        ["shelter_id", "item", "quantity", "request_date"], keep="first"
    )
    if duplicate_ids:
        issues.append(f"{duplicate_ids} duplicate request row(s) with an existing request ID removed.")
    possible = int(requests["possible_duplicate"].sum())
    if possible:
        issues.append(f"{possible} possible duplicate request(s) flagged for manual review (not silently deleted).")

    return {
        "shelters": shelters, "occupancy": occupancy,
        "deliveries": deliveries, "distributions": distributions,
        "requests": requests, "issues": issues,
        "raw_counts": {k: len(v) for k, v in raw.items()},
    }