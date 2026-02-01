import streamlit as st
import pandas as pd
import json
import plotly.graph_objects as go

# --- CONFIGURATION & TAX CONSTANTS ---
st.set_page_config(page_title="Wealth Planner", layout="wide")

TAX_BANDS = {
    "Scottish": {"threshold": 43663, "higher_rate": 0.42, "basic_rate": 0.20},
    "English/Welsh": {"threshold": 50270, "higher_rate": 0.40, "basic_rate": 0.20}
}

# --- SESSION STATE INITIALIZATION ---
if 'data' not in st.session_state:
    st.session_state.data = None

# --- HELPER FUNCTIONS ---
def save_data(data):
    return json.dumps(data, indent=4)

def load_data(uploaded_file):
    return json.load(uploaded_file)

# --- SIDEBAR: IMPORT/EXPORT ---
with st.sidebar:
    st.header("💾 Data Management")
    uploaded_file = st.file_uploader("Import Profile (JSON)", type="json")
    if uploaded_file:
        st.session_state.data = load_data(uploaded_file)
        st.success("Profile Loaded!")

    if st.session_state.data:
        st.download_button(
            label="Export Profile (JSON)",
            data=save_data(st.session_state.data),
            file_name="my_wealth_planner.json",
            mime="application/json"
        )
        if st.button("Reset / New Profile"):
            st.session_state.data = None
            st.rerun()

# --- MAIN UI ---
st.title("💰 Payslip & Wealth Analyzer")

if not st.session_state.data:
    st.info("No profile detected. Please fill out the form below or upload a saved profile in the sidebar.")
    
    with st.form("setup_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("1. Identity & Tax")
            tax_regime = st.selectbox("Tax Jurisdiction", ["Scottish", "English/Welsh"])
            current_age = st.number_input("Current Age", min_value=18, max_value=80, value=35)
            retire_age = st.number_input("Target Retirement Age", min_value=18, max_value=80, value=55)
            ni_years = st.number_input("Current Full NI Years", 0, 35, 15)
            
            st.subheader("2. Current Assets")
            has_isa = st.checkbox("Do you have an ISA?")
            isa_val = st.number_input("Current ISA Balance (£)", value=0.0) if has_isa else 0.0
            
            has_pension = st.checkbox("Do you have a Pension?")
            pen_val = st.number_input("Current Pension Balance (£)", value=0.0) if has_pension else 0.0
            avc_pct = st.number_input("Your Monthly AVC (%)", 0.0, 100.0, 0.0)
            
        with col2:
            st.subheader("3. Current Month Data")
            taxable_ytd = st.number_input("Taxable Pay YTD (£)", value=0.0)
            net_pay = st.number_input("Net Pay this Month (£)", value=0.0)
            basic_sal = st.number_input("Monthly Basic Salary (£)", value=0.0)
            
            st.subheader("4. Property & Debt")
            house_val = st.number_input("Current House Value (£)", value=0.0)
            mort_bal = st.number_input("Mortgage Balance (£)", value=0.0)
            mort_int = st.number_input("Mortgage Interest Rate (%)", 0.0, 15.0, 4.5)
            
        submitted = st.form_submit_button("Generate Analysis")
        if submitted:
            st.session_state.data = {
                "tax_regime": tax_regime, "current_age": current_age, "retire_age": retire_age,
                "ni_years": ni_years, "isa_val": isa_val, "pen_val": pen_val, "avc_pct": avc_pct,
                "taxable_ytd": taxable_ytd, "net_pay": net_pay, "basic_sal": basic_sal,
                "house_val": house_val, "mort_bal": mort_bal, "mort_int": mort_int
            }
            st.rerun()

else:
    # --- ANALYSIS LOGIC ---
    d = st.session_state.data
    regime = TAX_BANDS[d['tax_regime']]
    
    # 1. Tax Trap Check
    st.subheader("🛡️ Tax Efficiency Dashboard")
    t_col1, t_col2 = st.columns([2, 1])
    
    with t_col1:
        progress = min(d['taxable_ytd'] / regime['threshold'], 1.0)
        st.progress(progress)
        remaining = max(0.0, regime['threshold'] - d['taxable_ytd'])
        if d['taxable_ytd'] > regime['threshold']:
            st.error(f"You are £{d['taxable_ytd'] - regime['threshold']:,.2f} over the Higher Rate threshold!")
        else:
            st.success(f"You have £{remaining:,.2f} remaining before the {regime['higher_rate']*100}% tax bracket.")

    # 2. Wealth Projection Simulation
    years = d['retire_age'] - d['current_age']
    
    # Simple Projection
    chart_data = []
    curr_isa = d['isa_val']
    curr_pen = d['pen_val']
    curr_mort = d['mort_bal']
    
    monthly_pen_in = d['basic_sal'] * ((d['avc_pct'] + 12) / 100) # Assuming 12% auto-enrol total
    
    for y in range(years + 1):
        age = d['current_age'] + y
        chart_data.append({
            "Age": age,
            "ISA": curr_isa,
            "Pension": curr_pen,
            "Mortgage": curr_mort
        })
        # Yearly compound (7% growth, monthly contribs)
        for _ in range(12):
            curr_isa = curr_isa * (1 + 0.07/12)
            curr_pen = (curr_pen + monthly_pen_in) * (1 + 0.07/12)
            if curr_mort > 0:
                interest = curr_mort * (d['mort_int']/100/12)
                # Assuming basic payment covers interest + some principal
                curr_mort = max(0, curr_mort - (d['basic_sal']*0.15 - interest))

    df = pd.DataFrame(chart_data)

    # 3. Charting
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['Age'], y=df['ISA'], name='ISA (Liquid)', fill='tozeroy'))
    fig.add_trace(go.Scatter(x=df['Age'], y=df['Pension'], name='Pension (Locked)', fill='tonexty'))
    fig.add_trace(go.Scatter(x=df['Age'], y=df['Mortgage'], name='Mortgage Debt', line=dict(dash='dash')))
    
    st.plotly_chart(fig, use_container_width=True)

    # 4. State Pension
    total_ni = min(35, d['ni_years'] + years)
    est_sp = (total_ni / 35) * 11973
    
    m1, m2, m3 = st.columns(3)
    m1.metric("Projected Total Wealth", f"£{df.iloc[-1]['ISA'] + df.iloc[-1]['Pension']:,.0f}")
    m2.metric("Est. State Pension", f"£{est_sp:,.0f}/yr")
    m3.metric("NI Years at Retire", f"{total_ni}/35")