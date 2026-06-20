import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import os
import sys

# Add root folder to sys.path to enable importing local modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database
from models import prediction_model

st.title("🤖 AI Predictions & Trends")
st.markdown("Machine learning forecasts of your future income, spending patterns, and projected savings.")

currency = st.session_state.currency
theme = st.session_state.theme

# Theme configurations
if theme == "Dark":
    plotly_template = "plotly_dark"
    grid_color = "#334155"
    text_color = "#F8FAFC"
    paper_bg = "rgba(0,0,0,0)"
    plot_bg = "rgba(0,0,0,0)"
else:
    plotly_template = "plotly_white"
    grid_color = "#E2E8F0"
    text_color = "#0F172A"
    paper_bg = "rgba(0,0,0,0)"
    plot_bg = "rgba(0,0,0,0)"

# Run prediction pipeline
results = prediction_model.train_and_predict()

if results['status'] == 'insufficient_data':
    st.warning(f"⚠️ **Insufficient Data:** {results['message']}")
    st.info("💡 **Tip:** Add at least 3 months of transaction records. If you are just testing, go to the **Settings** page and click **Seed 12-Month Sample Data** to automatically populate the system.")
    st.stop()

forecasts = results['forecasts']
expense_slope = results['expense_slope']
income_slope = results['income_slope']
hist_df = results['historical_data']

# Slope card indicators
st.markdown("### 📈 Directional Trend Analysis")
col_s1, col_s2 = st.columns(2)

with col_s1:
    st.markdown('<div class="kpi-card savings">', unsafe_allow_html=True)
    st.write("### Monthly Income Slope")
    arrow = "↗️" if income_slope >= 0 else "↘️"
    color = "#10B981" if income_slope >= 0 else "#EF4444"
    st.markdown(
        f"""
        <div class="value" style="color: {color};">{arrow} {currency}{abs(income_slope):,.2f}</div>
        <p style="margin: 5px 0 0 0; font-size: 0.85rem; color: #94A3B8;">
            On average, your monthly income is changing by this amount each month.
        </p>
        """,
        unsafe_allow_html=True
    )
    st.markdown('</div>', unsafe_allow_html=True)

with col_s2:
    st.markdown('<div class="kpi-card budget">', unsafe_allow_html=True)
    st.write("### Monthly Expense Slope")
    arrow = "↗️" if expense_slope > 0 else "↘️"
    # An increasing expense slope is negative for financial health, so color it red
    color = "#EF4444" if expense_slope > 0 else "#10B981"
    st.markdown(
        f"""
        <div class="value" style="color: {color};">{arrow} {currency}{abs(expense_slope):,.2f}</div>
        <p style="margin: 5px 0 0 0; font-size: 0.85rem; color: #94A3B8;">
            On average, your monthly expenses are changing by this amount each month.
        </p>
        """,
        unsafe_allow_html=True
    )
    st.markdown('</div>', unsafe_allow_html=True)

# Forecast table
st.markdown("### 🔮 3-Month Forecast Projection Table")
forecast_rows = []
for f in forecasts:
    forecast_rows.append({
        "Month": f['month'],
        "Projected Income": f"{currency}{f['predicted_income']:,.2f}",
        "Projected Expense": f"{currency}{f['predicted_expense']:,.2f}",
        "Projected Savings": f"{currency}{f['predicted_savings']:,.2f}"
    })
st.dataframe(pd.DataFrame(forecast_rows), use_container_width=True, hide_index=True)

# ==================== PLOTLY SEAMLESS FORECAST CHART ====================
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.markdown('<div class="glass-title">📊 3-Month ML Expense & Income Projections</div>', unsafe_allow_html=True)

fig = go.Figure()

# --- HISTORICAL LINES ---
fig.add_trace(go.Scatter(
    x=hist_df['month'],
    y=hist_df['Income'],
    mode='lines+markers',
    name='Historical Income',
    line=dict(color='#10B981', width=3),
    marker=dict(size=6)
))

fig.add_trace(go.Scatter(
    x=hist_df['month'],
    y=hist_df['Expense'],
    mode='lines+markers',
    name='Historical Expense',
    line=dict(color='#EF4444', width=3),
    marker=dict(size=6)
))

# --- FORECAST LINES ---
# Connect predictions to the last historical point
last_month_hist = hist_df['month'].iloc[-1]
last_inc_hist = hist_df['Income'].iloc[-1]
last_exp_hist = hist_df['Expense'].iloc[-1]

fore_months = [last_month_hist] + [f['month'] for f in forecasts]
fore_inc = [last_inc_hist] + [f['predicted_income'] for f in forecasts]
fore_exp = [last_exp_hist] + [f['predicted_expense'] for f in forecasts]

fig.add_trace(go.Scatter(
    x=fore_months,
    y=fore_inc,
    mode='lines+markers',
    name='Projected Income',
    line=dict(color='#10B981', width=2, dash='dash'),
    marker=dict(size=6, symbol='triangle-up')
))

fig.add_trace(go.Scatter(
    x=fore_months,
    y=fore_exp,
    mode='lines+markers',
    name='Projected Expense',
    line=dict(color='#EF4444', width=2, dash='dash'),
    marker=dict(size=6, symbol='triangle-down')
))

fig.update_layout(
    template=plotly_template,
    paper_bgcolor=paper_bg,
    plot_bgcolor=plot_bg,
    margin=dict(l=40, r=40, t=20, b=40),
    font=dict(color=text_color),
    yaxis=dict(gridcolor=grid_color, title="Amount"),
    xaxis=dict(title="Month")
)
st.plotly_chart(fig, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

# Smart Suggestions card layout
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.markdown('<div class="glass-title">💡 Smart Budgeting Recommendations</div>', unsafe_allow_html=True)

recs = prediction_model.get_smart_recommendations()
for rec in recs:
    st.markdown(f'<div class="rec-card">{rec}</div>', unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)
