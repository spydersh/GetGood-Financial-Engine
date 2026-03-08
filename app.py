import streamlit as st
import pandas as pd
import yfinance as yf
import numpy as np
import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# 1. Initialization and Configuration
# Load the hidden credentials from .env
load_dotenv()
st.set_page_config(page_title="GetGood Reality Engine", page_icon="🔥", layout="centered")

# 2. Database Connection (The Cloud Engine Room)
# Pulling securely from your .env file
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "postgres") 

# Build the SQLAlchemy cloud connection string securely
db_url = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(db_url)

# Optional Diagnostic (will print in your terminal, not on the web app)
print("DEBUG: Active Database Host ->", DB_HOST)


# 3. Data Retrieval Functions
def get_user_data(user_id=1):
    # Using a connection block is safer for cloud databases
    with engine.connect() as conn:
        return pd.read_sql(text(f"SELECT * FROM users WHERE user_id = {user_id}"), conn).iloc[0]

def get_financials(user_id=1):
    with engine.connect() as conn:
        income = pd.read_sql(text(f"SELECT COALESCE(SUM(shift_earnings), 0) as val FROM baito_shifts WHERE user_id={user_id}"), conn).iloc[0]['val']
        expenses = pd.read_sql(text(f"SELECT COALESCE(SUM(amount), 0) as val FROM expenses WHERE user_id={user_id}"), conn).iloc[0]['val']
    return income, expenses

# --- THE USER INTERFACE ---
st.title("🔥 GetGood: Reality Engine")

try:
    # Fetch live data
    user = get_user_data()
    income, expenses = get_financials()

    # The Brutal Math
    fixed_targets = user['monthly_rent'] + user['monthly_tuition_target'] + user['monthly_nisa_target']
    safe_to_spend = income - fixed_targets - expenses

    # 4. The Core Metric (The Safe-to-Spend Number)
    st.metric("Safe-to-Spend Balance (This Month)", f"¥ {safe_to_spend:,.0f}")

    # The Reality Check Logic
    if safe_to_spend < 0:
        st.error(f"🚨 YOU ARE IN THE RED. You need to earn ¥{abs(safe_to_spend):,.0f} more from baito shifts this month just to cover rent, tuition, and basic friction. Stop spending.")
    else:
        st.success("🟢 You are in the green. You have secured your tuition and rent. You are safe to spend.")

    st.divider()

    # 5. The Frictionless Input Forms (Zero Screen Time Logging)
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("💸 Log Expense")
        with st.form("expense_form", clear_on_submit=True):
            amt = st.number_input("Amount (¥)", min_value=0, step=100)
            cat = st.selectbox("Category", ["Food", "Transport", "Groceries", "Fun", "Subscription", "Other"])
            desc = st.text_input("Short Description (Optional)")
            submit_exp = st.form_submit_button("Log Expense")
            
            if submit_exp and amt > 0:
                with engine.begin() as conn:
                    conn.execute(text(f"INSERT INTO expenses (user_id, expense_date, amount, category, description) VALUES (1, CURRENT_DATE, {amt}, '{cat}', '{desc}')"))
                st.rerun()

    with col2:
        st.subheader("💪 Log Baito Shift")
        with st.form("baito_form", clear_on_submit=True):
            hrs = st.number_input("Hours Worked", min_value=0.0, step=0.5)
            wage = user['hourly_wage']
            submit_shift = st.form_submit_button("Log Shift")
            
            if submit_shift and hrs > 0:
                earnings = hrs * wage
                with engine.begin() as conn:
                    conn.execute(text(f"INSERT INTO baito_shifts (user_id, shift_date, hours_worked, shift_earnings) VALUES (1, CURRENT_DATE, {hrs}, {earnings})"))
                st.rerun()

except IndexError:
    # If the app loads but the tables are empty, it will throw an error trying to find user_id 1. 
    # This catches that error and tells you what to do.
    st.warning("⚠️ Cloud connection successful, but no user data found! Please go to DBeaver and run an INSERT statement to create a user profile (user_id = 1).")

except Exception as e:
     st.error(f"Database Connection Failed. Check your .env file and AWS security groups. Error: {e}")

st.divider()

# --- 6. THE WEALTH BUILDER (NISA PROJECTION) ---
st.subheader("📈 GetGood Wealth Builder (S&P 500 NISA)")

# Pull live S&P 500 data (SPY ETF as proxy)
try:
    spy = yf.Ticker("SPY")
    current_price = spy.history(period="1d")['Close'].iloc[0]
    st.caption(f"Live S&P 500 Proxy Price: **${current_price:,.2f}**")
except:
    st.caption("Live market data currently unavailable.")

# The Compound Interest Math (Projecting 13 months to March 2027 Graduation)
try:
    monthly_investment = user['monthly_nisa_target'] # Pulling from the cloud DB
except:
    monthly_investment = 5000 # Fallback if DB is empty

annual_return_rate = 0.08 # 8% historical average S&P 500 return
r_monthly = annual_return_rate / 12
months_to_graduation = 13 # Feb 2026 to Mar 2027

# Generate the data array
months = np.arange(1, months_to_graduation + 1)
invested_principal = months * monthly_investment
projected_value = monthly_investment * (((1 + r_monthly)**months - 1) / r_monthly) * (1 + r_monthly)

# Build the DataFrame for Streamlit
projection_df = pd.DataFrame({
    "Month": ["Mar '26", "Apr '26", "May '26", "Jun '26", "Jul '26", "Aug '26", "Sep '26", "Oct '26", "Nov '26", "Dec '26", "Jan '27", "Feb '27", "Mar '27"],
    "Total Invested (¥)": invested_principal,
    "Projected Growth (¥)": projected_value
}).set_index("Month")

# Render the interactive chart
st.line_chart(projection_df)
st.info(f"If you lock in that ¥{monthly_investment:,} NISA target every month, this chart tracks your money growing automatically while you sleep, culminating at your March 2027 graduation.")