# How Project 04 Was Made: Pay Equity Analysis (Python, statistics)

A complete walkthrough: the pay equity concepts, the statistics, every step of the notebook, and how to rebuild it yourself.

**Files in this folder**

| File | What it is |
|---|---|
| `pay_equity_analysis.ipynb` | The full notebook: code, outputs and explanations |
| `charts/*.png` | The 2 charts saved by the notebook |
| `README.md` | Summary of findings and recommendations |

---

## Part 1: Concepts you need

### 1.1 Raw gap vs adjusted gap (the core idea)

| | Raw (unadjusted) gap | Adjusted gap |
|---|---|---|
| **Compares** | All women vs all men | Women vs men **in comparable jobs** |
| **Answers** | "Do women earn less overall?" | "Are women paid less for the **same** work?" |
| **Driven by** | Representation (e.g. fewer women in senior roles) and unequal pay | Unequal pay only |
| **This project** | 5.2% | **4.2%** |

**Why both matter:** a raw gap can exist even with perfectly equal pay for equal work, if women are concentrated in lower grades. The **adjusted gap** is what equal-pay laws and audits focus on.

### 1.2 Compa-ratio
```
Compa-ratio = Employee's salary ÷ Median salary for the same department and grade
```
1.00 = at the peer median, 0.90 = 10% below peers, 1.10 = 10% above. A standard compensation-team metric.

### 1.3 Linear regression (simply)
Regression finds the best-fitting equation linking salary to several factors at once:

```
log(salary) = intercept + b1×is_female + b2×grade + b3×department + b4×location
              + b5×experience + b6×performance
```

The coefficient **b1** for `is_female` is the pay difference for women **while holding all the other factors equal**. That is the adjusted gap.

### 1.4 Why log(salary)?
- Pay differences are naturally **percentages** (a 5% raise), not fixed rupee amounts
- With log(salary), a coefficient of −0.0425 means about **−4.2%** (exactly: `exp(−0.0425) − 1 = −4.16%`)
- It also reduces the pull of very high salaries

### 1.5 Statistical significance

| Term | Meaning | This project |
|---|---|---|
| **Standard error** | How uncertain the coefficient estimate is | 0.0039 |
| **t-statistic** | Coefficient ÷ standard error. Above ~2 (or below −2) is significant | −10.97 |
| **p-value** | The chance of seeing a gap this large if the true gap were zero. Below 0.05 = significant | 5.8 × 10⁻²⁷ (essentially 0) |
| **95% confidence interval** | The range the true gap very likely lies in | 3.4% to 4.9% |
| **R-squared** | Share of salary differences explained by the model (0-1) | 0.987 |

The interval doesn't include 0, so the gap is real, not chance.

### 1.6 Dummy variables
Regression needs numbers, so categories become 0/1 columns (`grade_L2`, `department_Sales` ...). One category per variable is left out as the **baseline** (`drop_first=True`), and the others are compared with it.

---

## Part 2: The notebook, step by step

### Step 1: Load the data, keep active employees

```python
df = pd.read_csv("../data/employees.csv")
act = df[df["status"] == "Active"].copy()
```

Pay equity is about **current** pay, so only the 1,487 active employees are used (520 women, 967 men).

### Step 2: Raw gap

```python
med = act.groupby("gender")["annual_salary_inr"].median()
raw_gap = med["Female"] / med["Male"] - 1
```

Median women ₹9,41,500 vs men ₹9,93,000 → **5.2% lower**. The median is used because salaries are skewed by a few very high earners.

### Step 3: Gap within each grade

```python
by_grade = act.pivot_table(index="grade", columns="gender", values="annual_salary_inr", aggfunc="median")
by_grade["women_vs_men_pct"] = (100 * (by_grade["Female"] / by_grade["Male"] - 1)).round(1)
```

`pivot_table` works like an Excel pivot table: grades in rows, gender in columns, median salary in the cells.

| Grade | Women vs men |
|---|---|
| L1 | −2.5% |
| L2 | **−8.9%** |
| L3 | −3.2% |
| L4 | +0.4% |
| L5 | −6.4% |
| L6 | −5.5% |

Women are paid less in 5 of 6 grades. The chart colours negative bars orange and positive bars blue.

### Step 4: Adjusted gap with regression

**4a. A small regression function written with NumPy**, so every step is visible:

```python
def ols(y, X):
    Xv, yv = X.to_numpy(float), y.to_numpy(float)
    beta, *_ = np.linalg.lstsq(Xv, yv, rcond=None)        # 1. best-fit coefficients
    resid = yv - Xv @ beta                                # 2. errors (actual − predicted)
    n, k = Xv.shape
    sigma2 = resid @ resid / (n - k)                      # 3. error variance
    se = np.sqrt(np.diag(sigma2 * np.linalg.inv(Xv.T @ Xv)))   # 4. standard errors
    t = beta / se                                         # 5. t-statistics
    p = 2 * stats.t.sf(np.abs(t), n - k)                  # 6. p-values (two-sided)
    r2 = 1 - (resid @ resid) / ((yv - yv.mean()) @ (yv - yv.mean()))   # 7. R-squared
    ...
```

| Step | What it does |
|---|---|
| 1 | `lstsq` (least squares) finds the coefficients that make predictions closest to the actual salaries |
| 2 | Residuals = how far each prediction is from the actual value |
| 3-4 | Standard OLS formulas for how uncertain each coefficient is |
| 5-6 | Converts uncertainty into a t-stat and p-value using the t-distribution (from SciPy) |
| 7 | R² = 1 − (unexplained variation ÷ total variation) |

*(In real work you'd use the `statsmodels` library, which prints all of this in one table. Writing it by hand shows you understand what's underneath.)*

**4b. Build the inputs:**

```python
X = pd.get_dummies(act[["gender", "grade", "department", "location"]], drop_first=True).astype(float)
X["total_experience_years"] = act["total_experience_years"]
X["performance_rating"] = act["performance_rating"]
X.insert(0, "intercept", 1.0)
X = X.rename(columns={"gender_Male": "is_male"})
X["is_female"] = 1 - X.pop("is_male")
y = np.log(act["annual_salary_inr"])
```

- `get_dummies(..., drop_first=True)` creates the 0/1 columns
- `intercept` = a column of 1s (the starting value of the equation)
- `drop_first` dropped "Female" by default (alphabetically first), so the code flips it to `is_female`. That way the coefficient reads directly as "women vs men".

**4c. Results:**

| | coef | std_err | t | p |
|---|---|---|---|---|
| is_female | −0.0425 | 0.0039 | −10.97 | ≈ 0 |
| total_experience_years | +0.0278 | 0.0009 | 31.08 | ≈ 0 |
| performance_rating | +0.0272 | 0.0020 | 13.79 | ≈ 0 |

- **is_female −0.0425 → women earn 4.2% less than comparable men**
- Each year of experience adds about 2.8%; each performance point adds about 2.7% (both make sense, which is a good sanity check)
- R² = 0.987: the model explains almost all pay variation (synthetic data is very clean; real data usually gives 0.7-0.9)

**4d. Confidence interval:**
```python
lo, hi = np.exp(coef - 1.96 * se) - 1, np.exp(coef + 1.96 * se) - 1
```
1.96 standard errors either side of the estimate = 95% confidence. Result: **−4.9% to −3.4%**.

**Sanity check:** the data generator planted a ~4.5% gap. The regression found 4.2%, so the method recovers what's really there.

### Step 5: Compa-ratio by gender

```python
act["compa_ratio"] = act["annual_salary_inr"] / act.groupby(["department", "grade"])["annual_salary_inr"].transform("median")
```

| | Median compa-ratio | % below 0.90 |
|---|---|---|
| Women | 0.97 | **20.0%** |
| Men | 1.01 | 9.0% |

**Chart:** two outline histograms showing the **% of each group** (not counts, since there are almost twice as many men, which would make women's bars look small). Women's curve sits to the left of men's.

### Step 6: Cost to close the gap

```python
women["equal_pay_salary"] = women["annual_salary_inr"] / (1 + adj_gap)
women["adjustment_inr"] = (women["equal_pay_salary"] - women["annual_salary_inr"]).clip(lower=0)
```

- If women earn 4.16% less, a comparable man's salary = her salary ÷ (1 − 0.0416)
- `.clip(lower=0)` ensures no negative adjustments
- **Result:** ₹2.85 crore a year = **1.52% of total payroll** (₹188 crore), about ₹54,858 per woman. Engineering is the largest share (₹114 lakh) because it is the biggest department.

This is a simple, company-wide estimate. In practice, compensation teams review each person individually.

### Step 7: Findings, recommendations, limitations
In the last cell and `README.md`. **Always state limitations:** the model only controls for factors in the data. Skills or role scope could explain some differences.

---

## Part 3: How to rebuild it yourself

**In Google Colab:** upload the notebook and `employees.csv`, change the path to `"employees.csv"`, then **Runtime → Run all**.

**In Excel (good practice)**
1. Filter `employees.csv` to Active
2. Pivot table: Rows = grade, Columns = gender, Values = **median** salary. Excel pivots don't do median directly, so use `=MEDIAN(IF(...))` or the AVERAGE as an approximation.
3. Compute women vs men % per grade and compare with Step 3.
4. Excel's **Data Analysis ToolPak → Regression** can run the regression too, once you create 0/1 columns.

**Practice tasks**
1. Run the regression **without** grade. How does the gender coefficient change, and why?
2. Calculate the adjusted gap **for each department separately**. Where is it largest?
3. Use `statsmodels` (`pip install statsmodels`) and compare its output with the hand-written `ols` function.
4. Instead of the company-wide gap, compute each woman's **individual** shortfall versus the regression prediction for a man with her profile, then total the shortfalls.
5. In `data/generate_data.py`, set the women's salary factor to `1.0`, regenerate, and rerun. The adjusted gap should be close to 0.

---

## Part 4: Interview questions you should be ready for

**Q: What's the difference between the raw and adjusted gender pay gap?**
The raw gap compares all women with all men and mixes representation with pay. The adjusted gap compares women and men in similar jobs (same grade, department, location, experience, performance) and isolates unequal pay for comparable work.

**Q: How did you measure the adjusted gap?**
A linear regression of log salary on gender plus grade, department, location, experience and performance rating. The gender coefficient was −0.0425, so women earn about 4.2% less than comparable men. It is significant (p < 0.001, 95% CI 3.4%-4.9%).

**Q: Why log salary?**
Pay differences are proportional, so log makes coefficients read as percentages, and it reduces the influence of very high salaries.

**Q: What is compa-ratio and why use it?**
Salary ÷ peer median for the same job level. It shows where each person sits in their range. In this data 20% of women are below 0.90, against 9% of men.

**Q: What would you recommend?**
A budgeted equity adjustment (about 1.5% of payroll), pay checks on every offer and promotion, an annual pay equity audit, and manager guidance on pay decisions.

**Q: What are the limitations?**
Omitted factors (skills, role scope, market premiums) could explain part of the gap, so flagged cases need individual review. Controlling for grade can also *hide* unfairness if women are promoted more slowly. That's worth a separate analysis of promotion rates.
