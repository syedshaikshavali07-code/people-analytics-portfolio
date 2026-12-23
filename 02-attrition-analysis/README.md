# 02 · Employee Attrition Analysis & Early-Attrition Risk Model (Python)

> 📘 **New here?** Read the step-by-step guide: [How this project was made](HOW_IT_WAS_MADE.md)

**Business question:** Why do people leave in their first two years, and which current new joiners are most at risk?

**Tools:** Python · pandas · matplotlib · scikit-learn (logistic regression)

**Notebook:** [`attrition_analysis.ipynb`](attrition_analysis.ipynb)

**Data:** `../data/employees.csv` (synthetic, as of 30 Nov 2026)

## Approach

1. **Defined the target carefully.** Did the employee leave **within 2 years of joining**? I measured this only for the 2,086 people hired by Nov 2024, so everyone had the full 2 years to leave. (Comparing all leavers with all stayers would unfairly count recent joiners as "stayers".)
2. **Explored the drivers:** department, overtime, satisfaction, manager rating, and pay versus peers (compa-ratio).
3. **Built a logistic regression model** to predict early attrition, leaving out leakage fields (tenure, exit date) and sensitive attributes (gender, age, marital status).
4. **Scored the 565 current employees** still in their first 2 years, and grouped them into risk bands.

## Key findings

- **34.9%** of people hired by Nov 2024 left within 2 years.
- **Customer Support** loses the most new joiners (43.9%); **Finance** the fewest (20.4%).
- **Overtime** is the strongest driver: 47.7% of new joiners on overtime left early, against 28.4% without. It multiplies the odds of leaving by **2.6**.
- **Managers matter:** 66.7% of people who rated their manager 1/5 left early, against 22.8% of those who rated them 5/5.
- **Model performance:** ROC AUC **0.75**. Flagging the riskiest 30% of people catches **52%** of actual early leavers, against 30% by chance.
- **121 current new joiners are high risk.** Sales (33% of its new joiners) and Customer Support (30%) have the largest share.

![Early attrition by department](charts/early_attrition_by_department.png)

![Drivers of early attrition](charts/early_attrition_drivers.png)

![Odds ratios](charts/odds_ratios.png)

## Recommendations

1. **Stay interviews** in month 3 and month 9 for every high-risk new joiner.
2. **Overtime limits** for new joiners in their first 6 months, tracked monthly by team.
3. **Manager coaching** for team leads with low ratings, starting in Customer Support.
4. **Pay review** for new joiners paid below 0.95 of peers in the same grade.

## Responsible use

A risk score should start a supportive conversation (a stay interview, a check-in), never trigger a negative decision about a person. Sensitive attributes are excluded from the model, and any real deployment would need a fairness review.

## How to run

```bash
pip install -r ../requirements.txt
jupyter notebook attrition_analysis.ipynb
```

Or upload the notebook and `../data/employees.csv` to [Google Colab](https://colab.research.google.com) and change the file path to `employees.csv`.
