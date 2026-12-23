# How the Data Was Made

This guide explains, step by step, how [`generate_data.py`](generate_data.py) creates the two datasets used in every project. Read it first: once you understand how the data was built, you will understand why each project finds what it finds.

---

## 1. Why synthetic data?

Real employee data (salaries, exits, performance ratings) is **confidential**, and sharing it publicly would break privacy rules and company policy. So this portfolio uses **synthetic data**: a fictional company, invented by a Python script.

The trick is to make the fake data **behave like real HR data**: people on overtime leave more often, senior grades earn more, referrals convert better. Then the analysis methods work exactly as they would on a real company's data.

> **Interview line:** "I generated a synthetic dataset with realistic HR patterns, because real employee data is confidential. The methods carry over directly to real HRIS data."

**Important:** because the patterns were *built in*, the projects are really showing that the methods can *find* known patterns. They are not discoveries about the real world.

---

## 2. Key ideas used in the script

| Idea | What it means here |
|---|---|
| **Random number generator with a seed** | `rng = np.random.default_rng(42)`. The seed (42) means the "random" data comes out **exactly the same every time** you run the script, so results can be reproduced. |
| **`rng.choice(options, N, p=[...])`** | Picks from a list with set probabilities, e.g. 62% Male, 38% Female. |
| **Gamma distribution** | Produces positive, right-skewed numbers (most values small, a few large). Used for experience and commute distance. |
| **Normal distribution** | The classic bell curve. Used for "noise", the small random variation in salaries. |
| **Logistic function** | Turns a score into a probability between 0 and 1. Used to decide how likely each person is to leave. |
| **As-of date** | `AS_OF = 2026-11-30`. The data is a snapshot taken on this date. Anything after it hasn't happened yet. |

---

## 3. Dataset 1: `employees.csv` (2,800 people)

Everyone hired between **Jan 2016 and Oct 2026**, both current employees and people who resigned.

### Step 3.1: Basic profile

Each person is given:

| Column | How it is created |
|---|---|
| `department` | 8 departments with set shares: Engineering 32%, Sales 18%, Customer Support 15%, Operations 12%, Marketing 8%, Finance 7%, HR 5%, Product 3% |
| `gender` | 62% Male, 38% Female |
| `grade` | L1 (entry) to L6 (senior leader). Most people are junior: L1 28%, L2 27%, L3 22%, L4 13%, L5 7%, L6 3% |
| `location` | Bangalore 30%, Hyderabad 20%, Pune 15%, Mumbai 13%, Chennai 12%, Delhi NCR 10% |
| `total_experience_years` | The grade's minimum experience (L1 = 0, L2 = 2, L3 = 4, L4 = 7, L5 = 10, L6 = 14) plus a random extra amount (gamma distribution) |
| `age` | 22 + experience + about 1.5 years, kept between 21 and 60 |
| `education`, `marital_status`, `work_mode` | Random picks with realistic shares (e.g. 55% Hybrid, 33% Office, 12% Remote) |
| `name` | A random common Indian first name (matching gender) plus a random last name. Nobody real. |

### Step 3.2: Hire dates (the company is growing)

Hire dates are spread from 2016 to Oct 2026, but **later dates are more likely** (weights rise from 1.0 to 2.2 over the period), because a growing company hires more each year. That's why hires rise from 171 in 2016 to 385 in 2025.

### Step 3.3: Survey and work features

| Column | Scale | Notes |
|---|---|---|
| `job_satisfaction`, `environment_satisfaction`, `work_life_balance` | 1-4 | Like the IBM HR dataset and most engagement surveys |
| `manager_rating`, `performance_rating` | 1-5 | Most people rated 3 |
| `overtime` | Yes / No | 38% Yes in Engineering, Customer Support and Operations; 22% elsewhere |
| `commute_distance_km` | km | Gamma distribution, average about 13 km |
| `training_hours_last_year` | 0-59 | Random |

### Step 3.4: Salary formula

Salary is built up like a real pay structure:

```
salary = grade base pay
       × department multiplier      (Product 1.30, Engineering 1.25 ... Customer Support 0.80)
       × (1 + 3% for each year of experience above the grade minimum)
       × (1 + 2.5% for each performance point above 3)
       × random noise (about ±7%)
       × 0.955 for women only       ← a deliberate ~4.5% gender gap
```

Grade base pay: L1 ₹4.5 lakh, L2 ₹7 lakh, L3 ₹10.5 lakh, L4 ₹16 lakh, L5 ₹25 lakh, L6 ₹40 lakh.

The **gender gap is built in on purpose**, so that Project 04 (Pay Equity) has a real gap to detect. The regression in that project finds 4.2%, very close to the 4.5% that was planted. This is a good check that the method works.

### Step 3.5: Compa-ratio

`compa-ratio = salary ÷ median salary for the same department and grade`

- 1.00 = paid exactly at the peer median
- below 1.00 = paid less than peers (a risk for attrition)

This feeds into the attrition step below. Projects 02 and 04 recalculate it from the CSV.

### Step 3.6: Who leaves? (the attrition model)

Each person gets a **risk score** made of these drivers:

| Driver | Effect on risk |
|---|---|
| Overtime = Yes | **Strong increase** (+0.95) |
| Lower job satisfaction | Increase (−0.45 per point) |
| Lower environment satisfaction | Increase (−0.30 per point) |
| Lower work-life balance | Increase (−0.30 per point) |
| Lower manager rating | Increase (−0.35 per point) |
| Paid below peers (compa-ratio) | Increase (−2.2 × (compa-ratio − 1)) |
| Years since last promotion above 2 | Small increase (+0.16 per year) |
| Longer commute | Small increase (+0.025 per km above 12) |
| Junior grade (L1/L2) | Increase (+0.55) |
| Single | Increase (+0.35) |
| Customer Support / Sales | Increase (+0.65 / +0.45) |
| Remote work | Decrease (−0.30) |
| More training hours | Small decrease |

The score goes through the **logistic function** to become a **yearly probability of leaving**, averaging about 15%.

### Step 3.7: When do they leave?

Real attrition is highest in the **first year** and then falls. To copy that, the script draws a "time until exit" for each person from a **Weibull distribution** (shape 0.85, which means risk is highest early and declines over time).

- If the exit date falls **on or before 30 Nov 2026**, the person is `Resigned`, with that `exit_date`.
- If it falls **after**, they are still `Active`.

Result: 1,313 resigned and 1,487 active, about 15% attrition a year, and 44% of leavers going in their first year. All of this matches typical Indian industry patterns.

### Step 3.8: Exit reasons

Each leaver gets one reason, chosen with weights that depend on their profile:
- paid below 0.95 of peers → "Better pay elsewhere" is more likely
- 3+ years without promotion → "Career growth" more likely
- manager rating 1-2 → "Manager relationship" more likely
- overtime or poor work-life balance → "Work-life balance" more likely
- commute over 20 km → "Relocation" more likely

### Step 3.9: Tenure and promotion

- `tenure_years` = (exit date, or 30 Nov 2026 for active staff) − hire date
- `years_since_last_promotion` is capped at tenure, since you can't wait longer for a promotion than you've worked there

---

## 4. Dataset 2: `recruitment.csv` (4,000 applications)

Job applications from **Jan 2025 to Oct 2026**.

### Step 4.1: Each application gets

- a `source` (where the candidate came from)
- a `requisition_department` (same shares as employees)
- a `role_level`: Entry 45%, Mid 40%, Senior 15%
- an `applied_date`

### Step 4.2: Moving through the funnel

Every candidate starts at **Applied**. At each stage a "dice roll" decides whether they move on. The pass rates depend on the source:

| Source | Share of applicants | Pass screening | Pass interview | Accept offer | Quality boost | Cost per hire (₹) |
|---|---|---|---|---|---|---|
| Employee Referral | 14% | 62% | 42% | 88% | +0.45 | 25,000 |
| LinkedIn | 26% | 40% | 30% | 74% | +0.15 | 40,000 |
| Naukri | 30% | 30% | 24% | 70% | 0 | 18,000 |
| Company Careers Page | 12% | 42% | 30% | 80% | +0.20 | 8,000 |
| Recruitment Agency | 10% | 55% | 36% | 66% | +0.10 | 95,000 |
| Campus Hiring | 8% | 50% | 33% | 84% | +0.05 | 30,000 |

Also:
- **Senior roles** pass less often (pass rates × 0.85); entry roles slightly more often (× 1.05)
- After the interview stage, **55%** receive an offer
- Stages: Applied → Screened → Interviewed → Offered → Hired. `furthest_stage` records how far each candidate got.

Because these rates are random draws, the actual results in Project 03 come out close to, but not exactly equal to, the table. That is normal sampling variation.

### Step 4.3: Dates

Each step adds a random number of days:
- application → screening: 2-9 days
- screening → interview: 5-20 days
- interview → offer: 4-14 days
- offer → joining: 15-74 days (Indian notice periods are long)

Dates are filled in only for stages the candidate actually reached.

### Step 4.4: Quality of hire

For hires, `first_year_performance` = 3.1 + the source's quality boost + random noise, rounded and kept between 1 and 5. That's why referral hires score higher on average.

### Step 4.5: Offer declines

`offer_declined = Yes` for candidates who got an offer but didn't join.

**Note:** 6 candidates who accepted offers have joining dates after 30 Nov 2026 (they are still serving notice). They are counted as hires because they accepted.

---

## 5. How to regenerate the data

```bash
cd data
python generate_data.py
```

Output:
```
employees.csv: 2800 rows, 1313 have left since 2016
recruitment.csv: 4000 rows, hires 220
```

Because the seed is fixed, you get exactly the same files every time. Change `SEED = 42` to another number to get a different (but similar) company.

---

## 6. Practice tasks

1. Open `employees.csv` in Excel. Make a pivot table of **status by department**. Which department has the most resignations?
2. In the script, change the overtime effect from `0.95` to `0.2` and regenerate. Rerun Project 02: what happens to the overtime odds ratio?
3. Change the women's salary factor from `0.955` to `1.0` (no gap) and rerun Project 04. Does the adjusted gap disappear?
4. Explain to a friend, in 3 sentences, why the target in Project 02 is "left within 2 years" instead of just "left".
