-- =====================================================================
-- HR Headcount & Attrition Analysis (SQLite)
-- Table: employees  (built from ../data/employees.csv by build_db.py)
-- Data as of 2026-11-30. All data is synthetic.
-- Each query starts with a "-- name:" line so run_queries.py can label it.
-- =====================================================================


-- name: 01_headcount_by_department
-- Q: How many active employees does each department have, and what share of the company is that?
SELECT
    department,
    COUNT(*) AS active_headcount,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_company
FROM employees
WHERE status = 'Active'
GROUP BY department
ORDER BY active_headcount DESC;


-- name: 02_gender_mix_by_grade
-- Q: How does the share of women change as we move up the grade ladder?
SELECT
    grade,
    COUNT(*) AS active_headcount,
    SUM(CASE WHEN gender = 'Female' THEN 1 ELSE 0 END) AS women,
    ROUND(100.0 * SUM(CASE WHEN gender = 'Female' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_women
FROM employees
WHERE status = 'Active'
GROUP BY grade
ORDER BY grade;


-- name: 03_annual_attrition_rate
-- Q: What is the attrition rate each year?
-- Attrition rate = exits in the year / average headcount ((start + end) / 2) x 100
WITH years(yr) AS (
    VALUES (2021), (2022), (2023), (2024), (2025)
),
yearly AS (
    SELECT
        y.yr,
        -- employed on 1 Jan
        (SELECT COUNT(*) FROM employees e
          WHERE e.hire_date < printf('%d-01-01', y.yr)
            AND (e.exit_date IS NULL OR e.exit_date >= printf('%d-01-01', y.yr))) AS start_headcount,
        -- employed on 31 Dec
        (SELECT COUNT(*) FROM employees e
          WHERE e.hire_date <= printf('%d-12-31', y.yr)
            AND (e.exit_date IS NULL OR e.exit_date > printf('%d-12-31', y.yr))) AS end_headcount,
        (SELECT COUNT(*) FROM employees e
          WHERE strftime('%Y', e.exit_date) = CAST(y.yr AS TEXT)) AS exits,
        (SELECT COUNT(*) FROM employees e
          WHERE strftime('%Y', e.hire_date) = CAST(y.yr AS TEXT)) AS hires
    FROM years y
)
SELECT
    yr AS year,
    start_headcount,
    end_headcount,
    hires,
    exits,
    ROUND(100.0 * exits / ((start_headcount + end_headcount) / 2.0), 1) AS attrition_rate_pct
FROM yearly
ORDER BY year;


-- name: 04_attrition_by_department_last_12m
-- Q: Which departments lost the most people in the last 12 months (Dec 2025 - Nov 2026)?
-- Uses RANK() to rank departments by attrition rate.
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
SELECT
    department,
    exits_12m,
    ROUND(100.0 * exits_12m / ((start_hc + end_hc) / 2.0), 1) AS attrition_rate_pct,
    RANK() OVER (ORDER BY 1.0 * exits_12m / ((start_hc + end_hc) / 2.0) DESC) AS attrition_rank
FROM dept
ORDER BY attrition_rank;


-- name: 05_exit_reasons
-- Q: Why do people leave?
SELECT
    exit_reason,
    COUNT(*) AS leavers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_leavers
FROM employees
WHERE status = 'Resigned'
GROUP BY exit_reason
ORDER BY leavers DESC;


-- name: 06_early_attrition
-- Q: How many leavers quit within their first year?
SELECT
    CASE
        WHEN tenure_years < 1 THEN '1. Under 1 year'
        WHEN tenure_years < 2 THEN '2. 1-2 years'
        WHEN tenure_years < 3 THEN '3. 2-3 years'
        ELSE '4. 3+ years'
    END AS tenure_at_exit,
    COUNT(*) AS leavers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_leavers
FROM employees
WHERE status = 'Resigned'
GROUP BY tenure_at_exit
ORDER BY tenure_at_exit;


-- name: 07_attrition_by_overtime_and_satisfaction
-- Q: Do overtime and low job satisfaction go with higher attrition? (% of everyone hired since 2016 who has left)
SELECT
    overtime,
    CASE WHEN job_satisfaction <= 2 THEN 'Low (1-2)' ELSE 'High (3-4)' END AS satisfaction_band,
    COUNT(*) AS employees,
    SUM(CASE WHEN status = 'Resigned' THEN 1 ELSE 0 END) AS leavers,
    ROUND(100.0 * SUM(CASE WHEN status = 'Resigned' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_left
FROM employees
GROUP BY overtime, satisfaction_band
ORDER BY pct_left DESC;


-- name: 08_attrition_by_grade_last_12m
-- Q: Are junior grades losing more people than senior grades (Dec 2025 - Nov 2026)?
SELECT
    grade,
    SUM(CASE WHEN exit_date > '2025-12-01' AND exit_date <= '2026-11-30' THEN 1 ELSE 0 END) AS exits_12m,
    ROUND(100.0
        * SUM(CASE WHEN exit_date > '2025-12-01' AND exit_date <= '2026-11-30' THEN 1 ELSE 0 END)
        / ((SUM(CASE WHEN hire_date <= '2025-12-01'
                      AND (exit_date IS NULL OR exit_date > '2025-12-01') THEN 1 ELSE 0 END)
            + SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END)) / 2.0), 1) AS attrition_rate_pct
FROM employees
GROUP BY grade
ORDER BY grade;


-- name: 09_avg_salary_by_department_and_grade
-- Q: What does each department pay at each grade (active employees, INR lakh per year)?
SELECT
    department,
    ROUND(AVG(CASE WHEN grade = 'L1' THEN annual_salary_inr END) / 100000.0, 1) AS L1,
    ROUND(AVG(CASE WHEN grade = 'L2' THEN annual_salary_inr END) / 100000.0, 1) AS L2,
    ROUND(AVG(CASE WHEN grade = 'L3' THEN annual_salary_inr END) / 100000.0, 1) AS L3,
    ROUND(AVG(CASE WHEN grade = 'L4' THEN annual_salary_inr END) / 100000.0, 1) AS L4,
    ROUND(AVG(CASE WHEN grade = 'L5' THEN annual_salary_inr END) / 100000.0, 1) AS L5
FROM employees
WHERE status = 'Active'
GROUP BY department
ORDER BY department;
