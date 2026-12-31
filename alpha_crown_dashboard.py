import streamlit as st
import pandas as pd
import requests
from datetime import date

st.set_page_config(page_title="Alpha Crown Traders", layout="wide")
if "auth" not in st.session_state:
    st.session_state.auth = False
if not st.session_state.auth:
    st.title("Alpha Crown Traders - Login")
    if st.text_input("Enter Shop PIN", type="password") == st.secrets.get("SHOP_PIN", "1234"):
        st.session_state.auth = True
        st.rerun()
    st.stop()

st.title("Alpha Crown Traders")
URL = st.secrets["WEB_APP_URL"]
raw = requests.get(URL).json()
stk = pd.DataFrame(raw["stock"][1:], columns=raw["stock"][0])
sls = pd.DataFrame(raw["sales"][1:], columns=raw["sales"][0])
exp = pd.DataFrame(raw["exp"][1:], columns=raw["exp"][0])

mode = st.sidebar.radio("Add Record:", ["1. Stock", "2. Retail Sale", "3. Expense"])
if mode == "1. Stock":
    with st.sidebar.form("f1", clear_on_submit=True):
        p = st.text_input("Product")
        q = st.number_input("Add Qty", 0)
        op = st.number_input("Order Price", 0.0)
        sp = st.number_input("Sell Price", 0.0)
        if st.form_submit_button("Save") and p:
            new_stk = pd.concat([stk, pd.DataFrame([{"Product": p, "Stock": q, "Order_Price": op, "Sell_Price": sp}])], ignore_index=True)
            rows = [["Product", "Stock", "Order_Price", "Sell_Price"]] + new_stk.values.tolist()
            requests.post(URL, json={"sheet": "stock", "rows": rows})
            st.rerun()
elif mode == "2. Retail Sale" and not stk.empty:
    with st.sidebar.form("f2", clear_on_submit=True):
        d = st.date_input("Date", date.today())
        p = st.selectbox("Product", stk["Product"])
        sh = st.text_input("Retail Shop")
        u = st.number_input("Units", 1)
        col = st.number_input("Collected (Rs)", 0.0)
        if st.form_submit_button("Save Sale") and sh:
            r = stk[stk["Product"] == p].iloc[0]
            new_sls = pd.concat([sls, pd.DataFrame([{"Date": str(d), "Product": p, "Shop": sh, "Units": u, "Order_Price": float(r["Order_Price"]), "Sell_Price": float(r["Sell_Price"]), "Collected": col}])], ignore_index=True)
            rows = [["Date", "Product", "Shop", "Units", "Order_Price", "Sell_Price", "Collected"]] + new_sls.values.tolist()
            requests.post(URL, json={"sheet": "sales", "rows": rows})
            st.rerun()
elif mode == "3. Expense":
    with st.sidebar.form("f3", clear_on_submit=True):
        d = st.date_input("Date", date.today())
        cat = st.selectbox("Type", ["Rent", "Transport", "Salary", "Bills", "Other"])
        amt = st.number_input("Amount (Rs)", 0.0)
        if st.form_submit_button("Save Expense") and amt > 0:
            new_exp = pd.concat([exp, pd.DataFrame([{"Date": str(d), "Category": cat, "Amount": amt}])], ignore_index=True)
            rows = [["Date", "Category", "Amount"]] + new_exp.values.tolist()
            requests.post(URL, json={"sheet": "exp", "rows": rows})
            st.rerun()

for col_name in ["Stock", "Order_Price", "Sell_Price"]:
    if not stk.empty: stk[col_name] = pd.to_numeric(stk[col_name], errors="coerce").fillna(0)
for col_name in ["Units", "Order_Price", "Sell_Price", "Collected"]:
    if not sls.empty: sls[col_name] = pd.to_numeric(sls[col_name], errors="coerce").fillna(0)
if not exp.empty: exp["Amount"] = pd.to_numeric(exp["Amount"], errors="coerce").fillna(0)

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
