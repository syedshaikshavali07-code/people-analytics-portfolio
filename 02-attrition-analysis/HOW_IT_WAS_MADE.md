# How Project 02 Was Made: Attrition Analysis & Risk Model (Python)

A complete walkthrough: the concepts, every step of the notebook, what each piece of code does, how to read the results, and how to rebuild it yourself.

**Files in this folder**

| File | What it is |
|---|---|
| `attrition_analysis.ipynb` | The full Jupyter notebook: code, outputs and explanations |
| `charts/*.png` | The 3 charts saved by the notebook |
| `README.md` | Summary of findings and recommendations |

---

## Part 1: Concepts you need

### 1.1 The business question
*"Why do new joiners leave within 2 years, and which current new joiners are most at risk?"*

Early attrition is expensive: the company pays to hire and train someone, then loses them before they become fully productive.

### 1.2 Defining the target (the most important decision in the project)

The **target** is what we want to predict: `left_within_2y` (1 = left within 730 days of joining, 0 = didn't).

**Why not just "left vs stayed"?** Someone hired last month has had almost no time to leave, so they would count as a "stayer" and make the analysis misleading. So:
- Only people hired **on or before 30 Nov 2024** are used (everyone had a full 2 years)
- That gives **2,086 employees**, and **34.9%** left within 2 years

> This is called handling **exposure time** or **observation window**. Mentioning it in an interview shows real analytical maturity.

### 1.3 Data leakage
**Leakage** is when the model uses information that wouldn't be known at prediction time, or that *is* the answer. That makes the model look great in testing and useless in real life.

Removed for leakage: `tenure_years` (leavers have short tenure *because* they left), `exit_date`, `exit_reason`, `status`.

### 1.4 Fairness: sensitive attributes
`gender`, `age` and `marital_status` are **not** used as model inputs. A model that scores employees for HR action must not treat people differently on protected characteristics.

### 1.5 Machine learning terms

| Term | Plain meaning |
|---|---|
| **Feature** | An input column the model uses (e.g. overtime, manager rating) |
| **Train/test split** | Train on 75% of the data; test on the 25% the model has never seen, to check it works on new people |
| **Stratify** | Keep the same % of leavers in the train and test sets |
| **One-hot encoding** | Turns a text column (department) into 0/1 columns (`department_Sales` = 1 or 0), since models need numbers |
| **`drop="first"`** | Drops one category per column as the **baseline** (here Customer Support), so the others are compared with it |
| **Standard scaling** | Rescales numeric columns to average 0 and spread 1, so features measured in different units (km vs 1-5 ratings) are comparable |
| **Logistic regression** | A model that outputs a **probability** (0 to 1) of a yes/no outcome. Simple and explainable, which is why it is the standard first model in HR analytics |
| **Pipeline** | Chains preparation steps and the model together, so the same steps are applied to training data, test data and new employees |

### 1.6 Measuring model quality

| Metric | Meaning | This project |
|---|---|---|
| **ROC AUC** | How well the model **ranks** leavers above stayers. 0.5 = coin flip, 1.0 = perfect, 0.7-0.8 = useful | **0.746** |
| **Confusion matrix** | Counts of correct and wrong predictions | See Step 6 |
| **Precision** (for "Left") | Of the people flagged high risk, how many actually left | 0.61 |
| **Recall** (for "Left") | Of the people who actually left, how many were flagged | 0.52 |

### 1.7 Odds ratio (how to explain the model)
Each logistic regression coefficient converts to an **odds ratio** with `exp(coefficient)`:
- **> 1** raises the odds of leaving (e.g. 2.61 = odds × 2.6)
- **< 1** lowers the odds (e.g. 0.62 = odds about 38% lower)
- **= 1** has no effect

For scaled numeric features, the odds ratio is **per 1 standard deviation** increase.

---

## Part 2: The notebook, step by step

### Step 1: Imports and chart style

```python
import pandas as pd, numpy as np, matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, classification_report, confusion_matrix
```

- **pandas** handles tables, **numpy** does maths, **matplotlib** draws charts
- **scikit-learn (sklearn)** provides the model and the preparation tools
- The colour settings: blue for data, orange to highlight, grey for axes

### Step 2: Load and check the data

```python
df = pd.read_csv("../data/employees.csv", parse_dates=["hire_date", "exit_date"])
df.isna().sum()[lambda s: s > 0]
df["status"].value_counts()
```

- `parse_dates` makes pandas treat those columns as real dates, so date maths works
- **Missing values:** only `exit_date` and `exit_reason` (1,487 each), which are blank for active staff, exactly as expected. **Always check missing values and explain them.**
- 1,487 Active, 1,313 Resigned

### Step 3: Create the target and compa-ratio

```python
AS_OF = pd.Timestamp("2026-11-30")
CUTOFF = AS_OF - pd.DateOffset(years=2)                 # 30 Nov 2024

df["compa_ratio"] = df["annual_salary_inr"] / df.groupby(["department", "grade"])["annual_salary_inr"].transform("median")

days_to_exit = (df["exit_date"] - df["hire_date"]).dt.days
df["left_within_2y"] = (df["exit_date"].notna() & (days_to_exit <= 730)).astype(int)

model_df = df[df["hire_date"] <= CUTOFF].copy()
```

| Code | Meaning |
|---|---|
| `groupby([...]).transform("median")` | For each row, the median salary of that person's department + grade. `transform` keeps one value per row (unlike `agg`, which collapses to one per group). |
| `(exit_date - hire_date).dt.days` | Days between joining and leaving (NaN for active staff) |
| `exit_date.notna() & (days <= 730)` | True only if they left AND within 730 days |
| `.astype(int)` | True/False → 1/0 |
| `df[df["hire_date"] <= CUTOFF]` | Keeps only people with a full 2-year window |

### Step 4: Explore the drivers (EDA)

```python
def rate_by(col):
    return (model_df.groupby(col)["left_within_2y"]
            .agg(employees="size", early_attrition="mean")
            .assign(early_attrition=lambda t: (t["early_attrition"] * 100).round(1)))
```

**Trick:** the **mean of a 0/1 column = the % of 1s**. So the mean of `left_within_2y` is the early attrition rate.

The function is reused for each driver:

| Driver | Lowest group | Highest group |
|---|---|---|
| Department | Finance 20.4% | Customer Support 43.9% |
| Overtime | No: 28.4% | Yes: 47.7% |
| Job satisfaction | 4: 26.6% | 1: 51.4% |
| Manager rating | 5: 22.8% | 1: 66.7% |
| Pay vs peers | Above peers: 30.9% | Below peers: 39.3% |

`pd.cut(compa_ratio, [0, 0.95, 1.05, 9], labels=[...])` groups compa-ratio into three bands: below, at, and above peers.

**Charts made here:**
- **Department bar chart:** Customer Support highlighted in orange, with a dashed line for the company average (34.9%)
- **Four small charts side by side** (overtime, satisfaction, manager rating, pay band) with the same y-axis (`sharey=True`), so the bars can be compared fairly

### Step 5: Build the model

```python
categorical = ["department", "grade", "location", "work_mode", "education", "overtime"]
numeric = ["job_satisfaction", "environment_satisfaction", "work_life_balance", "manager_rating",
           "performance_rating", "compa_ratio", "commute_distance_km", "training_hours_last_year",
           "total_experience_years"]

X = model_df[categorical + numeric]      # inputs
y = model_df["left_within_2y"]           # target

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)

model = Pipeline([
    ("prep", ColumnTransformer([
        ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), categorical),
        ("num", StandardScaler(), numeric),
    ])),
    ("clf", LogisticRegression(max_iter=1000)),
])
model.fit(X_train, y_train)
proba = model.predict_proba(X_test)[:, 1]
```

| Code | Meaning |
|---|---|
| `test_size=0.25` | 1,564 people for training, 522 for testing |
| `stratify=y` | Both sets keep ~35% leavers |
| `random_state=42` | The same split every run (reproducible) |
| `ColumnTransformer` | Applies one-hot encoding to text columns and scaling to numeric columns |
| `handle_unknown="ignore"` | If a new category appears later, don't crash |
| `max_iter=1000` | Gives the model enough steps to finish fitting |
| `.fit(X_train, y_train)` | **Training**: the model learns the coefficients |
| `predict_proba(X_test)[:, 1]` | Each test person's probability of leaving (column 1 = "left") |

**Result:** ROC AUC = **0.746**.

### Step 6: Turn probabilities into "high risk" flags

```python
threshold = np.quantile(proba, 0.70)      # the score above which the top 30% sit
flag = (proba >= threshold).astype(int)
```

Why the top 30%? HR can't run stay interviews for everyone, so we flag a manageable group. Results on the 522 test employees:

|  | Flagged low risk | Flagged high risk |
|---|---|---|
| **Actually stayed** | 278 ✅ | 62 (false alarm) |
| **Actually left** | 87 (missed) | 95 ✅ |

- **Recall = 95 ÷ (95 + 87) = 52%:** flagging 30% of people catches 52% of leavers. Random flagging would catch only about 30%.
- **Precision = 95 ÷ (95 + 62) = 61%:** 6 in 10 flagged people really left.

### Step 7: Explain the model with odds ratios

```python
names = model.named_steps["prep"].get_feature_names_out()
coefs = pd.Series(model.named_steps["clf"].coef_[0], index=names)
odds = np.exp(coefs)
```

- `get_feature_names_out()` gives the column names after one-hot encoding
- `coef_[0]` holds the learned coefficients
- `np.exp(...)` converts each coefficient to an odds ratio

| Feature | Odds ratio | Read as |
|---|---|---|
| Works overtime | **2.61** | Overtime multiplies the odds of leaving early by 2.6 |
| Commute distance | 1.22 | Longer commute → slightly higher risk |
| Total experience | 1.12 | Small effect |
| Performance rating | 0.96 | Almost no effect |
| Training hours | 0.86 | More training → lower risk |
| Pay vs peers | 0.78 | Better pay position → lower risk |
| Work-life balance | 0.78 | Better balance → lower risk |
| Environment satisfaction | 0.75 | |
| Job satisfaction | 0.66 | Happier → much lower risk |
| Manager rating | **0.62** | A better manager → the biggest reduction in risk |

The chart shows these as bars going right (orange, increase risk) or left (blue, reduce risk) from 1.0.

### Step 8: Score current new joiners

```python
current = df[(df["status"] == "Active") & (df["hire_date"] > CUTOFF)].copy()
current["risk_score"] = model.predict_proba(current[categorical + numeric])[:, 1]
low_cut = np.quantile(proba, 0.40)
current["risk_band"] = pd.cut(current["risk_score"], [0, low_cut, threshold, 1],
                              labels=["Low", "Medium", "High"], include_lowest=True)
```

- **Who:** 565 active employees who joined in the last 2 years (still inside the risk window)
- **Bands** use the cut-offs from the test set: below the 40th percentile = Low, 40th-70th = Medium, above the 70th = High
- **Result:** 121 High, 159 Medium, 285 Low
- By department: Sales has the highest share of high-risk new joiners (33.3%), then Customer Support (30.2%)
- The notebook ends with an **example action list** (top 10 by risk score). In real life HR would use this for stay interviews.

### Step 9: Findings and recommendations
Written in the last cell of the notebook and in `README.md`. Always end an analysis with **what HR should do**, not just numbers.

---

## Part 3: How to rebuild it yourself

**In Google Colab (no install)**
1. Go to [colab.research.google.com](https://colab.research.google.com) → **File → Upload notebook** → choose `attrition_analysis.ipynb`
2. Click the folder icon on the left → upload `employees.csv`
3. In the load cell, change `"../data/employees.csv"` to `"employees.csv"`
4. **Runtime → Run all**

**Better for learning: build it from a blank notebook.** Type each step yourself, using this guide, and only check the original when you're stuck.

**Practice tasks**
1. Add `years_since_last_promotion` as a feature. Does AUC change? (Think: could it leak information?)
2. Change the window from 2 years to **1 year** (365 days, cutoff Nov 2025). How do the results change?
3. Try a `RandomForestClassifier` instead of logistic regression and compare the AUC. Which is easier to explain to HR?
4. Flag the top **20%** instead of 30%. What happens to precision and recall?
5. Make a chart of early attrition by **work_mode**.

---

## Part 4: Interview questions you should be ready for

**Q: Why did you define the target as "left within 2 years"?**
Comparing all leavers with all current staff is biased, because recent joiners haven't had time to leave. A fixed 2-year window, measured only for people hired at least 2 years ago, gives everyone the same chance to leave.

**Q: What is data leakage, and how did you avoid it?**
Using information that's part of the outcome or unavailable at prediction time. I removed tenure, exit date, exit reason and status.

**Q: Why logistic regression and not a more complex model?**
It's explainable: HR leaders need to know *why* someone is at risk, and odds ratios answer that. It's also a strong baseline. I'd try tree models next, and keep them only if they're clearly better.

**Q: What does an AUC of 0.75 mean?**
If you pick one leaver and one stayer at random, the model gives the leaver the higher risk score about 75% of the time. Useful, but not perfect.

**Q: Explain precision and recall to an HR manager.**
Recall: of everyone who left, how many we warned you about (52%). Precision: of everyone we warned you about, how many really left (61%).

**Q: What is an odds ratio of 2.61 for overtime?**
Employees on overtime have 2.6 times the odds of leaving early compared with similar employees without overtime, holding the other factors constant.

**Q: Why did you exclude gender and age?**
Using protected attributes to score individuals for HR action is unfair and risky legally. The model should rely on things HR can act on, like overtime, manager quality and pay position.

**Q: How should HR use the risk scores?**
To prioritise supportive actions like stay interviews and check-ins, never for negative decisions about a person. The model should also be checked for fairness across groups before real use.
