# How Project 01 Was Made: HR Headcount & Attrition (SQL)

A complete walkthrough of this project: the concepts, every step, every query explained line by line, and how to rebuild it yourself.

**Files in this folder**

| File | What it is |
|---|---|
| `queries.sql` | The 9 SQL queries, each with the business question it answers |
| `run_queries.py` | Python script that builds the database, runs the queries, saves results and draws charts |
| `results/*.csv` + `results/RESULTS.md` | The output of every query |
| `charts/*.png` | The 3 charts used in the README |
| `README.md` | The summary: findings and recommendations |

---

## Part 1: Concepts you need

### What is SQLite?
**SQLite** is a small database that lives in a single file (`hr.db`). It needs no server or installation, and Python has it built in. The SQL you write for it works almost the same in MySQL, PostgreSQL or SQL Server.

### Key HR metric: attrition rate

```
Attrition rate (%) = Exits in the period ÷ Average headcount × 100
Average headcount  = (Headcount at start + Headcount at end) ÷ 2
```

Why the *average* headcount? Because headcount changes during the year. Dividing by the starting number alone would overstate the rate in a growing company.

**Example (2025):** start 1,183, end 1,379 → average 1,281. Exits 189 → 189 ÷ 1,281 = **14.8%**.

### SQL techniques used

| Technique | What it does | Used in |
|---|---|---|
| `GROUP BY` | Groups rows and computes one result per group | Every query |
| `CASE WHEN` | If/else logic inside SQL | 02, 04, 06, 07, 08, 09 |
| Conditional aggregation | `SUM(CASE WHEN ... THEN 1 ELSE 0 END)` counts only rows that meet a condition | 02, 04, 07, 08 |
| Window function `SUM() OVER ()` | Total across *all* rows, without collapsing them, used for "% of total" | 01, 05, 06 |
| `RANK() OVER (ORDER BY ...)` | Gives a rank number (1, 2, 3...) | 04 |
| CTE (`WITH ... AS`) | A named temporary result you can query, like a helper table | 03, 04 |
| Correlated subquery | A subquery that uses a value from the outer query | 03 |
| Date functions | `strftime('%Y', date)` pulls out the year; `printf` builds date strings | 03 |

**Dates in SQLite** are stored as text like `'2025-12-01'`. Because the format is year-month-day, normal text comparison (`<`, `>`) works correctly for dates.

---

## Part 2: How it was built, step by step

### Step 1: Load the CSV into a database (`run_queries.py`)

```python
con = sqlite3.connect(db_path)                            # create/open hr.db
pd.read_csv(DATA).to_sql("employees", con, index=False)   # CSV → table "employees"
```

- `pd.read_csv` reads `../data/employees.csv` into a pandas DataFrame
- `.to_sql("employees", con)` writes it into the database as a table called `employees`
- Empty cells (like `exit_date` for active staff) become `NULL` in SQL

### Step 2: Write each query with a label

Every query in `queries.sql` starts like this:

```sql
-- name: 01_headcount_by_department
-- Q: How many active employees does each department have, ...?
```

The script splits the file on `-- name:`, so each query can be run and saved separately.

### Step 3: Run every query and save the result

```python
blocks = re.split(r"^-- name: ", sql, flags=re.M)[1:]   # split the file into queries
for block in blocks:
    name, body = block.split("\n", 1)                   # first line = name, rest = SQL
    df = pd.read_sql_query(body, con)                   # run the SQL, get a table back
    df.to_csv(RESULTS / f"{name}.csv", index=False)     # save as CSV
```

All results are also written as tables in `results/RESULTS.md`.

### Step 4: Draw charts from the results

Three charts are made with matplotlib from the query results (details in Part 4).

---

## Part 3: Every query explained

### Query 01: Headcount by department

```sql
SELECT
    department,
    COUNT(*) AS active_headcount,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_company
FROM employees
WHERE status = 'Active'
GROUP BY department
ORDER BY active_headcount DESC;
```

| Line | Meaning |
|---|---|
| `WHERE status = 'Active'` | Only current employees |
| `GROUP BY department` | One row per department |
| `COUNT(*)` | People in that department |
| `SUM(COUNT(*)) OVER ()` | Adds up the counts across *all* departments = total company headcount (1,487) |
| `100.0 * ... / ...` | Turns it into a %. Writing `100.0` (not `100`) forces decimal division; integer division would give 0. |
| `ROUND(..., 1)` | One decimal place |

**Result:** Engineering 489 (32.9%), Sales 261 (17.6%) ... Product 58 (3.9%).

### Query 02: Gender mix by grade

```sql
SELECT
    grade,
    COUNT(*) AS active_headcount,
    SUM(CASE WHEN gender = 'Female' THEN 1 ELSE 0 END) AS women,
    ROUND(100.0 * SUM(CASE WHEN gender = 'Female' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_women
FROM employees
WHERE status = 'Active'
GROUP BY grade
ORDER BY grade;
```

**The key trick, conditional aggregation:** `SUM(CASE WHEN gender = 'Female' THEN 1 ELSE 0 END)` gives 1 for each woman and 0 for each man, then adds them up. That counts women without filtering out men, so both counts sit in the same row.

**Result:** women's share ranges from 29.9% (L4) to 43.0% (L5). There is no simple "fewer women at the top" pattern in this data.

### Query 03: Annual attrition rate (the most advanced query)

```sql
WITH years(yr) AS (
    VALUES (2021), (2022), (2023), (2024), (2025)
),
yearly AS (
    SELECT
        y.yr,
        (SELECT COUNT(*) FROM employees e
          WHERE e.hire_date < printf('%d-01-01', y.yr)
            AND (e.exit_date IS NULL OR e.exit_date >= printf('%d-01-01', y.yr))) AS start_headcount,
        (SELECT COUNT(*) FROM employees e
          WHERE e.hire_date <= printf('%d-12-31', y.yr)
            AND (e.exit_date IS NULL OR e.exit_date > printf('%d-12-31', y.yr))) AS end_headcount,
        (SELECT COUNT(*) FROM employees e
          WHERE strftime('%Y', e.exit_date) = CAST(y.yr AS TEXT)) AS exits,
        (SELECT COUNT(*) FROM employees e
          WHERE strftime('%Y', e.hire_date) = CAST(y.yr AS TEXT)) AS hires
    FROM years y
)
SELECT year, start_headcount, end_headcount, hires, exits,
       ROUND(100.0 * exits / ((start_headcount + end_headcount) / 2.0), 1) AS attrition_rate_pct
FROM yearly ORDER BY year;
```

Read it in three parts:

1. **`years` CTE:** makes a tiny table with one row per year (2021-2025). `VALUES` creates rows by hand.
2. **`yearly` CTE:** for each year, four **correlated subqueries** count:
   - **start headcount:** hired before 1 Jan, and either still here (`exit_date IS NULL`) or left on/after 1 Jan
   - **end headcount:** hired by 31 Dec, and still here after 31 Dec
   - **exits:** left during that year (`strftime('%Y', exit_date)` pulls out the year)
   - **hires:** joined during that year
   - `printf('%d-01-01', y.yr)` builds the text `'2025-01-01'` from the number 2025
3. **Final SELECT:** applies the attrition formula.

**Why "headcount at a date" is written this way:** a person was employed on a date if they **joined before it** AND **had not yet left**. This logic is used in every HR headcount report, so learn it well.

**Result:** 15.2% (2021), 17.4%, 17.5% (2023 peak), 15.5%, 14.8% (2025).

### Query 04: Attrition by department, last 12 months + ranking

```sql
WITH dept AS (
    SELECT
        department,
        SUM(CASE WHEN hire_date <= '2025-12-01'
                  AND (exit_date IS NULL OR exit_date > '2025-12-01') THEN 1 ELSE 0 END) AS start_hc,
        SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) AS end_hc,
        SUM(CASE WHEN exit_date > '2025-12-01' AND exit_date <= '2026-11-30' THEN 1 ELSE 0 END) AS exits_12m
    FROM employees
    GROUP BY department
)
SELECT department, exits_12m,
       ROUND(100.0 * exits_12m / ((start_hc + end_hc) / 2.0), 1) AS attrition_rate_pct,
       RANK() OVER (ORDER BY 1.0 * exits_12m / ((start_hc + end_hc) / 2.0) DESC) AS attrition_rank
FROM dept
ORDER BY attrition_rank;
```

- The same headcount logic as Query 03, but done with **conditional aggregation** for each department in one pass
- **End headcount** = currently active (the data is as of 30 Nov 2026, the end of the period)
- `RANK() OVER (ORDER BY rate DESC)`: highest attrition gets rank 1. If two departments tie, they get the same rank.

**Result:** Customer Support 24.1% (rank 1) ... Marketing 7.0% (rank 8).

### Query 05: Exit reasons

```sql
SELECT exit_reason, COUNT(*) AS leavers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_leavers
FROM employees
WHERE status = 'Resigned'
GROUP BY exit_reason
ORDER BY leavers DESC;
```

The same "% of total" window pattern as Query 01, applied to leavers.

**Result:** Work-life balance 22.9%, Career growth 22.3%, Better pay 21.6%, Manager 16.0% ...

### Query 06: Early attrition (tenure at exit)

```sql
SELECT
    CASE
        WHEN tenure_years < 1 THEN '1. Under 1 year'
        WHEN tenure_years < 2 THEN '2. 1-2 years'
        WHEN tenure_years < 3 THEN '3. 2-3 years'
        ELSE '4. 3+ years'
    END AS tenure_at_exit,
    COUNT(*) AS leavers, ...
FROM employees WHERE status = 'Resigned'
GROUP BY tenure_at_exit ORDER BY tenure_at_exit;
```

- `CASE` puts each leaver into a **bucket**. SQL checks the conditions top to bottom and stops at the first match.
- The labels start with `1.`, `2.` ... so that `ORDER BY` sorts them in the right order (text sorts alphabetically).

**Result:** 43.9% of leavers left in under 1 year.

### Query 07: Overtime × job satisfaction

Groups by **two** columns at once (`GROUP BY overtime, satisfaction_band`) to see the combined effect. `satisfaction_band` is created with `CASE` (1-2 = Low, 3-4 = High).

Note: `pct_left` here is the share of **everyone hired since 2016** who has left, not a yearly rate. It works for comparing groups, but don't compare it with the ~15% yearly rate.

**Result:** overtime + low satisfaction 68.5% left; no overtime + high satisfaction 32.4%.

### Query 08: Attrition by grade, last 12 months

The same formula as Query 04, written in one SELECT without a CTE (compare the two styles).

**Result:** L1 21.3% → L6 4.4%.

### Query 09: Average pay by department and grade (pivot)

```sql
SELECT department,
       ROUND(AVG(CASE WHEN grade = 'L1' THEN annual_salary_inr END) / 100000.0, 1) AS L1,
       ...
FROM employees WHERE status = 'Active'
GROUP BY department ORDER BY department;
```

- **Pivoting** turns grades from rows into columns
- `CASE WHEN grade = 'L1' THEN salary END` gives the salary for L1 people and `NULL` for others. `AVG` ignores NULLs, so you get the L1 average.
- `/ 100000.0` converts rupees to **lakh**

This is the same as an Excel pivot table with department in Rows and grade in Columns.

---

## Part 4: The charts

All three charts follow the same design rules:
- **One colour (blue)** for data; **orange** only to highlight the key point (e.g. the top department)
- **Value labels** on each bar, so readers don't have to read the axis
- Light grid lines, no top or right border, and a title that states what is shown

| Chart | Made from | Type and why |
|---|---|---|
| `annual_attrition_rate.png` | Query 03 | **Line chart**: best for change over time |
| `attrition_by_department.png` | Query 04 | **Horizontal bar**: compares categories, and long names fit on the left |
| `exit_reasons.png` | Query 05 | **Horizontal bar**, sorted largest first |

---

## Part 5: How to rebuild it yourself

**Option A: SQLite Online (no install)**
1. Open [sqliteonline.com](https://sqliteonline.com)
2. Use its **Import** option to load `employees.csv` as a table named `employees`, ticking the option that says the first row contains column names. (The exact menu wording may differ; ask Claude with a screenshot if you get stuck.)
3. Copy one query from `queries.sql`, paste it, and click **Run**
4. Compare your result with `results/RESULTS.md`

**Option B: Python**
```bash
python run_queries.py
```

**Practice tasks (do them in order)**
1. Change Query 01 to show headcount by **location** instead of department.
2. Write a query: average `annual_salary_inr` by **gender** for active employees.
3. Change Query 06 to bucket by **tenure at exit in months** (0-3, 3-6, 6-12, 12+).
4. Add **2026 (to date)** to Query 03. Hint: what should the end date be?
5. Use `RANK()` to find the **3 highest-paid employees in each department**. (Hint: `RANK() OVER (PARTITION BY department ORDER BY annual_salary_inr DESC)`, inside a CTE, then filter `WHERE rnk <= 3`.)

---

## Part 6: Interview questions you should be ready for

**Q: How did you calculate attrition rate?**
Exits in the period divided by average headcount, where average headcount is (start + end) ÷ 2, times 100. Using the average adjusts for headcount changing during the year.

**Q: How do you count headcount on a specific date in SQL?**
People whose hire date is before or on that date AND whose exit date is either NULL (still employed) or after that date.

**Q: What's the difference between `WHERE` and `HAVING`?**
`WHERE` filters rows *before* grouping; `HAVING` filters groups *after* aggregation (e.g. `HAVING COUNT(*) > 50`).

**Q: What does `SUM(COUNT(*)) OVER ()` do?**
It's a window function that adds up the grouped counts across all groups, giving the grand total on every row, so you can compute each group's percentage in the same query.

**Q: Difference between `RANK()`, `DENSE_RANK()` and `ROW_NUMBER()`?**
With a tie for 2nd place: `RANK` gives 1, 2, 2, 4; `DENSE_RANK` gives 1, 2, 2, 3; `ROW_NUMBER` gives 1, 2, 3, 4 (no ties).

**Q: What would you recommend from this analysis?**
Focus on the first year (44% of leavers quit then): better onboarding, a buddy system, and check-ins at 30/90/180 days. Also a deep-dive into Customer Support, where attrition is 24%.

**Q: Is this real data?**
No. It's a synthetic dataset I generated with realistic patterns, because real employee data is confidential. The SQL works the same on real HRIS data.
