import streamlit as st
import pandas as pd
import json
import plotly.graph_objects as go

# --- PAGE CONFIG ---
st.set_page_config(page_title="Wealth Analyzer", layout="wide")

# --- TAX CONSTANTS (2025/26 Estimates) ---
TAX_DATA = {
    "Scottish": {"threshold": 43663, "higher_rate": 0.42, "relief_reclaim": 0.22},
    "English/Welsh": {"threshold": 50270, "higher_rate": 0.40, "relief_reclaim": 0.20}
}
STATE_PENSION_FULL = 11973

# --- SESSION STATE ---
if 'data' not in st.session_state:
    st.session_state.data = None

def save_profile(data):
    return json.dumps(data, indent=4)

# --- SIDEBAR: DATA PERSISTENCE ---
with st.sidebar:
    st.header("💾 Profile Management")
    uploaded_file = st.file_uploader("Import Profile (JSON)", type="json")
    if uploaded_file:
        st.session_state.data = json.load(uploaded_file)
        st.success("Profile Loaded!")
    
    if st.session_state.data:
        st.download_button(
            label="Export Current Profile",
            data=save_profile(st.session_state.data),
            file_name="wealth_profile.json",
            mime="application/json"
        )
        if st.button("Clear & Start New"):
            st.session_state.data = None
            st.rerun()

# --- INPUT FORM OR DASHBOARD ---
if not st.session_state.data:
    st.title("Setup Your Wealth Profile")
    with st.form("main_form"):
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Personal & Tax")
            tax_regime = st.selectbox("Tax Jurisdiction", ["Scottish", "English/Welsh"])
            tax_code = st.text_input("Tax Code", "S1257L")
            current_age = st.number_input("Current Age", 18, 70, 39)
            retire_age = st.number_input("Target Retirement Age", 40, 75, 52)
            ni_years = st.number_input("Current Full NI Years", 0, 35, 17)
            
            st.subheader("Current Month")
            taxable_ytd = st.number_input("Taxable Pay YTD (£)", value=0.0)
            tax_period = st.number_input("Tax Period (Month)", 1, 12, 1)
            net_pay = st.number_input("Net Pay (£)", value=0.0)
            basic_sal = st.number_input("Basic Monthly Salary (£)", value=4000.0)
            other_inc = st.number_input("Other Income (e.g. Rent) (£)", value=0.0)

        with col2:
            st.subheader("Assets & Debts")
            isa_val = st.number_input("Current ISA Value (£)", value=0.0)
            pen_val = st.number_input("Workplace Pension Value (£)", value=0.0)
            sipp_val = st.number_input("SIPP Value (£)", value=0.0)
            
            has_house = st.checkbox("Do you own a property?", value=True)
            house_val = st.number_input("House Value (£)", value=0.0) if has_house else 0.0
            mort_bal = st.number_input("Mortgage Balance (£)", value=0.0) if has_house else 0.0
            mort_rate = st.number_input("Mortgage Interest Rate (%)", 0.0, 15.0, 4.99) if has_house else 0.0
            
            st.subheader("Monthly Outgoings")
            exp_mort = st.number_input("Monthly Mortgage Payment (£)", value=0.0)
            exp_living = st.number_input("Total Living Costs (Bills/Food/Misc) (£)", value=0.0)

        st.info("Strategy Settings")
        c1, c2, c3 = st.columns(3)
        avc_pct = c1.number_input("AVC Pension %", 0, 100, 0)
        future_isa = c2.number_input("Monthly ISA Contribution (£)", value=0.0)
        future_overpay = c3.number_input("Monthly Mortgage Overpay (£)", value=0.0)

        if st.form_submit_button("Launch Dashboard"):
            st.session_state.data = {
                "tax_regime": tax_regime, "tax_code": tax_code, "current_age": current_age,
                "retire_age": retire_age, "ni_years": ni_years, "taxable_ytd": taxable_ytd,
                "tax_period": tax_period, "net_pay": net_pay, "basic_sal": basic_sal,
                "other_inc": other_inc, "isa_val": isa_val, "pen_val": pen_val,
                "sipp_val": sipp_val, "house_val": house_val, "mort_bal": mort_bal,
                "mort_rate": mort_rate, "exp_mort": exp_mort, "exp_living": exp_living,
                "avc_pct": avc_pct, "future_isa": future_isa, "future_overpay": future_overpay
            }
            st.rerun()

else:
    d = st.session_state.data
    regime = TAX_DATA[d['tax_regime']]
    
    st.title("Payslip & Wealth Analyzer")
    st.caption(f"Target Retirement: Age {d['retire_age']} | Jurisdiction: {d['tax_regime']}")

    # --- TOP ROW: TAX TRAP & CASH FLOW ---
    col_tax, col_cash = st.columns(2)

    with col_tax:
        st.subheader("🛡️ Tax Efficiency")
        over = max(0.0, d['taxable_ytd'] - regime['threshold'])
        pct_used = min(1.0, d['taxable_ytd'] / regime['threshold'])
        
        st.progress(pct_used)
        if over > 0:
            st.error(f"OVER LIMIT (+£{over:,.2f})")
            st.write(f"Higher Rate Threshold Exceeded. Every £1 earned is taxed at approx {int(regime['higher_rate']*100+11)}% (incl. NI).")
            
            with st.expander("📝 SIPP Recovery Plan", expanded=True):
                sipp_net = over * 0.8
                sipp_relief = over * 0.2
                sipp_reclaim = over * regime['relief_reclaim']
                st.write(f"**1. You Pay (Net):** £{sipp_net:,.2f}")
                st.write(f"**2. Provider Adds (20%):** £{sipp_relief:,.2f}")
                st.write(f"**3. Gross Total:** £{over:,.2f}")
                st.success(f"**4. You Claim Back via HMRC:** £{sipp_reclaim:,.2f}")
        else:
            st.success(f"SAFE (£{regime['threshold'] - d['taxable_ytd']:,.2f} remaining)")

    with col_cash:
        st.subheader("💸 Monthly Cash Flow")
        total_out = d['exp_mort'] + d['exp_living']
        allocated = d['future_isa'] + d['future_overpay']
        free_money = (d['net_pay'] + d['other_inc']) - total_out - allocated
        
        c1, c2 = st.columns(2)
        c1.metric("Net + Other Income", f"£{d['net_pay'] + d['other_inc']:,.2f}")
        c1.metric("Total Outgoings", f"£{total_out:,.2f}", delta_color="inverse")
        c2.metric("Allocated (ISA/Mort)", f"£{allocated:,.2f}")
        c2.metric("Remaining Free Money", f"£{free_money:,.2f}")

    # --- WEALTH PROJECTION ---
    st.divider()
    st.subheader("📈 Wealth Forecast")
    
    years_to_retire = d['retire_age'] - d['current_age']
    labels = [f"Age {d['current_age'] + y}" for y in range(years_to_retire + 1)]
    
    # Simulation
    pension_total = d['pen_val'] + d['sipp_val']
    isa_total = d['isa_val']
    mortgage = d['mort_bal']
    house_val = d['house_val']
    
    monthly_pen_contrib = d['basic_sal'] * ((d['avc_pct'] + 12) / 100) # 12% is assumed base
    
    d_pen, d_isa, d_equity = [], [], []
    mort_free_age = "Not yet"

    for y in range(years_to_retire + 1):
        d_pen.append(pension_total)
        d_isa.append(isa_total)
        d_equity.append(house_val - mortgage)
        
        for _ in range(12):
            pension_total = (pension_total + monthly_pen_contrib) * (1 + 0.07/12)
            isa_total = (isa_total + d['future_isa']) * (1 + 0.07/12)
            house_val = house_val * (1 + 0.02/12) # 2% house growth
            if mortgage > 0:
                interest = mortgage * (d['mort_rate']/100/12)
                principal_pay = (d['exp_mort'] + d['future_overpay']) - interest
                mortgage = max(0.0, mortgage - principal_pay)
                if mortgage == 0 and mort_free_age == "Not yet":
                    mort_free_age = f"Age {d['current_age'] + y}"

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=labels, y=d_pen, name="Pension", fill='tonexty'))
    fig.add_trace(go.Scatter(x=labels, y=d_isa, name="ISA", fill='tonexty'))
    fig.add_trace(go.Scatter(x=labels, y=d_equity, name="Property Equity", fill='tonexty'))
    st.plotly_chart(fig, use_container_width=True)

    # --- FOOTER STATS ---
    f1, f2, f3 = st.columns(3)
    f1.metric("Projected Total Wealth", f"£{pension_total + isa_total + (house_val-mortgage):,.0f}")
    f2.metric("Mortgage Free By", mort_free_age)
    
    total_ni = min(35, d['ni_years'] + years_to_retire)
    est_sp = (total_ni / 35) * STATE_PENSION_FULL
    f3.metric("Est. State Pension", f"£{est_sp:,.0f}/yr")
