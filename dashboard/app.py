import pandas as pd
import streamlit as st
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
st.set_page_config(page_title="Zippto Night Delivery Analysis", page_icon="📊", layout="wide")
st.title("Zippto Night Delivery Analysis")
st.caption("Performance, city economics, customer repeat behaviour and free-delivery experiment")

# Load notebook-generated datasets
@st.cache_data
def load_data():
    data = pd.read_csv(BASE_DIR / "dashboard_data.csv")
    customers = pd.read_csv(BASE_DIR / "customer_data.csv")
    effects = pd.read_csv(BASE_DIR / "experiment_effects.csv")
    weekly = pd.read_csv(BASE_DIR / "experiment_weekly.csv")
    return data, customers, effects, weekly

try:
    data, customers, effects, weekly = load_data()
except Exception as exc:
    st.error(f"Could not load the dashboard CSV files: {exc}")
    st.stop()

required = {
    "week", "city", "store_id", "hour", "hour_band",
    "experiment_group", "orders", "gmv", "net_gmv",
    "net_revenue", "rider_cost", "store_cost",
    "on_time_orders", "margin", "refund_amount",
    "refunded_orders"
}
missing = required - set(data.columns)
if missing:
    st.error(f"dashboard_data.csv is missing required columns: {', '.join(sorted(missing))}")
    st.stop()

# Sidebar filters
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(data.city.dropna().unique()), default=sorted(data.city.dropna().unique()))
groups = st.sidebar.multiselect("Experiment group", sorted(data.experiment_group.dropna().unique()), default=sorted(data.experiment_group.dropna().unique()))
week_min, week_max = int(data.week.min()), int(data.week.max())
weeks = st.sidebar.slider("Week", week_min, week_max, (max(week_min, 9), week_max))
bands = st.sidebar.multiselect("Hour band", ["Night", "Day"], default=["Night", "Day"])

filtered = data[
    data.city.isin(cities)
    & data.experiment_group.isin(groups)
    & data.week.between(weeks[0], weeks[1])
    & data.hour_band.isin(bands)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Change your filters.")
    st.stop()

# Helper functions
def safe_divide(numerator, denominator):
    return numerator / denominator if denominator else 0

def metrics_for(frame):
    orders = frame.orders.sum()
    return {
        "Orders": orders,
        "Net GMV": frame.net_gmv.sum(),
        "AOV": safe_divide(frame.gmv.sum(), orders),
        "Margin / order": safe_divide(frame.margin.sum(), orders),
        "On-time %": safe_divide(frame.on_time_orders.sum(), orders) * 100,
        "Net revenue (cost-sheet formula)": frame.net_revenue.sum(),
    }

# Main tabs
t_overview, t_city, t_customers, t_experiment = st.tabs([
    "Overall performance", "City analysis", "Customer behaviour", "Free-delivery experiment"
])

with t_overview:
    st.subheader("Performance overview")
    m = metrics_for(filtered)
    c1, c2, c3 = st.columns(3)
    c1.metric("Delivered orders", f"{m['Orders']:,.0f}")
    st.subheader("Refund analysis")

    total_refunds = filtered["refunded_orders"].sum()
    total_orders = filtered["orders"].sum()
    refund_amount = filtered["refund_amount"].sum()

    refund_rate = safe_divide(total_refunds, total_orders) * 100

    r1, r2, r3 = st.columns(3)
    r1.metric("Refunded orders", f"{total_refunds:,.0f}")
    r2.metric("Refund amount (₹)", f"{refund_amount:,.2f}")
    r3.metric("Refund rate", f"{refund_rate:.2f}%")

    st.subheader("Refund breakdown by day and night")

    refund_breakdown = filtered.groupby("hour_band").agg(
        orders=("orders", "sum"),
        refunded_orders=("refunded_orders", "sum"),
        refund_amount=("refund_amount", "sum")
    )

    refund_breakdown["Refund rate (%)"] = (
        refund_breakdown["refunded_orders"]
        / refund_breakdown["orders"] * 100
    )

    st.dataframe(refund_breakdown.round(2), use_container_width=True)
    c2.metric("Net GMV (₹)", f"{m['Net GMV']:,.0f}")
    c3.metric("Average order value (₹)", f"{m['AOV']:,.2f}")
    c4, c5, c6 = st.columns(3)
    c4.metric("Contribution margin / order (₹)", f"{m['Margin / order']:,.2f}")
    c5.metric("On-time delivery", f"{m['On-time %']:.1f}%")
    c6.metric("Net revenue (₹)", f"{m['Net revenue (cost-sheet formula)']:,.0f}")

    st.subheader("Night versus day")
    nd = filtered.groupby("hour_band").agg(
        orders=("orders", "sum"), gmv=("gmv", "sum"), net_gmv=("net_gmv", "sum"),
        margin=("margin", "sum"), on_time_orders=("on_time_orders", "sum")
    )
    nd["AOV (₹)"] = nd.gmv / nd.orders
    nd["Margin / order (₹)"] = nd.margin / nd.orders
    nd["On-time %"] = nd.on_time_orders / nd.orders * 100
    st.dataframe(nd[["orders", "net_gmv", "AOV (₹)", "Margin / order (₹)", "On-time %"]].round(2), use_container_width=True)
    if {"Night", "Day"}.issubset(set(nd.index)):
        st.bar_chart(nd[["Margin / order (₹)", "On-time %"]])

    st.subheader("Orders by hour")
    st.bar_chart(filtered.groupby("hour")["orders"].sum().sort_index())

    st.subheader("Weekly performance")
    wk = filtered.groupby("week").agg(orders=("orders", "sum"), net_gmv=("net_gmv", "sum"), margin=("margin", "sum"))
    wk["Margin / order (₹)"] = wk.margin / wk.orders
    st.line_chart(wk[["orders", "net_gmv", "Margin / order (₹)"]])

    st.subheader("Detailed breakdown")
    split = st.selectbox("Group results by", ["city", "store_id", "week", "hour_band", "hour", "experiment_group"], key="overview_split")
    detail = filtered.groupby(split).agg(orders=("orders", "sum"), net_gmv=("net_gmv", "sum"), margin=("margin", "sum"), on_time_orders=("on_time_orders", "sum"))
    detail["Margin / order (₹)"] = detail.margin / detail.orders
    detail["On-time %"] = detail.on_time_orders / detail.orders * 100
    st.dataframe(detail.drop(columns=["margin", "on_time_orders"]).round(2), use_container_width=True)

with t_city:
    st.subheader("City-wise night delivery economics")
    city_data = filtered[filtered.hour_band == "Night"].groupby("city").agg(
        night_orders=("orders", "sum"), net_gmv=("net_gmv", "sum"), margin=("margin", "sum"),
        on_time_orders=("on_time_orders", "sum")
    )
    city_data["Margin / night order (₹)"] = city_data.margin / city_data.night_orders
    city_data["On-time %"] = city_data.on_time_orders / city_data.night_orders * 100
    st.caption("Uses the margin field already exported by the notebook, including its allocated store-cost treatment.")
    st.dataframe(city_data.drop(columns=["margin", "on_time_orders"]).round(2), use_container_width=True)
    st.subheader("Night orders by city")
    st.bar_chart(city_data["night_orders"].sort_values(ascending=False))
    st.subheader("Night contribution margin per order by city")
    st.bar_chart(city_data["Margin / night order (₹)"].sort_values())

    st.subheader("Day versus night by city")
    city_band = filtered.groupby(["city", "hour_band"]).agg(orders=("orders", "sum"), margin=("margin", "sum"), on_time=("on_time_orders", "sum"))
    city_band["Margin / order (₹)"] = city_band.margin / city_band.orders
    city_band["On-time %"] = city_band.on_time / city_band.orders * 100
    st.dataframe(city_band[["orders", "Margin / order (₹)", "On-time %"]].round(2), use_container_width=True)

with t_customers:
    st.subheader("Night customer repeat behaviour")
    # Repeat data is cumulative since launch in the exported customer file.
    people = customers[customers.city.isin(cities) & customers.experiment_group.isin(groups)].copy()
    if people.empty:
        st.info("No customer records match the selected city and experiment-group filters.")
    else:
        active = people[people.night_orders >= 1]
        repeat_rate = (active.night_orders >= 2).mean() * 100 if len(active) else 0
        a, b, c = st.columns(3)
        a.metric("Customers with 1+ night order", f"{len(active):,}")
        b.metric("Customers with 2+ night orders", f"{(active.night_orders >= 2).sum():,}")
        c.metric("Night repeat rate", f"{repeat_rate:.1f}%")
        st.caption("Repeat rate is cumulative for the full post-launch period. It responds to City and Experiment Group filters, but not Week or Hour Band filters because customer_data.csv does not contain week-level customer activity.")

        st.subheader("Repeat rate by city")
        def repeat_rate_for_group(frame):
            active_customers = frame.loc[frame.night_orders >= 1, "night_orders"]
            return (active_customers.ge(2).mean() * 100) if len(active_customers) else 0

        by_city = people.groupby("city").apply(repeat_rate_for_group).rename("Night repeat rate (%)")
        st.bar_chart(by_city)

        st.subheader("Repeat rate by experiment group")
        by_group = people.groupby("experiment_group").apply(repeat_rate_for_group).rename("Night repeat rate (%)")
        st.bar_chart(by_group)

        st.subheader("Night orders per customer")
        st.bar_chart(people.groupby("experiment_group")["night_orders"].mean())

with t_experiment:
    st.subheader("Free delivery versus control")
    st.dataframe(effects.round(4), use_container_width=True)
    st.subheader("Night orders per assigned user by week")
    st.line_chart(weekly.set_index("week")[["free", "control"]])
    st.subheader("Weekly lift of free delivery (%)")
    st.bar_chart(weekly.set_index("week")["lift_%"])

st.divider()
