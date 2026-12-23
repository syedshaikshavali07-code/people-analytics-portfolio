# 01 · HR Headcount & Attrition Analysis (SQL)

> 📘 **New here?** Read the step-by-step guide: [How this project was made](HOW_IT_WAS_MADE.md)

**Business question:** What does our workforce look like, how fast are people leaving, and where is attrition concentrated?

**Tools:** SQL (SQLite) · Python (pandas, matplotlib) to run the queries and draw charts

**Data:** `../data/employees.csv`: 2,800 people hired 2016-2026 (1,487 active, 1,313 resigned), as of 30 Nov 2026. Synthetic data, no real employees.

## Key findings

1. **Attrition runs at about 15% a year.** It peaked at 17.5% in 2023 and eased to 14.8% in 2025.
2. **Customer Support is the hotspot.** It lost 24.1% of its people in the last 12 months, against 7.0% in Marketing.
3. **New joiners are the biggest risk.** 43.9% of all leavers quit within their first year.
4. **Junior grades churn most.** Attrition was 21.3% at L1, falling to 4.4% at L6.
5. **Overtime plus low satisfaction is the worst mix.** 68.5% of employees with overtime and low job satisfaction have left, against 32.4% with no overtime and high satisfaction.
6. **Exit reasons are spread across three themes.** Work-life balance (22.9%), career growth (22.3%) and pay (21.6%) together explain two thirds of exits.

![Annual attrition rate](charts/annual_attrition_rate.png)

![Attrition by department](charts/attrition_by_department.png)

![Exit reasons](charts/exit_reasons.png)

## Recommendations

- **Fix the first year:** a structured 30-60-90 day onboarding plan, a buddy for every new joiner, and check-ins at 30, 90 and 180 days.
- **Customer Support deep-dive:** review shift patterns, overtime and team-lead span of control; run stay interviews with current staff.
- **Watch overtime:** make overtime hours a monthly HR metric per team, and flag teams where it stays high.
- **Career paths for L1-L2:** publish clear promotion criteria and internal job postings for junior grades.

## The SQL

All queries are in [`queries.sql`](queries.sql), each with the business question it answers. Results are in [`results/RESULTS.md`](results/RESULTS.md).

| # | Query | SQL skills used |
|---|---|---|
| 01 | Headcount by department | `GROUP BY`, `COUNT`, window `SUM() OVER ()` for % of total |
| 02 | Gender mix by grade | `CASE WHEN` inside `SUM` |
| 03 | Annual attrition rate | CTE, `VALUES`, correlated subqueries, date functions |
| 04 | Attrition by department, last 12 months | CTE, conditional aggregation, `RANK() OVER` |
| 05 | Exit reasons | `GROUP BY`, window % of total |
| 06 | Early attrition (tenure at exit) | `CASE` bucketing |
| 07 | Overtime × job satisfaction | Two-way grouping |
| 08 | Attrition by grade, last 12 months | Conditional aggregation |
| 09 | Average pay by department and grade | Pivot with `CASE` |

**How attrition rate is calculated:** exits in the period ÷ average headcount ((headcount at start + headcount at end) ÷ 2) × 100.

## How to run

```bash
cd 01-hr-headcount-attrition-sql
python run_queries.py
```

This builds `hr.db`, runs every query, and saves the CSV results and charts. You can also open `hr.db` in [SQLite Online](https://sqliteonline.com) or DB Browser for SQLite and run the queries by hand.

## Next step

Build an interactive **Power BI** dashboard on the same data: KPI cards (headcount, attrition %, early attrition %), attrition trend, and department and grade slicers.
