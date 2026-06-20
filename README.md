# FinVue - Financial Budget Analysis System

FinVue is a premium, responsive, and complete personal finance intelligence application. It enables users to track incomes and expenses, establish monthly budget limits with warning alerts, visualize detailed trends, generate monthly reports, export data to Excel or PDF, and forecast future finances using machine learning.

---

## Key Features

1. **Interactive Dashboard**:
   - High-contrast visual metric cards displaying Income, Expenses, Savings, and remaining Budget.
   - Dynamic budget warning alerts (Yellow when spending exceeds 80%, Red when budget is breached).
   - Dynamic **Financial Health Score** (based on savings rate, budget discipline, and expense volatility).
   - Natural language **AI Smart Savings Suggestions** analyzing current habits.
2. **Transaction Management (CRUD)**:
   - Full Create, Read, Update, and Delete operations for both income and expenses.
   - Comprehensive filtering by category, search text, and date ranges.
3. **Budget Boundaries**:
   - Custom monthly spending caps.
   - Gauge utilization metrics and historical limit tracking.
4. **Plotly Analytics**:
   - Income vs Expense comparative charts.
   - Expense category distribution pie chart.
   - Spline-fitted monthly expense trend graphs.
   - Category-wise comparison bars.
   - Savings area charts.
5. **Comprehensive Reports**:
   - Monthly and lifetime summary reporting sheets.
   - **Excel Export**: Clean multi-tab workbook containing income, expense, and savings sheets.
   - **PDF Export**: Styled PDF reporting document with client meta information, summary blocks, and formatted tables.
6. **Machine Learning Predictions**:
   - Scikit-Learn **Linear Regression** trends.
   - 3-Month forecast visualizer connecting historical data with dashed future prediction lines.
   - Spending direction indicators (positive/negative slope).
7. **Premium Customization**:
   - Professional Slate Dark and Minimalist Light themes with an instant toggle.
   - Configurable user profile display name and currency symbols ($, ₹, €, £, etc.).
   - Database tools for clearing data or seeding 12 months of random synthetic history.

---

## Technology Stack

- **Frontend/Application Framework**: Streamlit
- **Data Handling**: Pandas, NumPy
- **Interactive Visualizations**: Plotly (with custom dark/light styling)
- **Database Engine**: SQLite
- **Machine Learning**: Scikit-Learn (Linear Regression)
- **Excel Report Writer**: openpyxl
- **PDF Report Writer**: fpdf2 (pure Python, highly compatible)

---

## Project Structure

```text
financial_budget_analysis/
│
├── app.py                     # App entry point, session setup, and global layout
├── database.py                # Database schemas, connections, CRUD operations, and seeder
├── requirements.txt           # Package dependencies
├── README.md                  # System user manual
├── test_db_and_model.py       # Validation test runner
│
├── pages/                     # Streamlit multi-page routes
│   ├── dashboard.py           # Dashboard KPIs, health scores, and smart advices
│   ├── transactions.py        # CRUD records management, search & filters
│   ├── budget.py              # Budget limits, warnings, progress bars
│   ├── analytics.py           # Plotly charts
│   ├── reports.py             # Excel & PDF compilations and data tables
│   ├── predictions.py         # ML regression plotting and slope indicators
│   └── settings.py            # Workspace settings, profile edits, DB tools
│
├── models/
│   └── prediction_model.py    # Sklearn regression training and health score algorithms
│
└── data/
    └── finance.db             # SQLite database file (auto-created)
```

---

## How to Run Locally

### 1. Prerequisites
Ensure you have **Python 3.8+** installed.

### 2. Install Dependencies
Navigate to the project root directory in your terminal and install the required packages:

```bash
pip install -r requirements.txt
```

### 3. Run the Streamlit Application
Launch the web server using Streamlit:

```bash
streamlit run app.py
```

### 4. Open in Browser
The terminal will display a local URL (usually `http://localhost:8501`). Open this address in your browser to interact with the application.

*Note: On its very first launch, if no records exist, the app automatically populates the database with 12 months of random, realistic sample transactions so you can explore the charts and AI predictions immediately!*

---

## Running Validation Tests
To run the automated validation tests and confirm database and model integrity:

```bash
python test_db_and_model.py
```
