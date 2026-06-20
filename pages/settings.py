import streamlit as st
import database
import os

# Render page title
st.title("⚙️ System Settings")
st.markdown("Customize your financial workspace, currency configurations, and database tools.")

# Profile & Theme Settings
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.subheader("👤 User Profile & Workspace Theme")

col1, col2 = st.columns(2)

with col1:
    username = st.text_input("Profile Display Name", value=st.session_state.username)
    currency_options = ["$", "₹", "€", "£", "¥", "₱", "Custom"]
    current_currency = st.session_state.currency
    
    if current_currency in currency_options:
        currency_index = currency_options.index(current_currency)
    else:
        currency_index = len(currency_options) - 1
        
    selected_currency = st.selectbox("Preferred Currency Symbol", currency_options, index=currency_index)
    if selected_currency == "Custom":
        custom_currency = st.text_input("Enter custom currency symbol", value=current_currency)
        new_currency = custom_currency if custom_currency else "$"
    else:
        new_currency = selected_currency

with col2:
    theme_options = ["Dark", "Light"]
    theme_index = theme_options.index(st.session_state.theme)
    new_theme = st.selectbox("Application Theme", theme_options, index=theme_index)
    
    st.markdown(
        f"""
        <div style="padding: 10px; margin-top: 25px; border-radius: 8px; border: 1px solid #33415520; font-size: 0.85rem;">
            <strong>Theme Description:</strong><br/>
            - <strong>Dark Mode:</strong> High contrast, eye-comfort slate theme designed for low-light environments.<br/>
            - <strong>Light Mode:</strong> Crisp, clean, minimalist design tailored for presentations and daylight workspaces.
        </div>
        """,
        unsafe_allow_html=True
    )

if st.button("Save Profile Settings", type="primary"):
    st.session_state.username = username
    st.session_state.currency = new_currency
    st.session_state.theme = new_theme
    st.success("Profile preferences saved successfully! Page reloading...")
    st.rerun()

st.markdown('</div>', unsafe_allow_html=True)

# Database Administration
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.subheader("🗄️ Database Administration & Utilities")

# Statistics
conn = database.get_connection()
cursor = conn.cursor()
cursor.execute("SELECT COUNT(*) FROM transactions")
tx_count = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM budget")
bg_count = cursor.fetchone()[0]
conn.close()

st.markdown(
    f"""
    **Current Database Stats:**
    - **Transaction Records:** {tx_count}
    - **Configured Budgets:** {bg_count}
    - **Storage Location:** `{database.DB_PATH}`
    """
)

st.divider()

col_btn1, col_btn2 = st.columns(2)

with col_btn1:
    st.markdown("#### 🧪 Sample Seeding")
    st.write("Populate your workspace with a 12-month synthetic transaction history for modeling, charting, and predictions.")
    if st.button("Seed 12-Month Sample Data", use_container_width=True):
        # First clear database to avoid doubling up
        database.clear_database()
        database.seed_database_if_empty()
        st.success("Database successfully re-seeded with 12 months of synthetic history!")
        st.rerun()

with col_btn2:
    st.markdown("#### ⚠️ Reset Workspace")
    st.write("Permanently delete all transaction records and budget entries. This action is irreversible.")
    if st.button("Reset Database (Clear All)", type="secondary", use_container_width=True):
        database.clear_database()
        st.warning("Database has been completely cleared.")
        st.rerun()

st.markdown('</div>', unsafe_allow_html=True)
