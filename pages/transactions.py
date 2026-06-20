import streamlit as st
import pandas as pd
from datetime import datetime, date
import os
import sys

# Add root folder to sys.path to enable importing local modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database

st.title("💸 Transactions Manager")
st.markdown("Easily view, search, filter, add, edit, or delete income and expense records.")

# Define categories
INCOME_CATEGORIES = ["Salary", "Freelance", "Investment", "Miscellaneous"]
EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Education", "Miscellaneous"]
ALL_CATEGORIES = list(set(INCOME_CATEGORIES + EXPENSE_CATEGORIES))

# Fetch currency setting
currency = st.session_state.currency

# Create Tabs for different CRUD operations
tab_view, tab_add, tab_edit = st.tabs([
    "🔍 View & Filter Transactions", 
    "➕ Add New Transaction", 
    "✏️ Edit & Delete Transactions"
])

# ==================== TAB 1: VIEW & FILTER ====================
with tab_view:
    st.subheader("Filter Transactions")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        search_query = st.text_input("Search Description or Category", placeholder="e.g. Groceries", key="search_filter_input")
    with col2:
        category_options = ["All"] + ALL_CATEGORIES
        filter_cat = st.selectbox("Category Filter", category_options, key="category_filter_sel")
    with col3:
        today = date.today()
        first_day_of_year = date(today.year, 1, 1)
        date_range = st.date_input(
            "Select Date Range",
            value=(first_day_of_year, today),
            max_value=today,
            key="date_filter_input"
        )
        
    # Get filters
    start_date_str = None
    end_date_str = None
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date_str = date_range[0].strftime("%Y-%m-%d")
        end_date_str = date_range[1].strftime("%Y-%m-%d")
    elif isinstance(date_range, date):
        start_date_str = date_range.strftime("%Y-%m-%d")
        end_date_str = date_range.strftime("%Y-%m-%d")

    # Fetch filtered data
    df = database.get_all_transactions(
        start_date=start_date_str, 
        end_date=end_date_str, 
        category=filter_cat, 
        search=search_query
    )
    
    st.divider()
    
    if df.empty:
        st.info("No transactions match the selected filters.")
    else:
        st.write(f"Showing {len(df)} transactions:")
        
        display_df = df.copy()
        display_df['amount'] = display_df['amount'].apply(lambda x: f"{currency}{x:,.2f}")
        display_df.columns = ['ID', 'Date', 'Type', 'Category', 'Amount', 'Description']
        
        st.dataframe(display_df, use_container_width=True, hide_index=True)

# ==================== TAB 2: ADD TRANSACTION ====================
with tab_add:
    st.subheader("Create a New Transaction")
    
    # Initialize session state keys for resetting inputs
    if "add_amount" not in st.session_state:
        st.session_state.add_amount = 10.00
    if "add_desc" not in st.session_state:
        st.session_state.add_desc = ""

    col_type, col_date = st.columns(2)
    
    with col_type:
        tx_type = st.radio("Transaction Type", ["Income", "Expense"], horizontal=True, key="add_type_radio")
    with col_date:
        tx_date = st.date_input("Transaction Date", value=date.today(), key="add_date_input")
        
    col_cat, col_amt = st.columns(2)
    
    with col_cat:
        if tx_type == "Income":
            tx_cat = st.selectbox("Category", INCOME_CATEGORIES, key="add_cat_income_sel")
        else:
            tx_cat = st.selectbox("Category", EXPENSE_CATEGORIES, key="add_cat_expense_sel")
    with col_amt:
        tx_amount = st.number_input("Amount", min_value=0.01, value=st.session_state.add_amount, step=5.00, format="%.2f", key="add_amount_widget")
        
    tx_desc = st.text_input("Description / Notes", value=st.session_state.add_desc, placeholder="e.g. Weekly organic groceries", key="add_desc_widget")
    
    submit_btn = st.button("Submit Transaction", type="primary", use_container_width=True)
    
    if submit_btn:
        date_str = tx_date.strftime("%Y-%m-%d")
        new_id = database.add_transaction(date_str, tx_type, tx_cat, tx_amount, tx_desc)
        if new_id:
            st.success(f"Transaction added successfully with ID #{new_id}!")
            # Reset widgets state
            st.session_state.add_amount = 10.00
            st.session_state.add_desc = ""
            # Safely clear the inputs inside session_state
            if "add_amount_widget" in st.session_state:
                st.session_state.add_amount_widget = 10.00
            if "add_desc_widget" in st.session_state:
                st.session_state.add_desc_widget = ""
            st.balloons()
            st.rerun()
        else:
            st.error("Failed to add transaction. Try again.")

# ==================== TAB 3: EDIT & DELETE ====================
with tab_edit:
    st.subheader("Modify Existing Records")
    
    # Reload all transactions (no filters) for the dropdown selection
    all_df = database.get_all_transactions()
    
    if all_df.empty:
        st.info("No transaction records available to edit.")
    else:
        # Create a selectbox list for select transaction
        transaction_options = []
        for _, row in all_df.iterrows():
            item_str = f"#{row['id']} | {row['date']} | {row['type']} | {row['category']} | {currency}{row['amount']:,.2f} | {row['description'] or ''}"
            transaction_options.append((row['id'], item_str))
            
        selected_tx = st.selectbox(
            "Select transaction to edit/delete", 
            options=transaction_options,
            format_func=lambda x: x[1],
            key="edit_tx_selector"
        )
        
        if selected_tx:
            tx_id = selected_tx[0]
            tx_data = database.get_transaction_by_id(tx_id)
            
            if tx_data:
                # Load values
                loaded_date = datetime.strptime(tx_data['date'], "%Y-%m-%d").date()
                loaded_type = tx_data['type']
                loaded_cat = tx_data['category']
                loaded_amount = float(tx_data['amount'])
                loaded_desc = tx_data['description'] or ""
                
                st.divider()
                st.write(f"✏️ **Editing Transaction ID #{tx_id}**")
                
                e_col_type, e_col_date = st.columns(2)
                with e_col_type:
                    # Selecting Type triggers dynamic category list below instantly
                    e_type = st.radio("Transaction Type", ["Income", "Expense"], index=0 if loaded_type == "Income" else 1, horizontal=True, key="edit_type_radio")
                with e_col_date:
                    e_date = st.date_input("Transaction Date", value=loaded_date, key="edit_date_input")
                    
                e_col_cat, e_col_amt = st.columns(2)
                with e_col_cat:
                    if e_type == "Income":
                        avail_cats = INCOME_CATEGORIES
                    else:
                        avail_cats = EXPENSE_CATEGORIES
                        
                    # Set default index
                    try:
                        cat_index = avail_cats.index(loaded_cat)
                    except ValueError:
                        cat_index = 0
                        
                    e_cat = st.selectbox("Category", avail_cats, index=cat_index, key="edit_cat_select")
                with e_col_amt:
                    e_amount = st.number_input("Amount", min_value=0.01, value=loaded_amount, step=5.00, format="%.2f", key="edit_amount_widget")
                    
                e_desc = st.text_input("Description / Notes", value=loaded_desc, key="edit_desc_widget")
                
                col_save, col_del = st.columns(2)
                
                with col_save:
                    save_btn = st.button("Save Changes", type="primary", use_container_width=True, key="edit_save_button")
                with col_del:
                    delete_btn = st.button("⛔ Delete Record", type="secondary", use_container_width=True, key="edit_delete_button")
                    
                if save_btn:
                    updated = database.update_transaction(
                        tx_id, 
                        e_date.strftime("%Y-%m-%d"), 
                        e_type, 
                        e_cat, 
                        e_amount, 
                        e_desc
                    )
                    if updated:
                        st.success(f"Transaction ID #{tx_id} updated successfully!")
                        st.rerun()
                    else:
                        st.error("Error updating transaction.")
                        
                if delete_btn:
                    st.session_state.pending_delete_id = tx_id
                    st.rerun()
                        
        # Delete Confirmation Overlay
        if "pending_delete_id" in st.session_state and st.session_state.pending_delete_id is not None:
            del_id = st.session_state.pending_delete_id
            st.warning(f"⚠️ Are you sure you want to permanently delete transaction ID #{del_id}?")
            col_conf_yes, col_conf_no = st.columns(2)
            
            with col_conf_yes:
                if st.button("Yes, Delete", type="primary", use_container_width=True, key="confirm_del_yes"):
                    deleted = database.delete_transaction(del_id)
                    st.session_state.pending_delete_id = None
                    if deleted:
                        st.success(f"Transaction #{del_id} deleted successfully!")
                    else:
                        st.error("Failed to delete transaction.")
                    st.rerun()
                    
            with col_conf_no:
                if st.button("Cancel", use_container_width=True, key="confirm_del_no"):
                    st.session_state.pending_delete_id = None
                    st.rerun()
