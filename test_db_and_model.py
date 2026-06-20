import os
import sys

# Ensure correct path settings
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import database
from models import prediction_model

def run_tests():
    print(">>> Starting Automated Verification Tests...")
    
    # 1. Initialize DB and clear for testing
    print("\n[1/5] Initializing Database Schema...")
    database.init_db()
    database.clear_database()
    
    # 2. CRUD Transactions
    print("\n[2/5] Testing Transactions CRUD operations...")
    tx_id = database.add_transaction("2026-06-01", "Income", "Salary", 5000.0, "Test Salary")
    assert tx_id is not None, "Failed to insert transaction"
    print(f"  - Added transaction ID: {tx_id}")
    
    tx = database.get_transaction_by_id(tx_id)
    assert tx is not None, "Failed to retrieve transaction by ID"
    assert tx['amount'] == 5000.0, f"Incorrect amount, expected 5000.0, got {tx['amount']}"
    print("  - Retrieved transaction matches insertion data")
    
    updated = database.update_transaction(tx_id, "2026-06-01", "Income", "Salary", 5200.0, "Test Salary Updated")
    assert updated, "Failed to update transaction"
    tx_updated = database.get_transaction_by_id(tx_id)
    assert tx_updated['amount'] == 5200.0, "Transaction amount did not update"
    print("  - Updated transaction successfully")
    
    # 3. CRUD Budgets
    print("\n[3/5] Testing Budget limit operations...")
    database.set_budget("2026-06", 3000.0)
    limit = database.get_budget("2026-06")
    assert limit == 3000.0, f"Incorrect budget limit retrieved. Expected 3000.0, got {limit}"
    print("  - Budget limits set and retrieved successfully")
    
    # 4. Seeding 12 Months
    print("\n[4/5] Testing 12-Month Seeder...")
    database.clear_database()
    database.seed_database_if_empty()
    
    df_tx = database.get_all_transactions()
    print(f"  - Seeded database successfully! Record count: {len(df_tx)}")
    assert len(df_tx) > 50, f"Seeding failed to insert records. Got {len(df_tx)}"
    
    # 5. Prediction Model Training
    print("\n[5/5] Testing Linear Regression Prediction Model...")
    res = prediction_model.train_and_predict()
    assert res['status'] == 'success', f"Prediction model failed with: {res.get('message')}"
    print("  - Scikit-Learn regression trained successfully!")
    print(f"  - Forecast for month {res['forecasts'][0]['month']}: Expense={res['forecasts'][0]['predicted_expense']}, Income={res['forecasts'][0]['predicted_income']}")
    print(f"  - Calculated Expense Slope: {res['expense_slope']:.2f}")
    
    health_score, health_status = prediction_model.calculate_financial_health_score()
    print(f"  - Calculated Financial Health Score: {health_score}")
    assert 0 <= health_score <= 100, "Health score must be between 0 and 100"
    
    recs = prediction_model.get_smart_recommendations()
    print(f"  - Generated AI Suggestions count: {len(recs)}")
    assert len(recs) > 0, "No recommendations generated"
    
    # Clean up test database data and seed clean for use
    print("\n[Cleanup] Cleaning database and seeding final production records...")
    database.clear_database()
    database.seed_database_if_empty()
    
    print("\n>>> All tests passed successfully! The backend is robust and ready for production.")

if __name__ == "__main__":
    run_tests()
