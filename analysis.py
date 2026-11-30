"""Business calculations for occupancy, stock, and data freshness."""
import pandas as pd

def build_occupancy(shelters, occupancy):
    if occupancy.empty:
        latest = pd.DataFrame(columns=["shelter_id", "occupied", "updated_at", "over_capacity"])
    else:
        latest = (occupancy.sort_values("updated_at")
                  .drop_duplicates("shelter_id", keep="last")
                  [["shelter_id", "occupied", "updated_at", "over_capacity"]])
    result = shelters.merge(latest, on="shelter_id", how="left")
    result["occupied"] = result["occupied"].fillna(0)
    result["available_beds"] = result["capacity"] - result["occupied"]
    result["occupancy_percent"] = (result["occupied"] / result["capacity"] * 100).round(1)
    result["over_capacity"] = result["over_capacity"].fillna(False)
    return result

def build_inventory(deliveries, distributions):
    keys = ["shelter_id", "item"]
    if deliveries.empty:
        received = pd.DataFrame(columns=keys + ["received"])
    else:
        received = deliveries.groupby(keys, as_index=False)["quantity"].sum().rename(columns={"quantity":"received"})
    if distributions.empty:
        distributed = pd.DataFrame(columns=keys + ["distributed"])
    else:
        distributed = distributions.groupby(keys, as_index=False)["quantity"].sum().rename(columns={"quantity":"distributed"})
    stock = received.merge(distributed, on=keys, how="outer").fillna({"received":0, "distributed":0})
    stock["available_stock"] = stock["received"] - stock["distributed"]
    stock["negative_stock"] = stock["available_stock"] < 0
    return stock.sort_values(keys).reset_index(drop=True)

def add_alerts(occupancy_summary, inventory, stale_hours=24, low_stock_threshold=100, now=None):
    now = pd.Timestamp.now() if now is None else pd.Timestamp(now)
    occ = occupancy_summary.copy()
    occ["hours_since_update"] = (now - pd.to_datetime(occ["updated_at"])).dt.total_seconds() / 3600
    occ["stale_update"] = occ["updated_at"].isna() | (occ["hours_since_update"] > stale_hours)
    inv = inventory.copy()
    inv["low_stock"] = inv["available_stock"] < low_stock_threshold
    return occ, inv
