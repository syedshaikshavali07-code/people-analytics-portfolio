# Week 1, Day 1: Excel basics with HR data

**Date:** 9 Dec 2026 · **Tool:** Excel for the web · **Data:** 20-employee sample sheet

## What I learned
- **Sorting:** Data → Sort Descending on Salary (highest-paid first); Custom Sort for multiple columns
- **Filtering:** Data → Filter → Create Filter, then filter Status = Resigned
- **Formulas:** `SUM`, `AVERAGE`, `MAX`, `MIN`, `COUNTA` on a column range like `G2:G21`
- **Number formatting:** thousands separators make salaries readable
- **First HR metric, attrition rate:** `=COUNTIF(J2:J21,"Resigned")/COUNTA(J2:J21)*100`

## My results
| Measure | Result |
|---|---|
| Total salary | 14,140,000 |
| Average salary | 707,000 |
| Highest / lowest salary | 1,200,000 / 400,000 |
| Employees | 20 |
| Average experience | 4.95 years |
| Resigned | 6 |
| **Attrition rate** | **30%** |

## Key takeaway
Typing numbers into a formula (`=6/20*100`) breaks when data changes. `COUNTIF` makes the attrition rate update automatically.
