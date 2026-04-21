"""
dashboard/app.py — Streamlit Analytics Dashboard
6-tab interactive dashboard powered by the SQLite warehouse.

Run: streamlit run dashboard/app.py
"""

import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ─── Config ───────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="E-Commerce Analytics",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "data/ecommerce_warehouse.db"

# ─── Data Loaders ─────────────────────────────────────────────────────────────

@st.cache_data(ttl=300)
def load_table(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_fact(year_filter=None, cat_filter=None) -> pd.DataFrame:
    clauses = ["status = 'Delivered'"]
    if year_filter:
        yr_list = ",".join(str(y) for y in year_filter)
        clauses.append(f"order_year IN ({yr_list})")
    if cat_filter:
        cat_list = "','".join(cat_filter)
        clauses.append(f"category IN ('{cat_list}')")
    where = " AND ".join(clauses)
    return load_table(f"SELECT * FROM fact_orders WHERE {where}")


# ─── Sidebar Filters ──────────────────────────────────────────────────────────

st.sidebar.image("https://img.icons8.com/fluency/96/shopping-cart.png", width=60)
st.sidebar.title("🛒 E-Commerce Analytics")
st.sidebar.markdown("---")

all_years = load_table("SELECT DISTINCT order_year FROM fact_orders ORDER BY order_year")["order_year"].dropna().astype(int).tolist()
all_cats  = load_table("SELECT DISTINCT category FROM fact_orders ORDER BY category")["category"].dropna().tolist()

year_sel = st.sidebar.multiselect("📅 Year", all_years, default=all_years)
cat_sel  = st.sidebar.multiselect("📦 Category", all_cats, default=all_cats)

st.sidebar.markdown("---")
st.sidebar.caption("Pipeline: Python · SQLite · Streamlit · Plotly")

fact = get_fact(year_sel if year_sel else None, cat_sel if cat_sel else None)

# ─── Tabs ─────────────────────────────────────────────────────────────────────

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📊 KPI Overview",
    "📈 Revenue Trends",
    "🏆 Top Performers",
    "🗂 Category Analysis",
    "👥 Customer Insights",
    "🔍 Order Intelligence",
])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — KPI Overview
# ══════════════════════════════════════════════════════════════════════════════

with tab1:
    st.header("Key Performance Indicators")

    total_orders    = fact["order_id"].nunique()
    total_customers = fact["customer_id"].nunique()
    total_revenue   = fact["net_revenue"].sum()
    avg_order_value = fact["net_revenue"].mean()
    units_sold      = fact["quantity"].sum()
    avg_discount    = fact["discount"].mean() * 100

    c1, c2, c3 = st.columns(3)
    c4, c5, c6 = st.columns(3)

    c1.metric("🛍 Total Orders",     f"{total_orders:,}")
    c2.metric("👥 Customers",         f"{total_customers:,}")
    c3.metric("💰 Total Revenue",    f"₹{total_revenue:,.0f}")
    c4.metric("🧾 Avg Order Value",  f"₹{avg_order_value:,.2f}")
    c5.metric("📦 Units Sold",        f"{units_sold:,}")
    c6.metric("🏷 Avg Discount",     f"{avg_discount:.1f}%")

    st.markdown("---")
    # Revenue by status
    status_df = load_table("""
        SELECT status, COUNT(order_id) AS orders, ROUND(SUM(revenue),2) AS revenue
        FROM fact_orders GROUP BY status ORDER BY orders DESC
    """)
    col_a, col_b = st.columns(2)
    with col_a:
        fig = px.bar(status_df, x="status", y="orders", color="status",
                     title="Orders by Status", template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)
    with col_b:
        fig = px.pie(status_df, names="status", values="revenue",
                     title="Revenue Share by Status", hole=0.4, template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Revenue Trends
# ══════════════════════════════════════════════════════════════════════════════

with tab2:
    st.header("Revenue Trends")

    monthly = (
        fact.groupby("year_month")
        .agg(revenue=("net_revenue", "sum"), orders=("order_id", "count"))
        .reset_index().sort_values("year_month")
    )

    fig_area = px.area(monthly, x="year_month", y="revenue",
                       title="Monthly Net Revenue", template="plotly_white",
                       labels={"year_month": "Month", "revenue": "Revenue (₹)"})
    st.plotly_chart(fig_area, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        quarterly = (
            fact.groupby(["order_year", "order_quarter"])
            .agg(revenue=("net_revenue", "sum"))
            .reset_index()
        )
        quarterly["period"] = "Q" + quarterly["order_quarter"].astype(str) + " " + quarterly["order_year"].astype(str)
        fig_q = px.bar(quarterly, x="period", y="revenue", color="order_year",
                       title="Quarterly Revenue", template="plotly_white",
                       labels={"revenue": "Revenue (₹)", "period": "Quarter"})
        st.plotly_chart(fig_q, use_container_width=True)

    with col2:
        dow_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
        dow = (
            fact.groupby("order_dow")
            .agg(avg_revenue=("net_revenue", "mean"))
            .reindex(dow_order).reset_index()
        )
        fig_dow = px.bar(dow, x="order_dow", y="avg_revenue",
                         title="Avg Revenue by Day of Week", template="plotly_white",
                         color="avg_revenue", color_continuous_scale="Blues",
                         labels={"order_dow": "Day", "avg_revenue": "Avg Revenue (₹)"})
        st.plotly_chart(fig_dow, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Top Performers
# ══════════════════════════════════════════════════════════════════════════════

with tab3:
    st.header("Top Performers")

    col1, col2 = st.columns(2)

    with col1:
        top_prods = (
            fact.groupby("product_id")
            .agg(revenue=("net_revenue","sum"), units=("quantity","sum"))
            .nlargest(10, "revenue").reset_index()
        )
        prod_names = load_table("SELECT product_id, product_name FROM dim_products")
        top_prods = top_prods.merge(prod_names, on="product_id")
        fig = px.bar(top_prods.sort_values("revenue"), x="revenue", y="product_name",
                     orientation="h", title="Top 10 Products by Revenue",
                     template="plotly_white", color="revenue",
                     color_continuous_scale="Teal",
                     labels={"revenue": "Revenue (₹)", "product_name": "Product"})
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        top_custs = (
            fact.groupby("customer_id")
            .agg(revenue=("net_revenue","sum"), orders=("order_id","count"))
            .nlargest(10, "revenue").reset_index()
        )
        cust_names = load_table("SELECT customer_id, name FROM dim_customers")
        top_custs = top_custs.merge(cust_names, on="customer_id")
        fig = px.bar(top_custs.sort_values("revenue"), x="revenue", y="name",
                     orientation="h", title="Top 10 Customers by Spend",
                     template="plotly_white", color="revenue",
                     color_continuous_scale="Purples",
                     labels={"revenue": "Revenue (₹)", "name": "Customer"})
        st.plotly_chart(fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — Category Analysis
# ══════════════════════════════════════════════════════════════════════════════

with tab4:
    st.header("Category Analysis")

    cat_df = (
        fact.groupby("category")
        .agg(revenue=("net_revenue","sum"), units=("quantity","sum"))
        .reset_index()
    )

    col1, col2 = st.columns(2)
    with col1:
        fig = px.pie(cat_df, names="category", values="revenue",
                     title="Revenue Share by Category", hole=0.45,
                     template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(cat_df, x="category", y=["revenue","units"],
                     barmode="group", title="Revenue vs Units Sold by Category",
                     template="plotly_white",
                     labels={"value": "Amount", "variable": "Metric"})
        st.plotly_chart(fig, use_container_width=True)

    # Price tier treemap
    tier_df = load_table("""
        SELECT dp.price_tier, dp.category,
               ROUND(SUM(fo.net_revenue),2) AS revenue
        FROM fact_orders fo
        JOIN dim_products dp ON fo.product_id = dp.product_id
        WHERE fo.status = 'Delivered'
        GROUP BY dp.price_tier, dp.category
    """)
    fig_tree = px.treemap(tier_df, path=["price_tier","category"], values="revenue",
                          title="Revenue Treemap: Price Tier → Category",
                          template="plotly_white")
    st.plotly_chart(fig_tree, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — Customer Insights
# ══════════════════════════════════════════════════════════════════════════════

with tab5:
    st.header("Customer Insights")

    col1, col2 = st.columns(2)

    with col1:
        seg_df = (
            fact.groupby("segment")
            .agg(revenue=("net_revenue","sum"))
            .reset_index()
        )
        fig = px.pie(seg_df, names="segment", values="revenue",
                     title="Revenue by Customer Segment", hole=0.4,
                     template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        age_df = load_table("""
            SELECT dc.age_group, ROUND(SUM(fo.net_revenue),2) AS revenue
            FROM fact_orders fo
            JOIN dim_customers dc ON fo.customer_id = dc.customer_id
            WHERE fo.status = 'Delivered'
            GROUP BY dc.age_group ORDER BY dc.age_group
        """)
        fig = px.bar(age_df, x="age_group", y="revenue",
                     title="Revenue by Age Group", template="plotly_white",
                     color="revenue", color_continuous_scale="Oranges",
                     labels={"age_group": "Age Group", "revenue": "Revenue (₹)"})
        st.plotly_chart(fig, use_container_width=True)

    # City-level revenue
    city_df = load_table("""
        SELECT dc.city, ROUND(SUM(fo.net_revenue),2) AS revenue
        FROM fact_orders fo
        JOIN dim_customers dc ON fo.customer_id = dc.customer_id
        WHERE fo.status = 'Delivered'
        GROUP BY dc.city ORDER BY revenue DESC LIMIT 15
    """)
    fig = px.bar(city_df, x="city", y="revenue",
                 title="Top 15 Cities by Revenue", template="plotly_white",
                 color="revenue", color_continuous_scale="Viridis",
                 labels={"city": "City", "revenue": "Revenue (₹)"})
    st.plotly_chart(fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 6 — Order Intelligence + Raw Data Explorer
# ══════════════════════════════════════════════════════════════════════════════

with tab6:
    st.header("Order Intelligence")

    all_orders = load_table("SELECT * FROM fact_orders")

    col1, col2, col3 = st.columns(3)

    with col1:
        status_d = all_orders.groupby("status")["order_id"].count().reset_index()
        status_d.columns = ["status", "count"]
        fig = px.pie(status_d, names="status", values="count",
                     title="Order Status", hole=0.4, template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        pay_d = all_orders.groupby("payment_method")["order_id"].count().reset_index()
        pay_d.columns = ["method", "count"]
        fig = px.pie(pay_d, names="method", values="count",
                     title="Payment Methods", hole=0.4, template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

    with col3:
        ch_d = all_orders.groupby("channel")["order_id"].count().reset_index()
        ch_d.columns = ["channel", "count"]
        fig = px.pie(ch_d, names="channel", values="count",
                     title="Sales Channels", hole=0.4, template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.subheader("🗄 Raw Data Explorer")

    table_choice = st.selectbox("Select table", ["fact_orders", "dim_customers", "dim_products"])
    page_size    = st.slider("Rows per page", 10, 100, 25)
    raw_df       = load_table(f"SELECT * FROM {table_choice}")
    total_rows   = len(raw_df)
    total_pages  = max(1, (total_rows + page_size - 1) // page_size)
    page         = st.number_input("Page", 1, total_pages, 1)
    start        = (page - 1) * page_size
    st.dataframe(raw_df.iloc[start:start+page_size], use_container_width=True)
    st.caption(f"Showing rows {start+1}–{min(start+page_size, total_rows)} of {total_rows}")

    st.markdown("---")
    st.subheader("⚡ Custom SQL Query")
    sql_input = st.text_area("Enter SQL:", height=120,
                             value="SELECT * FROM fact_orders LIMIT 10;")
    if st.button("▶ Run Query"):
        try:
            conn   = sqlite3.connect(DB_PATH)
            result = pd.read_sql_query(sql_input, conn)
            conn.close()
            st.success(f"{len(result)} rows returned")
            st.dataframe(result, use_container_width=True)
        except Exception as e:
            st.error(f"SQL Error: {e}")
