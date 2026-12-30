from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
RESULTS_PATH = BASE_DIR / "results.txt"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


def load_data():
    if not RESULTS_PATH.exists():
        raise FileNotFoundError(
            f"Missing results.txt at {RESULTS_PATH}. "
            "Make sure results.txt is uploaded inside the same folder as dashboard.py."
        )

    records = []
    with open(RESULTS_PATH, encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            key, value = line.strip().split("\t", 1)
            metric, name = key.split("|", 1)
            records.append([metric, name, int(value)])

    return pd.DataFrame(records, columns=["Metric", "Name", "Value"])


def build_figure(data, title, ylabel, kind="bar"):
    fig, ax = plt.subplots(figsize=(10, 5))
    if kind == "line":
        ax.plot(data["Name"], data["Value"], marker="o", color="#176B87")
    else:
        ax.bar(data["Name"], data["Value"], color="#176B87")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.tick_params(axis="x", rotation=45)
    plt.setp(ax.get_xticklabels(), ha="right")
    ax.ticklabel_format(style="plain", axis="y")
    fig.tight_layout()
    return fig


def save_chart(data, title, ylabel, filename, kind="bar"):
    fig = build_figure(data, title, ylabel, kind)
    fig.savefig(REPORTS_DIR / filename, dpi=150)
    plt.close(fig)


df = load_data()


def get_metric(metric):
    return df[df["Metric"] == metric].copy()


stores = get_metric("STORE")
products = get_metric("PRODUCT")
categories = get_metric("CATEGORY")
hourly = get_metric("HOUR").sort_values("Name")
daily = get_metric("DAY").sort_values("Name")
total = get_metric("TOTAL")

top_stores = stores.nlargest(10, "Value")
bottom_stores = stores.nsmallest(10, "Value")
top_products = products.nlargest(10, "Value")

# Daily sales-drop alert: 10% or more
daily["Change_Percent"] = daily["Value"].pct_change() * 100
alerts = daily[daily["Change_Percent"] <= -10]

# Export CSV reports
for filename, data in [
    ("top_stores", top_stores),
    ("bottom_stores", bottom_stores),
    ("top_products", top_products),
    ("daily_sales", daily),
    ("sales_alerts", alerts),
]:
    data.to_csv(REPORTS_DIR / f"{filename}.csv", index=False)

# Save PNG charts
save_chart(top_stores, "Top 10 Stores by Revenue", "Revenue (INR)", "store_revenue.png")
save_chart(top_products, "Top 10 Best-Selling Products", "Units Sold", "top_products.png")
save_chart(categories, "Category-wise Revenue", "Revenue (INR)", "category_revenue.png")
save_chart(hourly, "Revenue by Hour of Day", "Revenue (INR)", "hourly_sales.png", "line")
save_chart(daily, "Daily Sales Performance", "Revenue (INR)", "daily_sales.png", "line")


def running_in_streamlit():
    try:
        # pyrefly: ignore[missing-import]
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:
        return False


if running_in_streamlit():
    # pyrefly: ignore[missing-import]
    import streamlit as st

    st.set_page_config(page_title="Retail Big Data Analytics", layout="wide")
    st.title("Retail Big Data Analytics Dashboard")
    st.caption("Aggregated from Hadoop MapReduce output (results.txt)")

    totals_map = dict(zip(total["Name"], total["Value"]))
    rev = totals_map.get("Revenue", 0)
    txns = totals_map.get("Transactions", 0)
    best_store = top_stores.iloc[0] if not top_stores.empty else None
    worst_store = bottom_stores.iloc[0] if not bottom_stores.empty else None
    best_product = top_products.iloc[0] if not top_products.empty else None

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Transactions", f"{txns:,}")
    c2.metric("Total Revenue (INR)", f"{rev:,.0f}")
    if best_store is not None:
        c3.metric("Highest Store", f"{best_store['Name']}", f"INR {best_store['Value']:,.0f}")
    if best_product is not None:
        c4.metric("Top Product", f"{best_product['Name']}", f"{best_product['Value']:,} units")

    if alerts.empty:
        st.success("No daily sales drop of 10% or more detected.")
    else:
        for _, row in alerts.iterrows():
            st.warning(
                f"ALERT: {row['Name']} - sales declined by {abs(row['Change_Percent']):.2f}%"
            )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Top 10 Stores by Revenue")
        fig = build_figure(top_stores, "Top 10 Stores by Revenue", "Revenue (INR)")
        st.pyplot(fig)
        plt.close(fig)

    with col2:
        st.subheader("Top 10 Best-Selling Products")
        fig = build_figure(top_products, "Top 10 Best-Selling Products", "Units Sold")
        st.pyplot(fig)
        plt.close(fig)

    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Category-wise Revenue")
        fig = build_figure(categories, "Category-wise Revenue", "Revenue (INR)")
        st.pyplot(fig)
        plt.close(fig)

    with col4:
        st.subheader("Revenue by Hour of Day")
        fig = build_figure(hourly, "Revenue by Hour of Day", "Revenue (INR)", "line")
        st.pyplot(fig)
        plt.close(fig)

    st.subheader("Daily Sales Performance")
    fig = build_figure(daily, "Daily Sales Performance", "Revenue (INR)", "line")
    st.pyplot(fig)
    plt.close(fig)

    st.subheader("Detailed Tables & Downloads")
    tab1, tab2, tab3, tab4 = st.tabs(
        ["Top Stores", "Bottom Stores", "Top Products", "Daily Sales"]
    )
    with tab1:
        st.dataframe(top_stores, use_container_width=True, hide_index=True)
        st.download_button(
            "Download top_stores.csv",
            top_stores.to_csv(index=False),
            file_name="top_stores.csv",
            mime="text/csv",
        )
    with tab2:
        st.dataframe(bottom_stores, use_container_width=True, hide_index=True)
        st.download_button(
            "Download bottom_stores.csv",
            bottom_stores.to_csv(index=False),
            file_name="bottom_stores.csv",
            mime="text/csv",
        )
    with tab3:
        st.dataframe(top_products, use_container_width=True, hide_index=True)
        st.download_button(
            "Download top_products.csv",
            top_products.to_csv(index=False),
            file_name="top_products.csv",
            mime="text/csv",
        )
    with tab4:
        st.dataframe(daily, use_container_width=True, hide_index=True)
        st.download_button(
            "Download daily_sales.csv",
            daily.to_csv(index=False),
            file_name="daily_sales.csv",
            mime="text/csv",
        )

    if worst_store is not None:
        st.caption(
            f"Lowest revenue store: {worst_store['Name']} (INR {worst_store['Value']:,.0f})"
        )
else:
    print("\n===== RETAIL BUSINESS SUMMARY =====")
    for _, row in total.iterrows():
        print(f"{row['Name']}: {row['Value']:,}")

    print("\nHighest revenue store:")
    print(top_stores.head(1).to_string(index=False))

    print("\nLowest revenue store:")
    print(bottom_stores.head(1).to_string(index=False))

    print("\nTop 10 best-selling products:")
    print(top_products[["Name", "Value"]].to_string(index=False))

    print("\nPeak sales hour:")
    print(hourly.nlargest(1, "Value").to_string(index=False))

    print("\n===== SALES DROP ALERTS =====")
    if alerts.empty:
        print("No daily sales drop of 10% or more detected.")
    else:
        for _, row in alerts.iterrows():
            print(
                f"ALERT: {row['Name']} - sales declined by "
                f"{abs(row['Change_Percent']):.2f}%"
            )

    print(f"\nAll reports generated in {REPORTS_DIR}")
