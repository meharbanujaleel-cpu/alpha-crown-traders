import streamlit as st, pandas as pd, requests
from datetime import date
from urllib.parse import quote

st.set_page_config(page_title="Alpha Crown Order", page_icon="logo.png.jpg")
st.logo("logo.png.jpg")
URL = st.secrets["WEB_APP_URL"]
all_data = requests.get(URL).json()

def get_df(tab):
    rows = all_data.get(tab, [])
    return pd.DataFrame(rows[1:], columns=rows[0]) if len(rows) > 1 else pd.DataFrame(columns=rows[0] if rows else [])

df_shops = get_df("shops")

def get_df(tab):
    rows = all_data.get(tab, [])
    return pd.DataFrame(rows[1:], columns=rows[0]) if len(rows) > 1 else pd.DataFrame(columns=rows[0] if rows else [])

df_shops = get_df("shops")
url_code = st.query_params.get("code", "")
code = st.sidebar.text_input("Shop Code", value=url_code).strip().upper()
st.sidebar.button("🔓 Login")

if "Code" in df_shops.columns:
    df_shops["Code"] = df_shops["Code"].astype(str).str.strip().str.upper()
    match = df_shops[df_shops["Code"] == code]
else:
    match = pd.DataFrame()

if match.empty:
    st.info("👈 Enter your Shop Code in the sidebar and tap Login.")
    st.write("Debug — Tabs loaded:", list(all_data.keys()))
    st.write("Debug — Shops table:", df_shops)
    st.stop()

if match.empty:
    st.info("👈 Tap the top-left arrow (>) and enter your Shop Code.")
    st.stop()

shop = match.iloc[0]
st.title(shop["Shop"])
df_sales = get_df("sales")
s_sales = df_sales[df_sales["Shop"] == shop["Shop"]]
pending = pd.to_numeric(s_sales["Total_SP"]).sum() - pd.to_numeric(s_sales["Collected"]).sum()
st.metric("Pending Balance", f"₹{pending:,.2f}")
wa = "https://" + f"wa.me/916369297501?text={quote('Hi Alpha Crown, order query from ' + shop['Shop'])}"
st.link_button("💬 WhatsApp Support", wa)

if "cart" not in st.session_state:
    st.session_state.cart = []

df_stock = get_df("stock")
mode = st.radio("Order By:", ["Type Manually", "Catalogue"], horizontal=True)
with st.form("add_cart", clear_on_submit=True):
    if mode == "Catalogue" and not df_stock.empty:
        prod = st.selectbox("Product", df_stock["Product"].tolist())
        rate = float(df_stock.loc[df_stock["Product"] == prod, "Sell_Price"].values[0])
    else:
        prod, rate = st.text_input("Item Name / Brand").strip(), 0.0
    qty = st.number_input("Qty", min_value=1, step=1)
    note = st.text_input("Pack Size / Notes")
    if st.form_submit_button("➕ Add to Cart") and prod:
        st.session_state.cart.append([str(date.today()), shop["Shop"], shop["Phone"],
                                      prod, qty, rate, qty * rate, note, "Pending"])

if st.session_state.cart:
    cols = ["Date", "Shop", "Phone", "Product", "Qty", "Rate", "Total", "Notes", "Status"]
    st.dataframe(pd.DataFrame(st.session_state.cart, columns=cols)[["Product", "Qty", "Notes"]], use_container_width=True)
    if st.button("🚀 Submit Full Order"):
        df_ord = pd.concat([get_df("orders"), pd.DataFrame(st.session_state.cart, columns=cols)], ignore_index=True)
        requests.post(URL, json={"sheet": "orders", "rows": [df_ord.columns.tolist()] + df_ord.values.tolist()})
        st.session_state.cart = []
        st.success("Order sent to Alpha Crown Traders!")
