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

stk_cols = ["Product", "Stock", "Order_Price", "Sell_Price"]
sls_cols = ["Date", "Product", "Shop", "Qty", "Order_Price", "Sell_Price", "Collected", "Discount", "Total_SP"]
exp_cols = ["Date", "Category", "Amount"]

stk = pd.DataFrame(raw["stock"][1:], columns=raw["stock"][0]) if len(raw["stock"]) > 1 else pd.DataFrame(columns=stk_cols)
sls = pd.DataFrame(raw["sales"][1:], columns=raw["sales"][0]) if len(raw["sales"]) > 1 else pd.DataFrame(columns=sls_cols)
exp = pd.DataFrame(raw["exp"][1:], columns=raw["exp"][0]) if len(raw["exp"]) > 1 else pd.DataFrame(columns=exp_cols)

shp_cols = ["Shop", "Phone", "Code", "Area", "Credit_Limit"]
shp = pd.DataFrame(raw["shops"][1:], columns=raw["shops"][0]) if ("shops" in raw and len(raw["shops"]) > 1) else pd.DataFrame(columns=shp_cols)
all_shops = sorted(list(set(shp["Shop"].dropna().tolist() + (sls["Shop"].dropna().tolist() if not sls.empty else []))))

for c in ["Stock", "Order_Price", "Sell_Price"]:
    if not stk.empty: stk[c] = pd.to_numeric(stk[c], errors="coerce").fillna(0)
for c in ["Qty", "Order_Price", "Sell_Price", "Collected", "Discount", "Total_SP"]:
    if not sls.empty and c in sls.columns: sls[c] = pd.to_numeric(sls[c], errors="coerce").fillna(0)
if not exp.empty: exp["Amount"] = pd.to_numeric(exp["Amount"], errors="coerce").fillna(0)

mode = st.sidebar.radio("Add Record:", ["1. Stock", "2. Retail Sale", "3. Expense"])

if mode == "1. Stock":
    with st.sidebar.form("f1", clear_on_submit=True):
        p = st.text_input("Product")
        q = st.number_input("Add Qty", 0)
        op = st.number_input("Order Price", 0.0)
        sp = st.number_input("Sell Price", 0.0)
        if st.form_submit_button("Save") and p:
            prev = stk.loc[stk["Product"] == p, "Stock"].sum() if (not stk.empty and p in stk["Product"].values) else 0
            new_row = pd.DataFrame([{"Product": p, "Stock": q + prev, "Order_Price": op, "Sell_Price": sp}])
            upd_stk = pd.concat([stk[stk["Product"] != p] if not stk.empty else stk, new_row], ignore_index=True)
            requests.post(URL, json={"sheet": "stock", "rows": [stk_cols] + upd_stk[stk_cols].values.tolist()})
            st.rerun()

elif mode == "2. Retail Sale" and not stk.empty:
    with st.sidebar.form("f2", clear_on_submit=True):
        d = st.date_input("Date", date.today())
        p = st.selectbox("Product", stk["Product"])
        sh_pick = st.selectbox("Select Saved Shop (or type new below)", [""] + all_shops)
        sh_new = st.text_input("Or New Retail Shop Name").strip()
        sh = sh_new if sh_new else sh_pick
        qty = st.number_input("Order Qty", 1)
        disc = st.number_input("Total Discount (Rs)", 0.0)
        col = st.number_input("Collected (Rs)", 0.0)
        if st.form_submit_button("Save Sale") and sh:
            r = stk[stk["Product"] == p].iloc[0]
            tot_sp = max((float(r["Sell_Price"]) * qty) - disc, 0.0)
            new_row = pd.DataFrame([{"Date": str(d), "Product": p, "Shop": sh, "Qty": qty, "Order_Price": float(r["Order_Price"]), "Sell_Price": float(r["Sell_Price"]), "Collected": col, "Discount": disc, "Total_SP": tot_sp}])
            upd_sls = pd.concat([sls, new_row], ignore_index=True)
            requests.post(URL, json={"sheet": "sales", "rows": [sls_cols] + upd_sls[sls_cols].values.tolist()})
            stk.loc[stk["Product"] == p, "Stock"] = (stk.loc[stk["Product"] == p, "Stock"] - qty).clip(lower=0)
            requests.post(URL, json={"sheet": "stock", "rows": [stk_cols] + stk[stk_cols].values.tolist()})
            st.rerun()

elif mode == "3. Expense":
    with st.sidebar.form("f3", clear_on_submit=True):
        d = st.date_input("Date", date.today())
        cat = st.selectbox("Type", ["Rent", "Transport", "Salary", "Bills", "Other"])
        amt = st.number_input("Amount (Rs)", 0.0)
        if st.form_submit_button("Save Expense") and amt > 0:
            new_row = pd.DataFrame([{"Date": str(d), "Category": cat, "Amount": amt}])
            upd_exp = pd.concat([exp, new_row], ignore_index=True)
            requests.post(URL, json={"sheet": "exp", "rows": [exp_cols] + upd_exp[exp_cols].values.tolist()})
            st.rerun()

period = st.selectbox("View Period:", ["All Time", "Today", "Last 7 Days", "This Month"])
f_sls, f_exp = sls.copy(), exp.copy()

if not f_sls.empty:
    f_sls["Date_dt"] = pd.to_datetime(f_sls["Date"], errors="coerce")
    if period == "Today": f_sls = f_sls[f_sls["Date_dt"].dt.date == date.today()]
    elif period == "Last 7 Days": f_sls = f_sls[f_sls["Date_dt"] >= pd.Timestamp(date.today()) - pd.Timedelta(days=7)]
    elif period == "This Month": f_sls = f_sls[f_sls["Date_dt"].dt.to_period("M") == pd.Period(date.today(), freq="M")]

if not f_exp.empty:
    f_exp["Date_dt"] = pd.to_datetime(f_exp["Date"], errors="coerce")
    if period == "Today": f_exp = f_exp[f_exp["Date_dt"].dt.date == date.today()]
    elif period == "Last 7 Days": f_exp = f_exp[f_exp["Date_dt"] >= pd.Timestamp(date.today()) - pd.Timedelta(days=7)]
    elif period == "This Month": f_exp = f_exp[f_exp["Date_dt"].dt.to_period("M") == pd.Period(date.today(), freq="M")]

gross_profit = (f_sls["Total_SP"] - (f_sls["Order_Price"] * f_sls["Qty"])).sum() if not f_sls.empty else 0
total_coll = f_sls["Collected"].sum() if not f_sls.empty else 0
total_exp = f_exp["Amount"].sum() if not f_exp.empty else 0
net_profit = gross_profit - total_exp

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Collected", f"Rs {total_coll:,.0f}")
c2.metric("Total Expenses", f"Rs {total_exp:,.0f}")
c3.metric("Gross Retail Profit", f"Rs {gross_profit:,.0f}")
c4.metric("Net Profit (After Exp.)", f"Rs {net_profit:,.0f}")

t1, t2, t3, t4, t5 = st.tabs(["Stock Availability", "Catalogue & Rates", "Shop Ledger & Pending", "Retail Sales & Profit", "Expenses"])

with t1:
    edited_stk = st.data_editor(stk, num_rows="dynamic", width="stretch", hide_index=True, key="stk_ed")
    if st.button("Save Stock Changes"):
        clean_stk = edited_stk.dropna(subset=["Product"])
        requests.post(URL, json={"sheet": "stock", "rows": [stk_cols] + clean_stk[stk_cols].values.tolist()})
        st.rerun()

with t2:
    if stk.empty:
        st.info("Add products in Stock Availability first.")
    else:
        cat_df = stk.copy()
        cat_df["Margin_%"] = (((cat_df["Sell_Price"] - cat_df["Order_Price"]) / cat_df["Sell_Price"].replace(0, 1)) * 100).round(1)
        cat_df["Status"] = cat_df["Stock"].apply(lambda x: "Low Stock" if x < 10 else "In Stock")
        st.dataframe(cat_df[["Product", "Sell_Price", "Stock", "Margin_%", "Status"]], width="stretch", hide_index=True)
        rate_text = "\n".join(f"{r.Product}: Rs {r.Sell_Price:,.0f}" for r in cat_df.itertuples())
        st.code(f"Alpha Crown Traders - Price List\n{rate_text}", language=None)

with t3:
    if sls.empty:
        st.info("No retail shop orders recorded yet.")
    else:
        tmp_sls = sls.copy()
        tmp_sls["Pending"] = tmp_sls["Total_SP"] - tmp_sls["Collected"]
        shop_df = tmp_sls.groupby("Shop", as_index=False).agg(
            Orders=("Product", lambda x: (x != "Credit Payment").sum()),
            Total_Qty=("Qty", "sum"),
            Total_Billed=("Total_SP", "sum"),
            Total_Collected=("Collected", "sum"),
            Pending_Payment=("Pending", "sum"),
            Active_Days=("Date", "nunique")
        )
        shop_df["Collection_Per_Day"] = (shop_df["Total_Collected"] / shop_df["Active_Days"]).round(0)
        st.dataframe(shop_df[["Shop", "Orders", "Total_Qty", "Total_Billed", "Collection_Per_Day", "Total_Collected", "Pending_Payment"]], width="stretch", hide_index=True)

        st.subheader("Receive Pending Credit Payment")
        c_shop, c_amt, c_btn = st.columns([2, 1, 1])
        pay_shop = c_shop.selectbox("Select Shop", shop_df["Shop"].unique(), key="pay_sh")
        pay_amt = c_amt.number_input("Payment Received (Rs)", min_value=0.0, step=100.0, key="pay_am")
        if c_btn.button("Add Payment") and pay_amt > 0:
            new_pay = pd.DataFrame([{"Date": str(date.today()), "Product": "Credit Payment", "Shop": pay_shop, "Qty": 0, "Order_Price": 0.0, "Sell_Price": 0.0, "Collected": pay_amt, "Discount": 0.0, "Total_SP": 0.0}])
            requests.post(URL, json={"sheet": "sales", "rows": [sls_cols] + pd.concat([sls, new_pay], ignore_index=True)[sls_cols].values.tolist()})
            st.rerun()

    st.divider()
    st.subheader("🔍 Shop 360° Search & Analytics")
    q_shop = st.selectbox("Type to Search Shop Name", [""] + all_shops, key="search_shop")
    if q_shop:
        if not shp.empty and q_shop in shp["Shop"].values:
            inf = shp[shp["Shop"] == q_shop].iloc[0]
            st.caption(f"📍 Area: {inf.get('Area', '-')} | 📞 Phone: {inf.get('Phone', '-')} | 💳 Limit: Rs {inf.get('Credit_Limit', '-')}")
        s_sub = sls[sls["Shop"] == q_shop].copy() if not sls.empty else pd.DataFrame(columns=sls_cols)
        billed, paid = s_sub["Total_SP"].sum(), s_sub["Collected"].sum()
        s_profit = (s_sub["Total_SP"] - (s_sub["Order_Price"] * s_sub["Qty"])).sum()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Billed", f"Rs {billed:,.0f}")
        m2.metric("Total Collected", f"Rs {paid:,.0f}")
        m3.metric("Pending Balance", f"Rs {billed - paid:,.0f}")
        m4.metric("Net Profit / Loss", f"Rs {s_profit:,.0f}")

        col1, col2 = st.columns(2)
        with col1:
            st.write("**⭐ Frequent Orders**")
            ord_only = s_sub[s_sub["Product"] != "Credit Payment"]
            if not ord_only.empty:
                freq = ord_only.groupby("Product", as_index=False).agg(Orders=("Date", "count"), Total_Qty=("Qty", "sum")).sort_values("Total_Qty", ascending=False)
                st.dataframe(freq, width="stretch", hide_index=True)
        with col2:
            st.write("**💰 Collection & Bill History**")
            if not s_sub.empty:
                st.dataframe(s_sub[["Date", "Product", "Qty", "Total_SP", "Collected"]].sort_values("Date", ascending=False), width="stretch", hide_index=True)

    with st.expander("➕ Add / Update Shop Directory"):
        ns1, ns2, ns3 = st.columns(3)
        n_name, n_phone, n_area = ns1.text_input("Shop Name").strip(), ns2.text_input("Phone").strip(), ns3.text_input("Area").strip()
        if st.button("Save Shop Details") and n_name:
            new_sh = pd.DataFrame([{"Shop": n_name, "Phone": n_phone, "Code": "", "Area": n_area, "Credit_Limit": 50000}])
            upd_shp = pd.concat([shp[shp["Shop"] != n_name] if not shp.empty else shp, new_sh], ignore_index=True)
            requests.post(URL, json={"sheet": "shops", "rows": [shp_cols] + upd_shp[shp_cols].values.tolist()})
            st.rerun()


with t4:
    view_sls = f_sls.drop(columns=["Date_dt"], errors="ignore").copy()
    if not view_sls.empty:
        view_sls["Order_Profit"] = view_sls["Total_SP"] - (view_sls["Order_Price"] * view_sls["Qty"])
    edited_sls = st.data_editor(view_sls, num_rows="dynamic", width="stretch", hide_index=True, key="sls_ed")
    if st.button("Save Sales Changes"):
        clean_sls = edited_sls.dropna(subset=["Shop"]).copy()
        clean_sls["Date"] = clean_sls["Date"].astype(str)
        clean_sls["Total_SP"] = (clean_sls["Sell_Price"] * clean_sls["Qty"]) - clean_sls["Discount"]
        requests.post(URL, json={"sheet": "sales", "rows": [sls_cols] + clean_sls[sls_cols].values.tolist()})
        st.rerun()

with t5:
    if not f_exp.empty:
        cat_sum = f_exp.groupby("Category", as_index=False)["Amount"].sum()
        st.dataframe(cat_sum, width="stretch", hide_index=True)
    edited_exp = st.data_editor(f_exp.drop(columns=["Date_dt"], errors="ignore"), num_rows="dynamic", width="stretch", hide_index=True, key="exp_ed")
    if st.button("Save Expense Changes"):
        clean_exp = edited_exp.dropna(subset=["Category"]).copy()
        clean_exp["Date"] = clean_exp["Date"].astype(str)
        requests.post(URL, json={"sheet": "exp", "rows": [exp_cols] + clean_exp[exp_cols].values.tolist()})
        st.rerun()

st.divider()
u1, u2, u3 = st.tabs(["WhatsApp Reminders", "Visual Charts", "Backup & Export"])

with u1:
    if sls.empty:
        st.info("No retail shop orders recorded yet.")
    else:
        rem_df = sls.copy()
        rem_df["Pending"] = rem_df["Total_SP"] - rem_df["Collected"]
        due_df = rem_df.groupby("Shop", as_index=False)["Pending"].sum()
        due_df = due_df[due_df["Pending"] > 0]
        if due_df.empty:
            st.success("All retail shops have cleared their payments!")
        else:
            sel_shop = st.selectbox("Select Shop for Reminder", due_df["Shop"].tolist(), key="wa_shop")
            due_amt = due_df.loc[due_df["Shop"] == sel_shop, "Pending"].values[0]
            msg = f"Hello {sel_shop},\nGreetings from Alpha Crown Traders! Your current pending payment balance is Rs {due_amt:,.0f}. Kindly arrange the payment at your earliest convenience. Thank you!"
            st.code(msg, language=None)

with u2:
    ch1, ch2 = st.columns(2)
    with ch1:
        st.subheader("Top Selling Products (Qty)")
        if not f_sls.empty:
            prod_chart = f_sls[f_sls["Product"] != "Credit Payment"].groupby("Product")["Qty"].sum()
            if not prod_chart.empty: st.bar_chart(prod_chart)
    with ch2:
        st.subheader("Expenses by Category (Rs)")
        if not f_exp.empty:
            st.bar_chart(f_exp.groupby("Category")["Amount"].sum())

with u3:
    b1, b2, b3 = st.columns(3)
    b1.download_button("Download Stock CSV", stk.to_csv(index=False).encode("utf-8"), f"stock_{date.today()}.csv", "text/csv")
    b2.download_button("Download Sales CSV", sls.to_csv(index=False).encode("utf-8"), f"sales_{date.today()}.csv", "text/csv")
    b3.download_button("Download Expenses CSV", exp.to_csv(index=False).encode("utf-8"), f"expenses_{date.today()}.csv", "text/csv")
