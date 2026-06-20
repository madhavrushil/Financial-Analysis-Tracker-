import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import os
import sqlite3

# Ensure relative imports or absolute database connection imports work
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database

def get_monthly_aggregates():
    """Retrieves monthly aggregates for income and expenses, ordered by month."""
    conn = database.get_connection()
    # Read transactions
    df = pd.read_sql_query("SELECT date, type, category, amount FROM transactions", conn)
    # Read budgets
    df_budget = pd.read_sql_query("SELECT month, budget_limit FROM budget", conn)
    conn.close()
    
    if df.empty:
        return pd.DataFrame(), pd.DataFrame()
        
    df['date'] = pd.to_datetime(df['date'])
    df['month'] = df['date'].dt.to_period('M').astype(str)
    
    # Pivot to get monthly sums for Income and Expense
    monthly_summary = df.groupby(['month', 'type'])['amount'].sum().unstack(fill_value=0.0)
    
    # Ensure both columns exist
    if 'Income' not in monthly_summary.columns:
        monthly_summary['Income'] = 0.0
    if 'Expense' not in monthly_summary.columns:
        monthly_summary['Expense'] = 0.0
        
    monthly_summary = monthly_summary.reset_index()
    monthly_summary = monthly_summary.sort_values('month')
    
    # Calculate savings
    monthly_summary['Savings'] = monthly_summary['Income'] - monthly_summary['Expense']
    
    # Merge budget limits
    monthly_summary = pd.merge(monthly_summary, df_budget, on='month', how='left')
    monthly_summary['budget_limit'] = monthly_summary['budget_limit'].fillna(0.0)
    
    # Category-wise monthly pivot for analysis
    category_summary = df[df['type'] == 'Expense'].groupby(['month', 'category'])['amount'].sum().unstack(fill_value=0.0).reset_index()
    
    return monthly_summary, category_summary

def train_and_predict():
    """
    Trains Linear Regression models on historical monthly data and returns:
    - Current trends
    - Predicted next month values (income, expense, savings)
    - Next 3 months forecast details
    - Regression slopes (tells us if spending is rising or falling)
    """
    from sklearn.linear_model import LinearRegression
    
    monthly_summary, _ = get_monthly_aggregates()
    
    if len(monthly_summary) < 3:
        # Not enough historical data to run meaningful regression
        return {
            "status": "insufficient_data",
            "message": "At least 3 months of financial records are required for predictive analysis."
        }
        
    # Generate numerical month index as features X
    monthly_summary['month_index'] = np.arange(len(monthly_summary))
    X = monthly_summary[['month_index']].values
    
    # Target variables
    y_expense = monthly_summary['Expense'].values
    y_income = monthly_summary['Income'].values
    
    # Fit Models
    model_expense = LinearRegression()
    model_expense.fit(X, y_expense)
    
    model_income = LinearRegression()
    model_income.fit(X, y_income)
    
    # Predict next 3 months
    next_indices = np.array([[len(monthly_summary)], [len(monthly_summary) + 1], [len(monthly_summary) + 2]])
    pred_expenses = model_expense.predict(next_indices)
    pred_incomes = model_income.predict(next_indices)
    
    # Get last month's name for date generation
    last_month_str = monthly_summary['month'].iloc[-1]
    last_month_dt = datetime.strptime(last_month_str, "%Y-%m")
    
    forecasts = []
    for i in range(3):
        # Calculate future month string
        future_month_dt = last_month_dt + pd.DateOffset(months=i+1)
        future_month_str = future_month_dt.strftime("%Y-%m")
        
        pe = max(0.0, float(pred_expenses[i]))
        pi = max(0.0, float(pred_incomes[i]))
        ps = pi - pe
        
        forecasts.append({
            "month": future_month_str,
            "predicted_income": round(pi, 2),
            "predicted_expense": round(pe, 2),
            "predicted_savings": round(ps, 2)
        })
        
    # Slope interpretation (change in currency per month)
    expense_slope = model_expense.coef_[0]
    income_slope = model_income.coef_[0]
    
    return {
        "status": "success",
        "forecasts": forecasts,
        "expense_slope": float(expense_slope),
        "income_slope": float(income_slope),
        "historical_data": monthly_summary
    }

def calculate_financial_health_score():
    """
    Calculates a score between 0 and 100 representing the user's financial health.
    Metrics:
    1. Savings Rate (Max 40 points) -> Target >= 30% savings rate
    2. Budget Adherence (Max 30 points) -> Percent of months within budget
    3. Essential Expense Ratio (Max 20 points) -> Bills + Food vs Income. Target <= 50%
    4. Volatility of Expenses (Max 10 points) -> Monthly expense standard deviation vs mean
    """
    monthly_summary, _ = get_monthly_aggregates()
    
    if monthly_summary.empty:
        return 0, "No financial data available. Add transactions to see your score!"
        
    # Get last 6 months (or whatever is available)
    recent = monthly_summary.tail(6)
    
    # 1. Savings Rate Score (40 pts)
    avg_income = recent['Income'].mean()
    avg_expense = recent['Expense'].mean()
    avg_savings = avg_income - avg_expense
    
    if avg_income > 0:
        savings_rate = avg_savings / avg_income
    else:
        savings_rate = 0.0
        
    if savings_rate >= 0.30:
        savings_score = 40.0
    elif savings_rate > 0:
        savings_score = (savings_rate / 0.30) * 40.0
    else:
        savings_score = 0.0
        
    # 2. Budget Adherence Score (30 pts)
    # Filter months where budget limit > 0
    budget_months = recent[recent['budget_limit'] > 0]
    if not budget_months.empty:
        adhered = budget_months[budget_months['Expense'] <= budget_months['budget_limit']]
        adherence_rate = len(adhered) / len(budget_months)
        budget_score = adherence_rate * 30.0
    else:
        # Default mid score if no budgets are set
        budget_score = 15.0
        
    # 3. Essential Expense Ratio Score (20 pts)
    # Let's read category breakdowns
    conn = database.get_connection()
    df_tx = pd.read_sql_query(
        "SELECT type, category, amount FROM transactions WHERE date >= ?", 
        conn, 
        params=[(datetime.today() - timedelta(days=180)).strftime("%Y-%m-%d")]
    )
    conn.close()
    
    essential_score = 10.0 # Default fallback
    if not df_tx.empty and avg_income > 0:
        essential_exp = df_tx[(df_tx['type'] == 'Expense') & (df_tx['category'].isin(['Bills', 'Food']))]['amount'].sum()
        # Monthly average essential expense over 6 months
        num_months = len(recent)
        avg_essential = (essential_exp / num_months) if num_months > 0 else 0
        essential_ratio = avg_essential / avg_income if avg_income > 0 else 1.0
        
        if essential_ratio <= 0.40:
            essential_score = 20.0
        elif essential_ratio <= 0.70:
            # Linear scaling down from 20 to 5
            essential_score = 20.0 - ((essential_ratio - 0.40) / 0.30) * 15.0
        else:
            essential_score = 5.0
            
    # 4. Volatility of Expenses Score (10 pts)
    if len(recent) >= 3:
        std_exp = recent['Expense'].std()
        mean_exp = recent['Expense'].mean()
        cv = std_exp / mean_exp if mean_exp > 0 else 0.0 # Coefficient of variation
        
        if cv <= 0.15:
            volatility_score = 10.0
        elif cv <= 0.40:
            volatility_score = 10.0 - ((cv - 0.15) / 0.25) * 6.0
        else:
            volatility_score = 4.0
    else:
        volatility_score = 7.0
        
    total_score = round(savings_score + budget_score + essential_score + volatility_score)
    total_score = max(0, min(100, total_score))
    
    # Financial grade / status
    if total_score >= 85:
        status = "Excellent Financial Health 🌟"
    elif total_score >= 70:
        status = "Good / Stable Financial Standing 👍"
    elif total_score >= 50:
        status = "Fair Condition. Room for Improvement ⚠️"
    else:
        status = "Critical Alert. High Debt/Overspending Risk 🚨"
        
    return total_score, status

def get_smart_recommendations():
    """Generates natural-language smart budgeting recommendations based on spending trends and limits."""
    recommendations = []
    
    # Get database connections
    conn = database.get_connection()
    df_tx = pd.read_sql_query("SELECT date, type, category, amount FROM transactions", conn)
    conn.close()
    
    if df_tx.empty:
        return [
            "We couldn't find any financial records. Start adding transactions, and our AI will generate recommendations here!",
            "Goal Suggestion: Establish an initial emergency fund saving goal of $1,000."
        ]
        
    monthly_summary, category_summary = get_monthly_aggregates()
    
    # Recommendation 1: Savings Goal based on typical savings rate
    if len(monthly_summary) > 0:
        last_month = monthly_summary.iloc[-1]
        last_month_income = last_month['Income']
        last_month_expense = last_month['Expense']
        last_month_savings = last_month_income - last_month_expense
        
        if last_month_income > 0:
            savings_rate = last_month_savings / last_month_income
            if savings_rate < 0.20:
                suggested_savings = last_month_income * 0.20
                recommendations.append(
                    f"💡 **Increase Savings:** Your savings rate last month was {savings_rate*100:.1f}%. "
                    f"Aim for the 50/30/20 rule: allocate at least 20% (${suggested_savings:.2f}) of your income to savings."
                )
            else:
                recommendations.append(
                    f"🎉 **Superb Saving!** You saved {savings_rate*100:.1f}% of your income last month. "
                    f"Consider investing this surplus into stable assets or index funds to beat inflation."
                )
                
    # Recommendation 2: Check for rising category trends
    from sklearn.linear_model import LinearRegression
    if len(category_summary) >= 3:
        category_slopes = {}
        month_index = np.arange(len(category_summary)).reshape(-1, 1)
        
        for col in category_summary.columns:
            if col == 'month':
                continue
            y = category_summary[col].values
            model = LinearRegression()
            model.fit(month_index, y)
            category_slopes[col] = model.coef_[0]
            
        # Find category with steepest increase
        steepest_cat = max(category_slopes, key=category_slopes.get)
        slope = category_slopes[steepest_cat]
        
        if slope > 15: # Category spending rising by more than $15 a month
            recommendations.append(
                f"📈 **Steep Category Rise:** Your spending on **{steepest_cat}** is increasing by average "
                f"${slope:.2f} each month. We suggest setting a strict monthly category budget limit in Settings."
            )
            
    # Recommendation 3: High discretionary spending alert
    recent_transactions = df_tx[
        (df_tx['type'] == 'Expense') & 
        (pd.to_datetime(df_tx['date']) >= (datetime.today() - timedelta(days=30)))
    ]
    
    if not recent_transactions.empty:
        total_recent_expense = recent_transactions['amount'].sum()
        discretionary = recent_transactions[recent_transactions['category'].isin(['Shopping', 'Entertainment'])]['amount'].sum()
        
        if total_recent_expense > 0:
            disc_ratio = discretionary / total_recent_expense
            if disc_ratio > 0.35:
                recommendations.append(
                    f"🛒 **Discretionary Spending Alert:** In the last 30 days, Shopping & Entertainment accounted for "
                    f"{disc_ratio*100:.1f}% of your expenses (${discretionary:.2f}). Consider a 'No-Spend Week' next month."
                )
                
    # Recommendation 4: Emergency fund check
    total_expenses = df_tx[df_tx['type'] == 'Expense']['amount'].sum()
    # Calculate approximate monthly expense
    unique_months = df_tx['date'].apply(lambda x: x[:7]).nunique()
    avg_monthly_expense = (total_expenses / unique_months) if unique_months > 0 else 0
    
    # Calculate current net bank balance (Total Income - Total Expense)
    total_inc = df_tx[df_tx['type'] == 'Income']['amount'].sum()
    net_savings = total_inc - total_expenses
    
    if avg_monthly_expense > 0:
        months_covered = net_savings / avg_monthly_expense
        if months_covered < 3.0:
            required_fund = avg_monthly_expense * 3.0
            recommendations.append(
                f"🛡️ **Emergency Cushion:** Your net savings can cover {months_covered:.1f} months of average expenses. "
                f"Finance professionals recommend a 3-to-6 month buffer (${required_fund:.2f}). Direct extra freelance or savings to this goal."
            )
        else:
            recommendations.append(
                f"🛡️ **Secure Buffer:** Your savings represent a strong emergency fund cover ({months_covered:.1f} months of expenses). "
                f"You have excellent protection against sudden financial shocks."
            )
            
    # Fallback recommendations if list is short
    if len(recommendations) < 2:
        recommendations.append("💡 **Smart Advice:** Automate your savings by configuring auto-transfers on your payday to a separate savings account.")
        recommendations.append("💡 **Smart Advice:** Review your small streaming subscriptions. Subscriptions of $10-$20 easily compound into hundreds annually.")
        
    return recommendations
