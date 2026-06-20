import streamlit as st
import pandas as pd
from datetime import datetime
import os
import sys

# Add root folder to sys.path to enable importing local modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database

st.title("🎯 Budget Tracker")
st.markdown("Set spending targets, monitor utilization levels, and receive smart alerts when limits are breached.")

currency = st.session_state.currency

# Fetch all transaction months to populate selections
all_df = database.get_all_transactions()
if not all_df.empty:
    all_df['date_parsed'] = pd.to_datetime(all_df['date'])
    all_df['month'] = all_df['date_parsed'].dt.strftime("%Y-%m")
    available_months = sorted(all_df['month'].unique(), reverse=True)
else:
    available_months = [datetime.today().strftime("%Y-%m")]

# Make sure current month is in options
current_month_str = datetime.today().strftime("%Y-%m")
if current_month_str not in available_months:
    available_months.insert(0, current_month_str)

col_sel, col_set = st.columns(2)

# ==================== COLUMN 1: SELECT MONTH & TRACK ====================
with col_sel:
    st.markdown('<div class="glass-box" style="height: 100%;">', unsafe_allow_html=True)
    st.subheader("🔍 Select Target Month")
    target_month = st.selectbox("Inspect Month", available_months, key="inspect_month_sel")
    
    # Format month name
    dt_obj = datetime.strptime(target_month, "%Y-%m")
    month_name = dt_obj.strftime("%B %Y")
    
    # Retrieve budget limit
    limit = database.get_budget(target_month) or 0.0
    
    # Retrieve expenses for this month
    if not all_df.empty:
        month_expenses = all_df[(all_df['month'] == target_month) & (all_df['type'] == 'Expense')]['amount'].sum()
    else:
        month_expenses = 0.0
        
    st.write(f"### Performance for {month_name}")
    
    if limit > 0:
        util_pct = (month_expenses / limit) * 100
        rem_budget = limit - month_expenses
        
        st.markdown(
            f"""
            - **Monthly Limit:** {currency}{limit:,.2f}
            - **Total Expenses:** {currency}{month_expenses:,.2f}
            - **Remaining Budget:** {currency}{rem_budget:,.2f}
            """
        )
        
        # Display progress bar
        progress_val = min(1.0, max(0.0, month_expenses / limit))
        st.progress(progress_val)
        st.write(f"**Budget Utilization:** {util_pct:.1f}%")
        
        # Dynamic warning alerts
        if util_pct >= 100:
            st.markdown(
                f"""
                <div class="alert-banner danger" style="margin-top: 15px;">
                    🚨 <strong>Budget Breached!</strong> You spent <strong>{currency}{month_expenses - limit:,.2f}</strong> over your set budget limit of {currency}{limit:,.2f} in {month_name}. Immediate adjustments recommended.
                </div>
                """,
                unsafe_allow_html=True
            )
        elif util_pct >= 80:
            st.markdown(
                f"""
                <div class="alert-banner warning" style="margin-top: 15px;">
                    ⚠️ <strong>Warning limit reached!</strong> You are at <strong>{util_pct:.1f}%</strong> of your budget limit. You only have {currency}{rem_budget:,.2f} remaining for discretionary spending.
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                f"""
                <div class="alert-banner info" style="margin-top: 15px;">
                    ✅ <strong>Healthy Spending:</strong> You have utilized <strong>{util_pct:.1f}%</strong> of your budget. Remaining safety buffer is {currency}{rem_budget:,.2f}. Keep it up!
                </div>
                """,
                unsafe_allow_html=True
            )
    else:
        st.warning(f"No budget limit configured for {month_name}.")
        st.write("Use the form on the right to establish a budget limit.")
        
    st.markdown('</div>', unsafe_allow_html=True)

# ==================== COLUMN 2: CONFIGURE / SET BUDGET ====================
with col_set:
    st.markdown('<div class="glass-box" style="height: 100%;">', unsafe_allow_html=True)
    st.subheader("⚙️ Configure Budget Limit")
    
    st.write("Establish or update the budget boundary for any month.")
    
    # Month selector (reactive since it is outside st.form)
    b_month = st.selectbox("Budget Month", available_months, key="b_month_sel")
    
    # Dynamically query and load limit based on b_month instantly
    current_limit = database.get_budget(b_month) or 3000.00
    b_limit = st.number_input("Budget Limit Amount", min_value=0.00, value=float(current_limit), step=100.00, format="%.2f", key="budget_limit_widget")
    
    submit_btn = st.button("Apply Budget Limit", type="primary", use_container_width=True, key="apply_budget_button")
    
    if submit_btn:
        database.set_budget(b_month, b_limit)
        st.success(f"Successfully configured budget boundary of {currency}{b_limit:,.2f} for {b_month}!")
        st.rerun()
            
    st.markdown('</div>', unsafe_allow_html=True)

# Secondary Section: All Budget Limits Overview Table
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.subheader("📋 Budget Limits Overview")

budget_df = database.get_all_budgets()

if budget_df.empty:
    st.info("No budget boundaries have been created yet.")
else:
    # Build dynamic report
    report_rows = []
    for _, row in budget_df.iterrows():
        b_mon = row['month']
        b_lim = row['budget_limit']
        
        # Calculate matching expenses
        if not all_df.empty:
            m_exp = all_df[(all_df['month'] == b_mon) & (all_df['type'] == 'Expense')]['amount'].sum()
        else:
            m_exp = 0.0
            
        rem = b_lim - m_exp
        pct = (m_exp / b_lim) * 100 if b_lim > 0 else 0
        
        report_rows.append({
            "Month": b_mon,
            "Budget Limit": b_lim,
            "Total Expenses": m_exp,
            "Remaining": rem,
            "Utilization": f"{pct:.1f}%"
        })
        
    rep_df = pd.DataFrame(report_rows)
    
    # Format currency
    rep_df['Budget Limit'] = rep_df['Budget Limit'].apply(lambda x: f"{currency}{x:,.2f}")
    rep_df['Total Expenses'] = rep_df['Total Expenses'].apply(lambda x: f"{currency}{x:,.2f}")
    rep_df['Remaining'] = rep_df['Remaining'].apply(lambda x: f"{currency}{x:,.2f}")
    
    st.dataframe(rep_df, use_container_width=True, hide_index=True)

st.markdown('</div>', unsafe_allow_html=True)
