import streamlit as st
import pandas as pd
from datetime import datetime
import os
import sys

# Add root folder to sys.path to enable importing local modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database
from models import prediction_model

# Page Header
st.title("📊 Financial Dashboard")
st.markdown("Real-time summary of your incomes, expenses, budgets, and overall financial status.")

# Get current month info
today = datetime.today()
current_month_str = today.strftime("%Y-%m")
current_month_name = today.strftime("%B %Y")

# Load data
df_all = database.get_all_transactions()
budget_limit = database.get_budget(current_month_str) or 0.0

if df_all.empty:
    st.info("👋 Welcome to FinVue! Your database is currently empty. Go to **Settings** to seed sample data or start entering transactions in the **Add Transaction** page.")
    st.stop()

# Parse dates in pandas
df_all['date_parsed'] = pd.to_datetime(df_all['date'])
df_all['month'] = df_all['date_parsed'].dt.strftime("%Y-%m")

# Current Month Data
df_current = df_all[df_all['month'] == current_month_str]

# Calculate Current Month aggregates
current_income = df_current[df_current['type'] == 'Income']['amount'].sum()
current_expense = df_current[df_current['type'] == 'Expense']['amount'].sum()
current_savings = current_income - current_expense

# Calculate Lifetime aggregates
lifetime_income = df_all[df_all['type'] == 'Income']['amount'].sum()
lifetime_expense = df_all[df_all['type'] == 'Expense']['amount'].sum()
lifetime_savings = lifetime_income - lifetime_expense

# Budget utilization
budget_util_pct = (current_expense / budget_limit) * 100 if budget_limit > 0 else 0
remaining_budget = budget_limit - current_expense

# Format currency
currency = st.session_state.currency

# Render custom KPI Cards using styled HTML
st.markdown(
    f"""
    <div class="kpi-container">
        <div class="kpi-card income">
            <h3>Total Income ({current_month_name})</h3>
            <div class="value">{currency}{current_income:,.2f}</div>
        </div>
        <div class="kpi-card expense">
            <h3>Total Expenses ({current_month_name})</h3>
            <div class="value">{currency}{current_expense:,.2f}</div>
        </div>
        <div class="kpi-card savings">
            <h3>Total Savings ({current_month_name})</h3>
            <div class="value">{currency}{current_savings:,.2f}</div>
        </div>
        <div class="kpi-card budget">
            <h3>Remaining Budget ({current_month_name})</h3>
            <div class="value">{currency}{remaining_budget:,.2f}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# Budget alerts
if budget_limit > 0:
    if budget_util_pct >= 100:
        st.markdown(
            f"""
            <div class="alert-banner danger">
                🚨 <strong>Critical Warning:</strong> You have exceeded your monthly budget of {currency}{budget_limit:,.2f} by <strong>{budget_util_pct - 100:.1f}%</strong>. High risk of savings erosion.
            </div>
            """, 
            unsafe_allow_html=True
        )
    elif budget_util_pct >= 80:
        st.markdown(
            f"""
            <div class="alert-banner warning">
                ⚠️ <strong>Budget Alert:</strong> You have consumed <strong>{budget_util_pct:.1f}%</strong> of your monthly budget limit ({currency}{budget_limit:,.2f}). Remaining balance is {currency}{remaining_budget:,.2f}.
            </div>
            """, 
            unsafe_allow_html=True
        )
else:
    st.info(f"🎯 **Budget limit not set for {current_month_name}.** Head over to the **Budget Tracker** page to set a limit and safeguard your expenses.")

# Layout for Health Score and Recommendations
col_left, col_right = st.columns([1, 2])

with col_left:
    st.markdown('<div class="glass-box" style="height: 100%;">', unsafe_allow_html=True)
    st.markdown('<div class="glass-title">🩺 Health Analytics</div>', unsafe_allow_html=True)
    
    score, status = prediction_model.calculate_financial_health_score()
    
    # Render circular gauge for Health Score
    st.markdown(
        f"""
        <div class="health-score-container">
            <div class="score-circle">
                <span class="score-val">{score}</span>
            </div>
            <h4 style="margin: 0; color: #6366F1; font-weight: 700;">Financial Health Score</h4>
            <p style="margin: 10px 0 0 0; font-size: 0.9rem; font-weight: 500;">{status}</p>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.markdown('</div>', unsafe_allow_html=True)

with col_right:
    st.markdown('<div class="glass-box" style="height: 100%;">', unsafe_allow_html=True)
    st.markdown('<div class="glass-title">🤖 AI Smart Savings Suggestions</div>', unsafe_allow_html=True)
    
    recs = prediction_model.get_smart_recommendations()
    for rec in recs:
        st.markdown(f'<div class="rec-card">{rec}</div>', unsafe_allow_html=True)
        
    st.markdown('</div>', unsafe_allow_html=True)

# Secondary Section: Budget Utilization Meter & Recent Activities
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.markdown('<div class="glass-title">🎯 Monthly Budget Allocation Tracker</div>', unsafe_allow_html=True)

if budget_limit > 0:
    progress_val = min(1.0, max(0.0, current_expense / budget_limit))
    st.progress(progress_val)
    st.markdown(
        f"""
        <div style="display: flex; justify-content: space-between; font-size: 0.85rem; margin-top: 5px;">
            <span>Spent: {currency}{current_expense:,.2f} ({budget_util_pct:.1f}%)</span>
            <span>Budget Limit: {currency}{budget_limit:,.2f}</span>
        </div>
        """,
        unsafe_allow_html=True
    )
else:
    st.write("No budget configured for this month.")

st.markdown('</div>', unsafe_allow_html=True)

# Recent Transactions Table
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.markdown('<div class="glass-title">💸 Recent Transactions (Top 5)</div>', unsafe_allow_html=True)

if not df_all.empty:
    recent_tx = df_all.head(5)[['date', 'type', 'category', 'amount', 'description']]
    # Format and present nicely
    recent_tx.columns = ['Date', 'Type', 'Category', 'Amount', 'Description']
    # Add currency symbol to amount
    recent_tx['Amount'] = recent_tx['Amount'].apply(lambda x: f"{currency}{x:,.2f}")
    st.dataframe(recent_tx, use_container_width=True, hide_index=True)
else:
    st.write("No transactions recorded yet.")

st.markdown('</div>', unsafe_allow_html=True)
