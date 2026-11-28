"""Shared logic for all three demo stages."""

SAMPLE = {"salary": 50000, "rent": 15000, "food": 9000, "emi": 5000, "other": 3000}


def calculate_savings(salary, rent, food, emi, other):
    total = rent + food + emi + other
    savings = salary - total
    current = SAMPLE["salary"] - (SAMPLE["rent"] + SAMPLE["food"] + SAMPLE["emi"] + SAMPLE["other"])
    return {
        "total_expenses": total,
        "monthly_savings": savings,
        "extra_saved_vs_current": savings - current,
    }
