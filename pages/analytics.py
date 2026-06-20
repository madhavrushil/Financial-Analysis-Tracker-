import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import sys

# Add root folder to sys.path to enable importing local modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database

st.title("📈 Analytics Dashboard")
st.markdown("Interactive charts and visual insights into your income, expenses, and savings habits.")

currency = st.session_state.currency
theme = st.session_state.theme

# Theme-based Plotly styling constants
if theme == "Dark":
    plotly_template = "plotly_dark"
    grid_color = "#334155"
    text_color = "#F8FAFC"
    paper_bg = "rgba(0,0,0,0)"  # Transparent to blend with glassmorphism
    plot_bg = "rgba(0,0,0,0)"
else:
    plotly_template = "plotly_white"
    grid_color = "#E2E8F0"
    text_color = "#0F172A"
    paper_bg = "rgba(0,0,0,0)"
    plot_bg = "rgba(0,0,0,0)"

# Fetch data
df_all = database.get_all_transactions()

if df_all.empty:
    st.info("No transaction data available to plot. Start adding records first!")
    st.stop()

# Parse dates
df_all['date_parsed'] = pd.to_datetime(df_all['date'])
df_all['month'] = df_all['date_parsed'].dt.strftime("%Y-%m")
df_all = df_all.sort_values('date_parsed')

# Filter Selection
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.subheader("🔍 Filter Visualizations")
time_filter = st.selectbox("Analyze Timeframe", ["All Time", "Last 12 Months", "Last 6 Months"])
st.markdown('</div>', unsafe_allow_html=True)

# Apply timeframe filters
today = pd.Timestamp.now()
if time_filter == "Last 12 Months":
    df_filtered = df_all[df_all['date_parsed'] >= (today - pd.DateOffset(months=12))]
elif time_filter == "Last 6 Months":
    df_filtered = df_all[df_all['date_parsed'] >= (today - pd.DateOffset(months=6))]
else:
    df_filtered = df_all.copy()

if df_filtered.empty:
    st.warning("No data found for the selected timeframe.")
    st.stop()

# Group monthly data
monthly_summary = df_filtered.groupby(['month', 'type'])['amount'].sum().unstack(fill_value=0.0).reset_index()
if 'Income' not in monthly_summary.columns:
    monthly_summary['Income'] = 0.0
if 'Expense' not in monthly_summary.columns:
    monthly_summary['Expense'] = 0.0
monthly_summary['Savings'] = monthly_summary['Income'] - monthly_summary['Expense']

# ==================== CHART 1: INCOME VS EXPENSE (BAR) ====================
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.markdown('<div class="glass-title">📊 Income vs Expense Monthly Trends</div>', unsafe_allow_html=True)

fig1 = go.Figure()
fig1.add_trace(go.Bar(
    x=monthly_summary['month'],
    y=monthly_summary['Income'],
    name='Income',
    marker_color='#10B981', # Emerald
    opacity=0.85
))
fig1.add_trace(go.Bar(
    x=monthly_summary['month'],
    y=monthly_summary['Expense'],
    name='Expense',
    marker_color='#EF4444', # Red
    opacity=0.85
))

fig1.update_layout(
    template=plotly_template,
    paper_bgcolor=paper_bg,
    plot_bgcolor=plot_bg,
    barmode='group',
    margin=dict(l=40, r=40, t=20, b=40),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    font=dict(color=text_color),
    yaxis=dict(gridcolor=grid_color, title="Amount"),
    xaxis=dict(title="Month")
)
st.plotly_chart(fig1, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)


col_left, col_right = st.columns(2)

# ==================== CHART 2: EXPENSE PIE CHART ====================
with col_left:
    st.markdown('<div class="glass-box" style="height: 100%;">', unsafe_allow_html=True)
    st.markdown('<div class="glass-title">🍰 Expense Distribution by Category</div>', unsafe_allow_html=True)
    
    df_expenses = df_filtered[df_filtered['type'] == 'Expense']
    
    if df_expenses.empty:
        st.info("No expense data available to display in Pie chart.")
    else:
        cat_expenses = df_expenses.groupby('category')['amount'].sum().reset_index()
        
        # Elegant customized color scale
        pie_colors = ['#6366F1', '#10B981', '#F59E0B', '#EF4444', '#EC4899', '#3B82F6', '#8B5CF6', '#14B8A6']
        
        fig2 = px.pie(
            cat_expenses, 
            values='amount', 
            names='category',
            hole=0.4,
            color_discrete_sequence=pie_colors
        )
        fig2.update_traces(
            textinfo='percent+label',
            textposition='inside',
            marker=dict(line=dict(color=grid_color, width=1))
        )
        fig2.update_layout(
            template=plotly_template,
            paper_bgcolor=paper_bg,
            plot_bgcolor=plot_bg,
            margin=dict(l=20, r=20, t=20, b=20),
            showlegend=False,
            font=dict(color=text_color)
        )
        st.plotly_chart(fig2, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ==================== CHART 3: CATEGORY-WISE EXPENSE ANALYSIS ====================
with col_right:
    st.markdown('<div class="glass-box" style="height: 100%;">', unsafe_allow_html=True)
    st.markdown('<div class="glass-title">🏷️ Category-wise Expense Comparison</div>', unsafe_allow_html=True)
    
    if df_expenses.empty:
        st.info("No expense data available to analyze.")
    else:
        cat_expenses_sorted = df_expenses.groupby('category')['amount'].sum().reset_index().sort_values('amount', ascending=True)
        
        fig3 = px.bar(
            cat_expenses_sorted,
            x='amount',
            y='category',
            orientation='h',
            labels={'amount': 'Total Spent', 'category': 'Category'},
            color='amount',
            color_continuous_scale=px.colors.sequential.Sunset if theme == "Dark" else px.colors.sequential.Viridis
        )
        fig3.update_layout(
            template=plotly_template,
            paper_bgcolor=paper_bg,
            plot_bgcolor=plot_bg,
            margin=dict(l=20, r=20, t=20, b=20),
            font=dict(color=text_color),
            xaxis=dict(gridcolor=grid_color),
            yaxis=dict(gridcolor=grid_color),
            coloraxis_showscale=False
        )
        st.plotly_chart(fig3, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ==================== CHART 4: MONTHLY SPENDING TREND (LINE) ====================
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.markdown('<div class="glass-title">📈 Monthly Spending Trend</div>', unsafe_allow_html=True)

fig4 = go.Figure()
fig4.add_trace(go.Scatter(
    x=monthly_summary['month'],
    y=monthly_summary['Expense'],
    mode='lines+markers',
    name='Expenses',
    line=dict(color='#EF4444', width=3, shape='spline'),
    marker=dict(size=8, color='#B91C1C'),
    fill='tozeroy',
    fillcolor='rgba(239, 68, 68, 0.08)'  # Subtle red glow
))

fig4.update_layout(
    template=plotly_template,
    paper_bgcolor=paper_bg,
    plot_bgcolor=plot_bg,
    margin=dict(l=40, r=40, t=20, b=40),
    font=dict(color=text_color),
    yaxis=dict(gridcolor=grid_color, title="Expense Amount"),
    xaxis=dict(title="Month")
)
st.plotly_chart(fig4, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)

# ==================== CHART 5: SAVINGS TREND CHART (AREA) ====================
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.markdown('<div class="glass-title">💰 Monthly Savings Accumulation Trend</div>', unsafe_allow_html=True)

fig5 = go.Figure()
fig5.add_trace(go.Scatter(
    x=monthly_summary['month'],
    y=monthly_summary['Savings'],
    mode='lines+markers',
    name='Net Savings',
    line=dict(color='#3B82F6', width=3, shape='spline'), # Indigo blue
    marker=dict(size=8, color='#1D4ED8'),
    fill='tozeroy',
    fillcolor='rgba(59, 130, 246, 0.08)'  # Subtle blue glow
))

# Draw zero line for visual baseline comparison (savings vs deficits)
fig5.add_hline(y=0, line_dash="dash", line_color=grid_color, annotation_text="Baseline (Zero Savings)")

fig5.update_layout(
    template=plotly_template,
    paper_bgcolor=paper_bg,
    plot_bgcolor=plot_bg,
    margin=dict(l=40, r=40, t=20, b=40),
    font=dict(color=text_color),
    yaxis=dict(gridcolor=grid_color, title="Savings Amount"),
    xaxis=dict(title="Month")
)
st.plotly_chart(fig5, use_container_width=True)
st.markdown('</div>', unsafe_allow_html=True)
