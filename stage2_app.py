import streamlit as st
from expenses import SAMPLE, calculate_savings

st.set_page_config(page_title="Personal Expense Tracker", page_icon="💰")
st.title("Personal Expense Tracker")

salary = st.number_input("Monthly salary (₹)", min_value=0, value=SAMPLE["salary"], step=1000)
rent = st.number_input("Rent (₹)", min_value=0, value=SAMPLE["rent"], step=500)
food = st.number_input("Food (₹)", min_value=0, value=SAMPLE["food"], step=500)
emi = st.number_input("EMI (₹)", min_value=0, value=SAMPLE["emi"], step=500)
other = st.number_input("Other expenses (₹)", min_value=0, value=SAMPLE["other"], step=500)

result = calculate_savings(salary, rent, food, emi, other)

c1, c2 = st.columns(2)
c1.metric("Total expenses", f"₹{result['total_expenses']:,}")
c2.metric("Monthly savings", f"₹{result['monthly_savings']:,}")

st.subheader("Where your salary goes")
for name, value in {"Rent": rent, "Food": food, "EMI": emi, "Other": other}.items():
    share = min(value / salary, 1.0) if salary else 0
    st.progress(share, text=f"{name}: ₹{value:,} ({share:.0%})")
