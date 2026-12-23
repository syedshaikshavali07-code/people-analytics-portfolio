"""
Generate the synthetic HR datasets used across this portfolio.

All people, numbers and events here are made up. The data is simulated with
realistic patterns (attrition drivers, pay structures, hiring funnels) so the
analysis techniques can be shown without using any real employee data.

Run:  python generate_data.py
Creates: employees.csv, recruitment.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
OUT = Path(__file__).parent
AS_OF = pd.Timestamp("2026-11-30")

# --------------------------------------------------------------------------
# 1. Employee master (current + former employees)
# --------------------------------------------------------------------------
N = 2800   # everyone hired 2016-2026, current and former

departments = {
    # name: (share of headcount, salary multiplier)
    "Engineering": (0.32, 1.25),
    "Sales": (0.18, 1.00),
    "Customer Support": (0.15, 0.80),
    "Operations": (0.12, 0.90),
    "Marketing": (0.08, 1.05),
    "Finance": (0.07, 1.10),
    "Human Resources": (0.05, 0.95),
    "Product": (0.03, 1.30),
}
locations = ["Bangalore", "Hyderabad", "Pune", "Mumbai", "Chennai", "Delhi NCR"]
loc_p = [0.30, 0.20, 0.15, 0.13, 0.12, 0.10]

# Grade bands: L1 (entry) .. L6 (senior leader); base salary in INR
grade_base = {"L1": 450_000, "L2": 700_000, "L3": 1_050_000,
              "L4": 1_600_000, "L5": 2_500_000, "L6": 4_000_000}
grades = list(grade_base)
grade_p = [0.28, 0.27, 0.22, 0.13, 0.07, 0.03]
grade_min_exp = {"L1": 0, "L2": 2, "L3": 4, "L4": 7, "L5": 10, "L6": 14}

first_m = ["Aarav", "Vihaan", "Arjun", "Rohan", "Karan", "Rahul", "Aditya", "Siddharth",
           "Imran", "Faizan", "Vikram", "Sanjay", "Nikhil", "Pranav", "Harsh", "Ravi",
           "Manoj", "Suresh", "Abdul", "Joseph", "Tarun", "Varun", "Ankit", "Deepak"]
first_f = ["Ananya", "Priya", "Sneha", "Kavya", "Meera", "Divya", "Pooja", "Neha",
           "Lakshmi", "Ritu", "Ayesha", "Fatima", "Shreya", "Ishita", "Nandini", "Swati",
           "Anjali", "Rekha", "Sara", "Mary", "Tanvi", "Riya", "Simran", "Bhavana"]
last = ["Sharma", "Verma", "Reddy", "Nair", "Iyer", "Gupta", "Khan", "Rao", "Menon",
        "Das", "Joshi", "Mehta", "Kapoor", "Pillai", "Singh", "Patel", "Shaikh",
        "Bose", "Desai", "Kulkarni", "Fernandes", "Chopra", "Ali", "Naidu"]

dept_names = list(departments)
dept = rng.choice(dept_names, N, p=[departments[d][0] for d in dept_names])
gender = rng.choice(["Male", "Female"], N, p=[0.62, 0.38])
grade = rng.choice(grades, N, p=grade_p)
location = rng.choice(locations, N, p=loc_p)

min_exp = np.array([grade_min_exp[g] for g in grade])
total_exp = np.round(min_exp + rng.gamma(2.0, 1.4, N), 1)
age = np.clip(np.round(22 + total_exp + rng.normal(1.5, 1.5, N)), 21, 60).astype(int)

# Hire dates between 2016 and Oct 2026; the company grows, so later years hire more
days_span = (AS_OF - pd.Timestamp("2016-01-01")).days - 30
day_w = np.linspace(1.0, 2.2, days_span)
hire_date = pd.to_datetime("2016-01-01") + pd.to_timedelta(
    rng.choice(days_span, N, p=day_w / day_w.sum()), unit="D")

education = rng.choice(["Bachelor's", "Master's", "MBA", "Diploma", "PhD"], N,
                       p=[0.48, 0.25, 0.15, 0.10, 0.02])
marital = rng.choice(["Single", "Married"], N, p=[0.42, 0.58])

# Behaviour / experience features (1-4 Likert scales like most engagement surveys)
job_sat = rng.choice([1, 2, 3, 4], N, p=[0.14, 0.22, 0.36, 0.28])
env_sat = rng.choice([1, 2, 3, 4], N, p=[0.12, 0.22, 0.38, 0.28])
wlb = rng.choice([1, 2, 3, 4], N, p=[0.08, 0.24, 0.48, 0.20])
manager_rating = rng.choice([1, 2, 3, 4, 5], N, p=[0.05, 0.12, 0.38, 0.32, 0.13])
perf_rating = rng.choice([1, 2, 3, 4, 5], N, p=[0.04, 0.14, 0.46, 0.27, 0.09])
overtime_p = np.where(np.isin(dept, ["Engineering", "Customer Support", "Operations"]), 0.38, 0.22)
overtime = np.where(rng.random(N) < overtime_p, "Yes", "No")
commute_km = np.round(rng.gamma(2.2, 6.0, N), 1)
work_mode = rng.choice(["Hybrid", "Office", "Remote"], N, p=[0.55, 0.33, 0.12])
training_hours = rng.integers(0, 60, N)

# Salary: grade base x department x experience x performance x noise,
# plus a small unexplained gender gap (to be discovered in the pay equity project)
dept_mult = np.array([departments[d][1] for d in dept])
exp_within_grade = np.clip(total_exp - min_exp, 0, None)
salary = (np.array([grade_base[g] for g in grade]) * dept_mult
          * (1 + 0.03 * exp_within_grade)
          * (1 + 0.025 * (perf_rating - 3))
          * rng.normal(1.0, 0.07, N))
gap = np.where(gender == "Female", rng.normal(0.955, 0.02, N), 1.0)   # ~4.5% gap
salary = np.round(salary * gap, -3)

# Pay position vs. the median for the same grade + department (compa-ratio)
tmp = pd.DataFrame({"dept": dept, "grade": grade, "salary": salary})
band_median = tmp.groupby(["dept", "grade"])["salary"].transform("median").to_numpy()
compa = salary / band_median

years_since_promo = np.clip(np.round(rng.gamma(1.6, 1.3, N)), 0, 10).astype(int)

# --------------------------------------------------------------------------
# Attrition: logistic model of realistic drivers
# --------------------------------------------------------------------------
logit = (-2.05
         + 0.95 * (overtime == "Yes")
         - 0.45 * (job_sat - 2.5)
         - 0.30 * (env_sat - 2.5)
         - 0.30 * (wlb - 2.5)
         - 0.35 * (manager_rating - 3)
         - 2.2 * (compa - 1.0)
         + 0.16 * np.clip(years_since_promo - 2, 0, None)
         + 0.025 * (commute_km - 12)
         + 0.55 * (np.isin(grade, ["L1", "L2"]))
         + 0.35 * (marital == "Single")
         + 0.65 * (dept == "Customer Support")
         + 0.45 * (dept == "Sales")
         - 0.30 * (work_mode == "Remote")
         - 0.008 * (training_hours - 30)
         )
p_leave = 1 / (1 + np.exp(-logit))      # chance of leaving in any given year

# Time to exit: Weibull with shape < 1, so the risk is highest early in tenure
# (P(exit within year 1) = p_leave). People whose exit falls after AS_OF are still active.
shape = 0.85
rate = -np.log(1 - p_leave)
time_to_exit_years = (-np.log(rng.random(N)) / rate) ** (1 / shape)
exit_ts = hire_date + pd.to_timedelta(np.clip(time_to_exit_years * 365.25, 45, 40 * 365), unit="D")
left = np.asarray(exit_ts <= AS_OF)
exit_date = pd.Series(np.where(left, exit_ts, pd.NaT), dtype="datetime64[ns]")

exit_reason_choices = ["Better pay elsewhere", "Career growth", "Manager relationship",
                       "Work-life balance", "Relocation", "Higher studies", "Personal reasons"]
exit_reason = np.full(N, "", dtype=object)
for i in np.where(left)[0]:
    w = np.array([1.0, 1.0, 0.6, 0.6, 0.4, 0.25, 0.35])
    if compa[i] < 0.95: w[0] += 1.4
    if years_since_promo[i] >= 3: w[1] += 1.2
    if manager_rating[i] <= 2: w[2] += 1.5
    if overtime[i] == "Yes" or wlb[i] <= 2: w[3] += 1.2
    if commute_km[i] > 20: w[4] += 0.6
    exit_reason[i] = rng.choice(exit_reason_choices, p=w / w.sum())

end = np.where(left, exit_date, AS_OF)
tenure_years = np.round((pd.to_datetime(end) - hire_date).days / 365.25, 2)

names = [f"{rng.choice(first_m if g == 'Male' else first_f)} {rng.choice(last)}" for g in gender]

employees = pd.DataFrame({
    "employee_id": [f"EMP{1000 + i}" for i in range(N)],
    "name": names,
    "gender": gender,
    "age": age,
    "marital_status": marital,
    "education": education,
    "department": dept,
    "grade": grade,
    "location": location,
    "work_mode": work_mode,
    "hire_date": hire_date.date,
    "exit_date": exit_date.dt.date,
    "status": np.where(left, "Resigned", "Active"),
    "exit_reason": exit_reason,
    "tenure_years": tenure_years,
    "total_experience_years": total_exp,
    "annual_salary_inr": salary.astype(int),
    "years_since_last_promotion": np.minimum(years_since_promo, np.floor(tenure_years)).astype(int),
    "performance_rating": perf_rating,
    "manager_rating": manager_rating,
    "job_satisfaction": job_sat,
    "environment_satisfaction": env_sat,
    "work_life_balance": wlb,
    "overtime": overtime,
    "commute_distance_km": commute_km,
    "training_hours_last_year": training_hours,
})
employees.to_csv(OUT / "employees.csv", index=False)

# --------------------------------------------------------------------------
# 2. Recruitment pipeline (applications in 2025-2026)
# --------------------------------------------------------------------------
M = 4000
sources = {
    # source: (share, screen pass, interview pass, offer accept, quality boost, cost per hire INR)
    "Employee Referral": (0.14, 0.62, 0.42, 0.88, 0.45, 25_000),
    "LinkedIn": (0.26, 0.40, 0.30, 0.74, 0.15, 40_000),
    "Naukri": (0.30, 0.30, 0.24, 0.70, 0.00, 18_000),
    "Company Careers Page": (0.12, 0.42, 0.30, 0.80, 0.20, 8_000),
    "Recruitment Agency": (0.10, 0.55, 0.36, 0.66, 0.10, 95_000),
    "Campus Hiring": (0.08, 0.50, 0.33, 0.84, 0.05, 30_000),
}
src_names = list(sources)
src = rng.choice(src_names, M, p=[sources[s][0] for s in src_names])
req_dept = rng.choice(dept_names, M, p=[departments[d][0] for d in dept_names])
role_level = rng.choice(["Entry", "Mid", "Senior"], M, p=[0.45, 0.40, 0.15])
applied = pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 640, M), unit="D")

stage_order = ["Applied", "Screened", "Interviewed", "Offered", "Hired"]
reached = np.ones(M, dtype=int)  # index into stage_order of furthest stage reached
for i in range(M):
    s = sources[src[i]]
    lvl_adj = {"Entry": 1.05, "Mid": 1.0, "Senior": 0.85}[role_level[i]]
    if rng.random() < s[1] * lvl_adj:
        reached[i] = 2
        if rng.random() < s[2] * lvl_adj:
            reached[i] = 3
            if rng.random() < 0.55:
                reached[i] = 4
                if rng.random() < s[3]:
                    reached[i] = 5

days_to_screen = rng.integers(2, 10, M)
days_to_interview = rng.integers(5, 21, M)
days_to_offer = rng.integers(4, 15, M)
days_to_join = rng.integers(15, 75, M)   # notice periods in India are long

def stage_date(i, k):
    d = applied[i]
    steps = [0, days_to_screen[i], days_to_interview[i], days_to_offer[i], days_to_join[i]]
    return d + pd.Timedelta(days=int(sum(steps[:k])))

rows = []
for i in range(M):
    r = reached[i]
    hired = r == 5
    quality = np.nan
    if hired:
        quality = float(np.clip(np.round(rng.normal(3.1 + sources[src[i]][4], 0.7)), 1, 5))
    declined = (r == 4)
    rows.append({
        "candidate_id": f"CAN{50000 + i}",
        "requisition_department": req_dept[i],
        "role_level": role_level[i],
        "source": src[i],
        "applied_date": applied[i].date(),
        "screened_date": stage_date(i, 2).date() if r >= 2 else None,
        "interview_date": stage_date(i, 3).date() if r >= 3 else None,
        "offer_date": stage_date(i, 4).date() if r >= 4 else None,
        "joining_date": stage_date(i, 5).date() if hired else None,
        "furthest_stage": stage_order[r - 1],
        "offer_declined": "Yes" if declined else ("No" if hired else ""),
        "first_year_performance": quality,
        "source_cost_per_hire_inr": sources[src[i]][5],
    })
recruitment = pd.DataFrame(rows)
# keep only events that happened by the as-of date
recruitment = recruitment[pd.to_datetime(recruitment["applied_date"]) <= AS_OF]
recruitment.to_csv(OUT / "recruitment.csv", index=False)

print(f"employees.csv: {len(employees)} rows, {left.sum()} have left since 2016")
print(f"recruitment.csv: {len(recruitment)} rows, hires {(recruitment.furthest_stage == 'Hired').sum()}")
