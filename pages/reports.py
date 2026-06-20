import streamlit as st
import pandas as pd
from datetime import datetime
import io
import os
import sys
from fpdf import FPDF

# Add root folder to sys.path to enable importing local modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database

st.title("📋 Financial Reports")
st.markdown("Inspect granular financial records, generate monthly reports, and download data as Excel or PDF.")

currency = st.session_state.currency
username = st.session_state.username

# Fetch dates for dropdown list
all_df = database.get_all_transactions()

if all_df.empty:
    st.info("No transaction data available. Add transactions to see report logs.")
    st.stop()

all_df['date_parsed'] = pd.to_datetime(all_df['date'])
all_df['month'] = all_df['date_parsed'].dt.strftime("%Y-%m")
available_months = ["All Time"] + sorted(list(all_df['month'].unique()), reverse=True)

# Select report range
st.markdown('<div class="glass-box">', unsafe_allow_html=True)
st.subheader("🔍 Select Report Scope")
selected_range = st.selectbox("Select Report Target Month", available_months)
st.markdown('</div>', unsafe_allow_html=True)

# Filter Data based on selection
if selected_range == "All Time":
    df_filtered = all_df.copy()
    report_title = "Overall Financial Summary Report"
else:
    df_filtered = all_df[all_df['month'] == selected_range]
    dt_obj = datetime.strptime(selected_range, "%Y-%m")
    report_title = f"Financial Summary Report - {dt_obj.strftime('%B %Y')}"

# Segregate incomes and expenses
df_income = df_filtered[df_filtered['type'] == 'Income'][['date', 'category', 'amount', 'description']].sort_values('date', ascending=False)
df_expense = df_filtered[df_filtered['type'] == 'Expense'][['date', 'category', 'amount', 'description']].sort_values('date', ascending=False)

# Aggregates
total_income = df_filtered[df_filtered['type'] == 'Income']['amount'].sum()
total_expense = df_filtered[df_filtered['type'] == 'Expense']['amount'].sum()
total_savings = total_income - total_expense

# Budget utilization info
budget_limit = 0.0
budget_util_str = "N/A"
if selected_range != "All Time":
    budget_limit = database.get_budget(selected_range) or 0.0
    if budget_limit > 0:
        util_pct = (total_expense / budget_limit) * 100
        budget_util_str = f"{util_pct:.1f}%"
else:
    # Average budget limit
    all_budgets = database.get_all_budgets()
    if not all_budgets.empty:
        budget_limit = all_budgets['budget_limit'].mean()
        budget_util_str = "Multi-month Average"

# Present summary metrics
st.markdown(
    f"""
    <div class="kpi-container">
        <div class="kpi-card income">
            <h3>Report Income</h3>
            <div class="value">{currency}{total_income:,.2f}</div>
        </div>
        <div class="kpi-card expense">
            <h3>Report Expenses</h3>
            <div class="value">{currency}{total_expense:,.2f}</div>
        </div>
        <div class="kpi-card savings">
            <h3>Report Savings</h3>
            <div class="value">{currency}{total_savings:,.2f}</div>
        </div>
        <div class="kpi-card budget">
            <h3>Budget Limit</h3>
            <div class="value">{currency}{budget_limit:,.2f}</div>
            <div class="delta" style="color:#94A3B8;">Utilization: {budget_util_str}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# Export buttons row
col_ex1, col_ex2 = st.columns(2)

# ==================== EXCEL GENERATION ====================
with col_ex1:
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
        # Write Income sheet
        if not df_income.empty:
            df_income.to_excel(writer, sheet_name='Incomes', index=False)
        else:
            pd.DataFrame([["No records"]], columns=["Status"]).to_excel(writer, sheet_name='Incomes', index=False)
            
        # Write Expense sheet
        if not df_expense.empty:
            df_expense.to_excel(writer, sheet_name='Expenses', index=False)
        else:
            pd.DataFrame([["No records"]], columns=["Status"]).to_excel(writer, sheet_name='Expenses', index=False)
            
        # Write Savings Sheet
        savings_summary = df_filtered.groupby(['month', 'type'])['amount'].sum().unstack(fill_value=0.0).reset_index()
        if 'Income' not in savings_summary.columns:
            savings_summary['Income'] = 0.0
        if 'Expense' not in savings_summary.columns:
            savings_summary['Expense'] = 0.0
        savings_summary['Savings'] = savings_summary['Income'] - savings_summary['Expense']
        savings_summary.to_excel(writer, sheet_name='Savings Summary', index=False)
        
    excel_buffer.seek(0)
    
    st.download_button(
        label="📥 Export Report to Excel",
        data=excel_buffer,
        file_name=f"FinVue_Report_{selected_range}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )

# ==================== PDF GENERATION ====================
class ReportPDF(FPDF):
    def header(self):
        self.set_font("helvetica", "B", 14)
        self.set_text_color(79, 70, 229) # Indigo
        self.cell(0, 10, "FinVue Financial Intelligence", ln=1, align="L")
        self.set_draw_color(226, 232, 240)
        self.line(10, 20, 200, 20)
        self.ln(5)
        
    def footer(self):
        self.set_y(-15)
        self.set_font("helvetica", "I", 8)
        self.set_text_color(148, 163, 184) # Slate-400
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

def build_pdf_report():
    pdf = ReportPDF()
    pdf.alias_nb_pages()
    pdf.add_page()
    
    # Title Section
    pdf.set_font("helvetica", "B", 16)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 12, report_title, ln=1)
    
    # Meta Section
    pdf.set_font("helvetica", size=10)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(0, 6, f"Client Name: {username}", ln=1)
    pdf.cell(0, 6, f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=1)
    pdf.ln(8)
    
    # Aggregates KPI Box
    pdf.set_fill_color(248, 250, 252) # Light slate box
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(10, pdf.get_y(), 190, 25, "FD")
    
    pdf.set_y(pdf.get_y() + 3)
    pdf.set_font("helvetica", "B", 10)
    pdf.set_text_color(100, 116, 139)
    
    # Print headers inside box
    pdf.cell(47, 5, "Total Income", align="C")
    pdf.cell(47, 5, "Total Expenses", align="C")
    pdf.cell(47, 5, "Net Savings", align="C")
    pdf.cell(47, 5, "Budget Limit", align="C", ln=1)
    
    # Print Values
    pdf.set_font("helvetica", "B", 12)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(47, 10, f"{currency}{total_income:,.2f}", align="C")
    pdf.cell(47, 10, f"{currency}{total_expense:,.2f}", align="C")
    pdf.cell(47, 10, f"{currency}{total_savings:,.2f}", align="C")
    pdf.cell(47, 10, f"{currency}{budget_limit:,.2f}", align="C", ln=1)
    pdf.ln(12)
    
    # Detailed Tables: Expenses
    pdf.set_font("helvetica", "B", 12)
    pdf.set_text_color(239, 68, 68) # Red for expenses
    pdf.cell(0, 10, "1. Expense Transactions Breakdown", ln=1)
    pdf.set_font("helvetica", size=9)
    pdf.set_text_color(15, 23, 42)
    
    if df_expense.empty:
        pdf.cell(0, 10, "No expense transactions recorded in this scope.", ln=1)
    else:
        with pdf.table(col_widths=(25, 45, 30, 90)) as table:
            # Header
            hdr = table.row()
            hdr.cell("Date")
            hdr.cell("Category")
            hdr.cell(f"Amount ({currency})")
            hdr.cell("Description")
            
            # Content
            for _, row in df_expense.head(50).iterrows(): # Cap at 50 to avoid infinite pages
                r = table.row()
                r.cell(str(row['date']))
                r.cell(str(row['category']))
                r.cell(f"{row['amount']:,.2f}")
                r.cell(str(row['description'] or ""))
                
        if len(df_expense) > 50:
            pdf.set_font("helvetica", "I", 8)
            pdf.cell(0, 6, "* Showing top 50 records. Export to Excel to view full history.", ln=1)
            
    pdf.ln(8)
    
    # Detailed Tables: Incomes
    pdf.set_font("helvetica", "B", 12)
    pdf.set_text_color(16, 185, 129) # Green for Incomes
    pdf.cell(0, 10, "2. Income Transactions Breakdown", ln=1)
    pdf.set_font("helvetica", size=9)
    pdf.set_text_color(15, 23, 42)
    
    if df_income.empty:
        pdf.cell(0, 10, "No income transactions recorded in this scope.", ln=1)
    else:
        with pdf.table(col_widths=(25, 45, 30, 90)) as table:
            # Header
            hdr = table.row()
            hdr.cell("Date")
            hdr.cell("Category")
            hdr.cell(f"Amount ({currency})")
            hdr.cell("Description")
            
            # Content
            for _, row in df_income.head(50).iterrows():
                r = table.row()
                r.cell(str(row['date']))
                r.cell(str(row['category']))
                r.cell(f"{row['amount']:,.2f}")
                r.cell(str(row['description'] or ""))
                
        if len(df_income) > 50:
            pdf.set_font("helvetica", "I", 8)
            pdf.cell(0, 6, "* Showing top 50 records. Export to Excel to view full history.", ln=1)
            
    return pdf.output()

with col_ex2:
    try:
        pdf_data = build_pdf_report()
        st.download_button(
            label="📥 Export Report to PDF",
            data=pdf_data,
            file_name=f"FinVue_Report_{selected_range}.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    except Exception as e:
        st.button("⚠️ PDF Export Error", disabled=True, use_container_width=True)
        st.error(f"Error compiling PDF: {e}")

st.divider()

# Tabular Display on Screen
tab_exp, tab_inc = st.tabs(["🔴 Detailed Expenses", "🟢 Detailed Incomes"])

with tab_exp:
    st.subheader("Expense Breakdown Table")
    if df_expense.empty:
        st.info("No expenses found.")
    else:
        disp_exp = df_expense.copy()
        disp_exp['amount'] = disp_exp['amount'].apply(lambda x: f"{currency}{x:,.2f}")
        disp_exp.columns = ['Date', 'Category', 'Amount', 'Description']
        st.dataframe(disp_exp, use_container_width=True, hide_index=True)
        
with tab_inc:
    st.subheader("Income Breakdown Table")
    if df_income.empty:
        st.info("No incomes found.")
    else:
        disp_inc = df_income.copy()
        disp_inc['amount'] = disp_inc['amount'].apply(lambda x: f"{currency}{x:,.2f}")
        disp_inc.columns = ['Date', 'Category', 'Amount', 'Description']
        st.dataframe(disp_inc, use_container_width=True, hide_index=True)
