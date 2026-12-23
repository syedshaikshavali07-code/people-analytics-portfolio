# 04 · Pay Equity Analysis: Gender Pay Gap (Python, statistics)

> 📘 **New here?** Read the step-by-step guide: [How this project was made](HOW_IT_WAS_MADE.md)

**Business question:** Are women and men paid fairly for comparable work? How much of any gap is explained by job level, department, experience and performance, and what would it cost to close the rest?

**Tools:** Python · pandas · NumPy (regression) · SciPy (significance tests) · matplotlib

**Notebook:** [`pay_equity_analysis.ipynb`](pay_equity_analysis.ipynb)

**Data:** `../data/employees.csv`: 1,487 active employees (520 women, 967 men), synthetic

## Approach

1. **Raw gap:** median pay of all women vs all men, overall and within each grade.
2. **Adjusted gap:** a regression of log(salary) on gender, grade, department, location, experience and performance rating. The gender coefficient is the pay difference between women and comparable men.
3. **Compa-ratio:** each person's salary ÷ the median for their department and grade, compared by gender.
4. **Cost to close:** the salary adjustment needed to remove the adjusted gap.

## Key findings

- **Raw gap:** women's median pay is **5.2% lower** than men's.
- **Adjusted gap:** women earn **4.2% less than comparable men** (95% confidence interval 3.4%-4.9%, p < 0.001). Grade, department, experience and performance do **not** explain the gap.
- Women are paid less in **5 of 6 grades**, with the widest gap at L2 (-8.9%).
- **20% of women** are paid below 0.90 of their peer median, against **9% of men**.
- Closing the gap would cost about **INR 2.85 crore a year (1.5% of payroll)**, an average of about INR 55,000 per woman.

![Gap by grade](charts/gap_by_grade.png)

![Compa-ratio by gender](charts/compa_ratio_by_gender.png)

## Recommendations

1. **One-time equity adjustment** in the next pay cycle for women paid below comparable men.
2. **Pay checks on every offer and promotion:** compare against the band and peer compa-ratio before approval.
3. **Annual pay equity audit**, with the adjusted gap reported to leadership.
4. **Manager guidance:** require a written justification for any offer below 0.95 compa-ratio.

## Limitations

The model controls only for factors in the data. Skills, role scope or market premiums can also explain pay, so flagged cases should be reviewed one by one before any adjustment.

## How to run

```bash
pip install -r ../requirements.txt
jupyter notebook pay_equity_analysis.ipynb
```
