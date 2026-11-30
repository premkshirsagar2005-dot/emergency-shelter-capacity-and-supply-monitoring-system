import streamlit as st
import pandas as pd
import plotly.express as px
from data_cleaning import load_and_clean
from analysis import build_occupancy, build_inventory, add_alerts
from database import save_tables, DB_PATH

st.set_page_config(page_title="Emergency Shelter Monitor", page_icon="🏠", layout="wide")

st.markdown("""
<style>
.main {background-color: #f7f9fc;}
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {background: white; border: 1px solid #e6ebf2; padding: 16px; border-radius: 12px;}
div[data-testid="stTabs"] button {font-weight: 600;}
</style>
""", unsafe_allow_html=True)

st.title("🏠 Emergency Shelter Capacity & Supply Monitoring")
st.caption("Disaster-response operations dashboard | Synthetic demonstration data")

with st.sidebar:
    st.header("⚙️ Dashboard settings")
    low_threshold = st.number_input("Low-stock threshold (units)", min_value=0, value=100, step=10)
    stale_hours = st.number_input("Stale update after (hours)", min_value=1, value=24, step=1)
    st.divider()
    st.subheader("Optional CSV uploads")
    st.caption("Upload a complete replacement set. Leave all blank to use the included synthetic data.")
    uploads = {}
    for key in ["shelters", "occupancy", "deliveries", "distributions", "requests"]:
        uploads[key] = st.file_uploader(f"{key}.csv", type=["csv"], key=f"upload_{key}")
    use_uploads = any(v is not None for v in uploads.values())
    if use_uploads and not all(v is not None for v in uploads.values()):
        st.warning("Please upload all five CSV files together, or clear the uploads.")

if use_uploads and not all(v is not None for v in uploads.values()):
    st.stop()

try:
    data = load_and_clean(uploads if use_uploads else None)
except Exception as exc:
    st.error(f"Could not load the datasets: {exc}")
    st.stop()

occupancy_summary = build_occupancy(data["shelters"], data["occupancy"])
inventory = build_inventory(data["deliveries"], data["distributions"])
occ_alerts, stock_alerts = add_alerts(
    occupancy_summary, inventory,
    stale_hours=stale_hours, low_stock_threshold=low_threshold
)

# Persist both source-cleaned records and computed summaries.
db_tables = {k: data[k] for k in ["shelters", "occupancy", "deliveries", "distributions", "requests"]}
db_tables.update({"occupancy_summary": occ_alerts, "inventory": stock_alerts})
save_tables(db_tables)

total_capacity = int(data["shelters"]["capacity"].sum())
total_occupied = int(occupancy_summary["occupied"].sum())
available_beds = int(occupancy_summary["available_beds"].clip(lower=0).sum())
occupancy_rate = (total_occupied / total_capacity * 100) if total_capacity else 0
low_count = int(stock_alerts["low_stock"].sum())
stale_count = int(occ_alerts["stale_update"].sum())
duplicate_requests = int(data["requests"]["possible_duplicate"].sum())
duplicate_request_rows = data["raw_counts"]["requests"] - len(data["requests"])

m1, m2, m3, m4 = st.columns(4)
m1.metric("Active shelters", f"{len(data['shelters']):,}")
m2.metric("People accommodated", f"{total_occupied:,}")
m3.metric("Available beds", f"{available_beds:,}")
m4.metric("Overall occupancy", f"{occupancy_rate:.1f}%")

st.info("Demonstration only: this project uses synthetic sample records. Verify all information before any real-world operational decision.")

tabs = st.tabs(["📊 Overview", "🏘️ Shelters", "📦 Inventory", "📝 Requests", "🧹 Data quality & records"])

with tabs[0]:
    st.subheader("Operational overview")
    received_units = int(data["deliveries"]["quantity"].sum())
    distributed_units = int(data["distributions"]["quantity"].sum())
    net_units = received_units - distributed_units
    occupancy_status = (
        "Shelters are at or above 90% occupancy, so remaining capacity is limited."
        if occupancy_rate >= 90 else
        "Shelters are at 75-90% occupancy; monitor capacity as arrivals change."
        if occupancy_rate >= 75 else
        "Shelters have overall capacity headroom based on the latest recorded occupancy."
    )
    st.info(
        f"{occupancy_status} Latest records show {total_occupied:,} of "
        f"{total_capacity:,} places occupied ({occupancy_rate:.1f}%), with "
        f"{available_beds:,} non-negative beds available. Recorded supply movements "
        f"net {net_units:,} units ({received_units:,} received and "
        f"{distributed_units:,} distributed); {low_count} shelter/item lines are "
        f"below the low-stock threshold, and {stale_count} occupancy updates are stale."
    )
    left, right = st.columns(2)
    with left:
        fig = px.bar(occupancy_summary, x="name", y=["capacity", "occupied"],
                     barmode="group", title="Shelter capacity vs current occupancy",
                     labels={"value":"People", "name":"Measure", "name":"Shelter"})
        st.plotly_chart(fig, use_container_width=True)
    with right:
        if stock_alerts.empty:
            st.info("No inventory movements are available.")
        else:
            fig2 = px.bar(stock_alerts, x="item", y="available_stock", color="shelter_id",
                          barmode="group", title="Estimated available stock by item and shelter",
                          labels={"available_stock":"Units remaining", "item":"Supply item"})
            st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Attention required")
    a, b, c = st.columns(3)
    a.metric("Low-stock lines", low_count)
    b.metric("Stale occupancy records", stale_count)
    c.metric("Possible duplicate requests", duplicate_requests)
    alerts = []
    for _, r in stock_alerts[stock_alerts["low_stock"]].iterrows():
        alerts.append({"Alert":"LOW STOCK", "Shelter":r["shelter_id"], "Detail":f'{r["item"]}: {r["available_stock"]:.0f} units remaining'})
    for _, r in occ_alerts[occ_alerts["stale_update"]].iterrows():
        alerts.append({"Alert":"STALE UPDATE", "Shelter":r["shelter_id"], "Detail":"Occupancy update is missing or older than the selected limit"})
    for _, r in stock_alerts[stock_alerts["negative_stock"]].iterrows():
        alerts.append({"Alert":"NEGATIVE BALANCE", "Shelter":r["shelter_id"], "Detail":f'{r["item"]}: recorded distributions exceed receipts'})
    if alerts:
        st.dataframe(pd.DataFrame(alerts), use_container_width=True, hide_index=True)
    else:
        st.success("No alerts under the current thresholds.")

    st.subheader("Supply movement summary")
    movement = pd.DataFrame([
        {"Movement":"Received", "Units":int(data["deliveries"]["quantity"].sum())},
        {"Movement":"Distributed", "Units":int(data["distributions"]["quantity"].sum())},
        {"Movement":"Estimated balance", "Units":int(data["deliveries"]["quantity"].sum()-data["distributions"]["quantity"].sum())},
    ])
    st.dataframe(movement, use_container_width=True, hide_index=True)

with tabs[1]:
    st.subheader("Shelter capacity and occupancy")
    selected = st.multiselect("Filter by location", sorted(data["shelters"]["location"].dropna().unique()))
    view = occ_alerts.copy()
    if selected:
        view = view[view["location"].isin(selected)]
    st.dataframe(view[["shelter_id","name","location","capacity","occupied","available_beds",
                       "occupancy_percent","updated_at","stale_update","over_capacity"]],
                 use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download shelter summary CSV",
                       view.to_csv(index=False).encode("utf-8"),
                       "shelter_summary.csv", "text/csv")

with tabs[2]:
    st.subheader("Inventory reconciliation")
    if not stock_alerts.empty:
        shelter_filter = st.selectbox("Choose shelter", ["All"] + sorted(stock_alerts["shelter_id"].unique().tolist()))
        item_filter = st.selectbox("Choose supply item", ["All"] + sorted(stock_alerts["item"].unique().tolist()))
        view = stock_alerts.copy()
        if shelter_filter != "All":
            view = view[view["shelter_id"] == shelter_filter]
        if item_filter != "All":
            view = view[view["item"] == item_filter]
        st.dataframe(view, use_container_width=True, hide_index=True)
        st.download_button("⬇️ Download inventory CSV",
                           view.to_csv(index=False).encode("utf-8"),
                           "inventory_reconciliation.csv", "text/csv")
    else:
        st.info("No supply records available.")
    st.caption("Available stock = total recorded receipts − total recorded distributions. This is an estimate based on the supplied movement records.")

with tabs[3]:
    st.subheader("Supply requests")
    requests = data["requests"].copy()
    requests["request_date"] = pd.to_datetime(requests["request_date"]).dt.date
    st.metric("Unique request IDs", requests["request_id"].nunique())
    st.metric("Possible duplicate requests flagged", int(requests["possible_duplicate"].sum()))
    st.dataframe(requests, use_container_width=True, hide_index=True)
    st.caption("Same shelter + item + quantity + date with a different request ID is flagged as a possible duplicate for human review.")

with tabs[4]:
    st.subheader("Data quality checks")
    if data["issues"]:
        for issue in data["issues"]:
            st.warning(issue)
    else:
        st.success("No cleaning issues were detected.")
    st.write("Input row counts")
    st.dataframe(pd.DataFrame([{"Dataset":k.title(), "Rows loaded":v} for k,v in data["raw_counts"].items()]),
                 use_container_width=True, hide_index=True)
    st.write("Cleaned record counts")
    st.dataframe(pd.DataFrame([{"Dataset":k.title(), "Clean rows":len(data[k])}
                               for k in ["shelters","occupancy","deliveries","distributions","requests"]]),
                 use_container_width=True, hide_index=True)
    st.write("Latest occupancy source records")
    st.dataframe(data["occupancy"].sort_values("updated_at", ascending=False),
                 use_container_width=True, hide_index=True)
    st.write("Delivery transactions")
    st.dataframe(data["deliveries"], use_container_width=True, hide_index=True)
    st.write("Distribution transactions")
    st.dataframe(data["distributions"], use_container_width=True, hide_index=True)
    st.write("SQLite database")
    st.code(str(DB_PATH))
    st.success("Cleaned records and calculated summaries have been saved to SQLite.")

st.divider()
st.caption("Emergency Shelter Monitoring System | Academic project | Synthetic data | Built with Python, Pandas, Streamlit, Plotly and SQLite")
