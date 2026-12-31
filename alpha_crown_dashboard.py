import streamlit as st, pandas as pd
from datetime import date
from streamlit_gsheets import GSheetsConnection

st.set_page_config(page_title="Alpha Crown Traders", layout="wide")

if "auth" not in st.session_state: st.session_state.auth = False
if not st.session_state.auth:
    st.title("Alpha Crown Traders - Login")
    if st.text_input("Enter Shop PIN", type="password") == st.secrets.get("SHOP_PIN", "1234"):
        st.session_state.auth = True; st.rerun()
    st.stop()

st.title("Alpha Crown Traders")
conn = st.connection("gsheets", type=GSheetsConnection)
stk = conn.read(worksheet="stock", ttl=0).dropna(how="all")
sls = conn.read(worksheet="sales", ttl=0).dropna(how="all")
exp = conn.read(worksheet="exp", ttl=0).dropna(how="all")

mode = st.sidebar.radio("Add Record:", ["1. Stock", "2. Retail Sale", "3. Expense"])

if mode == "1. Stock":
    with st.sidebar.form("f1", clear_on_submit=True):
        p, q, op, sp = st.text_input("Product"), st.number_input("Add Qty", 0), st.number_input("Order Price", 0.0), st.number_input("Sell Price", 0.0)
        if st.form_submit_button("Save") and p:
            prev = stk.loc[stk["Product"] == p, "Stock"].sum() if (not stk.empty and p in stk["Product"].values) else 0
            stk = pd.concat([stk[stk["Product"] != p] if not stk.empty else stk, pd.DataFrame([{"Product": p, "Stock": q + prev, "Order_Price": op, "Sell_Price": sp}])], ignore_index=True)
            conn.update(worksheet="stock", data=stk); st.rerun()

elif mode == "2. Retail Sale" and not stk.empty:
    with st.sidebar.form("f2", clear_on_submit=True):
        d, p, sh, u, col = st.date_input("Date", date.today()), st.selectbox("Product", stk["Product"]), st.text_input("Retail Shop"), st.number_input("Units", 1), st.number_input("Collected (Rs)", 0.0)
        if st.form_submit_button("Save Sale") and sh:
            row = stk[stk["Product"] == p].iloc[0]
            sls = pd.concat([sls, pd.DataFrame([{"Date": str(d), "Product": p, "Shop": sh, "Units": u, "Order_Price": row["Order_Price"], "Sell_Price": row["Sell_Price"], "Collected": col}])], ignore_index=True)
            conn.update(worksheet="sales", data=sls)
            stk.loc[stk["Product"] == p, "Stock"] = (stk.loc[stk["Product"] == p, "Stock"] - u).clip(lower=0)
            conn.update(worksheet="stock", data=stk); st.rerun()

elif mode == "3. Expense":
    with st.sidebar.form("f3", clear_on_submit=True):
        d, cat, amt = st.date_input("Date", date.today()), st.selectbox("Type", ["Rent", "Transport", "Salary", "Bills", "Other"]), st.number_input("Amount (Rs)", 0.0)
        if st.form_submit_button("Save Expense") and amt > 0:
            exp = pd.concat([exp, pd.DataFrame([{"Date": str(d), "Category": cat, "Amount": amt}])], ignore_index=True)
            conn.update(worksheet="exp", data=exp); st.rerun()

profit = ((sls["Sell_Price"] - sls["Order_Price"]) * sls["Units"]).sum() if not sls.empty else 0
d_coll = sls["Collected"].sum() / max(sls["Date"].nunique(), 1) if not sls.empty else 0
w_coll = sls["Collected"].sum() / max((pd.to_datetime(sls["Date"]).max() - pd.to_datetime(sls["Date"]).min()).days / 7, 1) if not sls.empty else 0
m_exp = exp["Amount"].sum() / max(pd.to_datetime(exp["Date"]).dt.to_period("M").nunique(), 1) if not exp.empty else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Avg Collection / Day", f"Rs {d_coll:,.0f}")
c2.metric("Avg Collection / Week", f"Rs {w_coll:,.0f}")
c3.metric("Avg Expenses / Month", f"Rs {m_exp:,.0f}")
c4.metric("Total Retail Profit", f"Rs {profit:,.0f}")

t1, t2, t3 = st.tabs(["Stock Availability", "Retail Sales & Profit", "Expenses"])
t1.dataframe(stk, width="stretch", hide_index=True)
t2.dataframe(sls, width="stretch", hide_index=True)
t3.dataframe(exp, width="stretch", hide_index=True)
