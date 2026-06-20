import streamlit as st
import os
import database

# Initialize Database Schema
database.init_db()

# Set Page Config
st.set_page_config(
    page_title="FinVue - Financial Budget Analysis",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session States
if "theme" not in st.session_state:
    st.session_state.theme = "Dark"
if "currency" not in st.session_state:
    st.session_state.currency = "$"
if "username" not in st.session_state:
    st.session_state.username = "Investor"

# CSS Themes definition
def apply_custom_theme():
    theme = st.session_state.theme
    
    if theme == "Dark":
        # Professional Slate Dark Theme
        bg_color = "#0F172A"       # slate-900
        card_bg = "#1E293B"        # slate-800
        text_color = "#F8FAFC"     # slate-50
        text_muted = "#94A3B8"     # slate-400
        border_color = "#334155"   # slate-700
        primary_color = "#6366F1"  # indigo-500
        accent_color = "#10B981"   # emerald-500
        danger_color = "#EF4444"   # red-500
        warning_color = "#F59E0B"  # amber-500
        shadow = "0 10px 15px -3px rgba(0, 0, 0, 0.3), 0 4px 6px -4px rgba(0, 0, 0, 0.3)"
    else:
        # Elegant Premium Light Theme
        bg_color = "#F8FAFC"       # slate-50
        card_bg = "#FFFFFF"        # pure white
        text_color = "#0F172A"     # slate-900
        text_muted = "#64748B"     # slate-500
        border_color = "#E2E8F0"   # slate-200
        primary_color = "#4F46E5"  # indigo-600
        accent_color = "#059669"   # emerald-600
        danger_color = "#DC2626"   # red-600
        warning_color = "#D97706"  # amber-600
        shadow = "0 10px 15px -3px rgba(15, 23, 42, 0.05), 0 4px 6px -4px rgba(15, 23, 42, 0.05)"

    css = f"""
    <style>
        /* Import premium Google Font */
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');
        
        html, body, [data-testid="stAppViewContainer"] {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            background-color: {bg_color};
            color: {text_color};
        }}
        
        [data-testid="stHeader"] {{
            background-color: transparent;
        }}
        
        /* Premium Card Layout */
        .kpi-container {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
            width: 100%;
        }}
        
        .kpi-card {{
            background: {card_bg};
            padding: 1.5rem;
            border-radius: 1rem;
            border: 1px solid {border_color};
            box-shadow: {shadow};
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
        }}
        
        .kpi-card:hover {{
            transform: translateY(-5px);
            border-color: {primary_color}80;
        }}
        
        .kpi-card::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 4px;
            height: 100%;
        }}
        
        .kpi-card.income::before {{ background-color: {accent_color}; }}
        .kpi-card.expense::before {{ background-color: {danger_color}; }}
        .kpi-card.savings::before {{ background-color: {primary_color}; }}
        .kpi-card.budget::before {{ background-color: {warning_color}; }}
        
        .kpi-card h3 {{
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {text_muted};
            margin: 0 0 0.5rem 0;
            font-weight: 600;
        }}
        
        .kpi-card .value {{
            font-family: 'Outfit', sans-serif;
            font-size: 2rem;
            font-weight: 700;
            color: {text_color};
            margin: 0;
        }}
        
        .kpi-card .delta {{
            font-size: 0.8rem;
            margin-top: 0.5rem;
            display: flex;
            align-items: center;
            gap: 0.25rem;
        }}
        
        .delta.up {{ color: {accent_color}; }}
        .delta.down {{ color: {danger_color}; }}
        
        /* Modern Glassmorphic Containers */
        .glass-box {{
            background: {card_bg};
            border-radius: 1rem;
            padding: 2rem;
            border: 1px solid {border_color};
            box-shadow: {shadow};
            margin-bottom: 2rem;
        }}
        
        .glass-title {{
            font-family: 'Outfit', sans-serif;
            font-weight: 600;
            font-size: 1.25rem;
            margin-bottom: 1.25rem;
            color: {text_color};
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}
        
        /* Sidebar Styling Customizations */
        [data-testid="stSidebar"] {{
            background-color: {card_bg};
            border-right: 1px solid {border_color};
        }}
        
        /* Health Score Gauge Container */
        .health-score-container {{
            text-align: center;
            padding: 1.5rem;
            background: {card_bg};
            border-radius: 1rem;
            border: 1px solid {border_color};
            box-shadow: {shadow};
        }}
        
        .score-circle {{
            width: 120px;
            height: 120px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 1rem auto;
            border: 8px solid {border_color};
            position: relative;
        }}
        
        .score-val {{
            font-family: 'Outfit', sans-serif;
            font-size: 2.25rem;
            font-weight: 800;
            color: {text_color};
        }}
        
        /* Table enhancements */
        .dataframe {{
            width: 100% !important;
            background-color: {card_bg} !important;
            color: {text_color} !important;
            border: 1px solid {border_color} !important;
            border-radius: 0.5rem !important;
        }}
        
        /* Alert Banners */
        .alert-banner {{
            padding: 1rem 1.5rem;
            border-radius: 0.75rem;
            margin-bottom: 1rem;
            border-left: 5px solid;
            font-size: 0.95rem;
        }}
        .alert-banner.info {{
            background-color: {primary_color}15;
            border-left-color: {primary_color};
            color: {text_color};
        }}
        .alert-banner.warning {{
            background-color: {warning_color}15;
            border-left-color: {warning_color};
            color: {text_color};
        }}
        .alert-banner.danger {{
            background-color: {danger_color}15;
            border-left-color: {danger_color};
            color: {text_color};
        }}
        
        /* Recommendation Bubble */
        .rec-card {{
            background-color: {card_bg};
            border: 1px solid {border_color};
            border-left: 4px solid {primary_color};
            border-radius: 0.75rem;
            padding: 1rem 1.25rem;
            margin-bottom: 0.75rem;
            font-size: 0.92rem;
            line-height: 1.5;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

# Apply styling
apply_custom_theme()

# Shared Sidebar Content
with st.sidebar:
    st.markdown(
        f"""
        <div style="text-align: center; padding: 1rem 0;">
            <h2 style="margin: 0; font-family: 'Outfit', sans-serif; font-weight: 800; background: linear-gradient(135deg, #6366F1, #10B981); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">💎 FinVue</h2>
            <p style="margin: 5px 0 0 0; font-size: 0.85rem; color: #94A3B8;">Financial Budget Intelligence</p>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    st.divider()
    
    # User Profile Section
    st.markdown(f"**Welcome back,** {st.session_state.username} 👋")
    
    st.divider()

# Set up page configurations
dashboard_page = st.Page("pages/dashboard.py", title="Dashboard", icon="📊", default=True)
transactions_page = st.Page("pages/transactions.py", title="Add Transaction", icon="💸")
budget_page = st.Page("pages/budget.py", title="Budget Tracker", icon="🎯")
analytics_page = st.Page("pages/analytics.py", title="Analytics", icon="📈")
reports_page = st.Page("pages/reports.py", title="Reports", icon="📋")
predictions_page = st.Page("pages/predictions.py", title="AI Predictions", icon="🤖")
settings_page = st.Page("pages/settings.py", title="Settings", icon="⚙️")

# Router and navigation rendering
pg = st.navigation({
    "Main Menu": [
        dashboard_page,
        transactions_page,
        budget_page,
        analytics_page,
        reports_page,
        predictions_page,
        settings_page
    ]
})

# Execute child page
pg.run()
