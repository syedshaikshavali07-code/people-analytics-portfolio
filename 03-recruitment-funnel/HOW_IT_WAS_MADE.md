# How Project 03 Was Made: Recruitment Funnel Analysis (Python)

A complete walkthrough: the recruitment metrics, every step of the notebook, what the code does, and how to rebuild it yourself.

**Files in this folder**

| File | What it is |
|---|---|
| `recruitment_funnel.ipynb` | The full notebook: code, outputs and explanations |
| `charts/*.png` | The 3 charts saved by the notebook |
| `README.md` | Summary of findings and recommendations |

---

## Part 1: Concepts you need

### 1.1 The hiring funnel
Every candidate moves through stages, and some drop out at each one:

```
Applied → Screened → Interviewed → Offered → Hired
```

It is called a **funnel** because it gets narrower at each stage. The analysis asks **where the biggest drops are** and **why**.

### 1.2 Recruitment metrics (learn these definitions; they come up in TA and HR analyst interviews)

| Metric | Formula | This project |
|---|---|---|
| **Stage conversion** | Candidates reaching a stage ÷ candidates at the previous stage | Applied → Screened 42.6% |
| **Hire rate (yield)** | Hires ÷ applications | 5.5% |
| **Offer acceptance rate** | Hires ÷ offers made | 73.3% |
| **Offer decline rate** | Declined ÷ offers made | 26.7% |
| **Time to offer** | Offer date − application date | Median 27 days |
| **Time to join / time to fill** | Joining date − application date | Median 71 days |
| **Quality of hire** | First-year performance rating of the hire | Avg 3.0-3.6 by source |
| **Cost per hire** | Sourcing cost ÷ hires (given per source in this data) | ₹8,000-₹95,000 |
| **Source effectiveness** | Comparing channels on hire rate, quality and cost together | Referrals best |

### 1.3 Median vs mean
For **time** measures, use the **median** (the middle value). A few very slow hires can pull the mean up a lot; the median isn't affected by these outliers.

### 1.4 The data structure
One row per candidate. Each stage has a date column (`screened_date`, `interview_date`, ...), filled only if the candidate reached that stage. `furthest_stage` says how far they got.

---

## Part 2: The notebook, step by step

### Step 1: Load the data

```python
dates = ["applied_date", "screened_date", "interview_date", "offer_date", "joining_date"]
df = pd.read_csv("../data/recruitment.csv", parse_dates=dates)
```

`parse_dates` turns the date columns into real dates so we can subtract them. Empty dates become `NaT` ("not a time", the date version of missing).

### Step 2: Build the funnel

```python
STAGES = ["Applied", "Screened", "Interviewed", "Offered", "Hired"]
df["stage_no"] = df["furthest_stage"].map({s: i for i, s in enumerate(STAGES)})

funnel = pd.DataFrame({"stage": STAGES,
                       "candidates": [(df["stage_no"] >= i).sum() for i in range(len(STAGES))]})
funnel["conversion_from_previous_pct"] = (100 * funnel["candidates"] / funnel["candidates"].shift()).round(1)
funnel["pct_of_applicants"] = (100 * funnel["candidates"] / funnel["candidates"].iloc[0]).round(1)
```

| Code | Meaning |
|---|---|
| `{s: i for i, s in enumerate(STAGES)}` | A dictionary: Applied → 0, Screened → 1 ... Hired → 4 |
| `.map(...)` | Converts each candidate's furthest stage into a number |
| `(df["stage_no"] >= i).sum()` | **Key idea:** someone who reached "Offered" (3) also passed Applied, Screened and Interviewed. So the count at a stage = everyone whose furthest stage is that stage **or later**. |
| `.shift()` | Moves the column down one row, so each stage is divided by the previous stage |
| `.iloc[0]` | The first row (Applied = 4,000) |

**Result:**

| Stage | Candidates | % of previous | % of applicants |
|---|---|---|---|
| Applied | 4,000 | | 100% |
| Screened | 1,705 | 42.6% | 42.6% |
| Interviewed | 554 | 32.5% | 13.8% |
| Offered | 300 | 54.2% | 7.5% |
| Hired | 220 | 73.3% | 5.5% |

**Reading it:** the biggest **absolute** drop is at CV screening (2,295 people rejected). The lowest **conversion rate** is screened → interviewed (32.5%).

**Funnel chart:** each bar's width = candidates ÷ 4,000, centred with `left=(1 - w) / 2` so it looks like a funnel. Labels show counts and conversion. Screening is highlighted in orange as the biggest drop.

### Step 3: Compare sourcing channels

```python
hired = df[df["stage_no"] == 4]
offered = df[df["stage_no"] >= 3]

src = df.groupby("source").agg(applications=("candidate_id", "size"),
                               cost_per_hire_inr=("source_cost_per_hire_inr", "first"))
src["hires"] = hired.groupby("source").size()
src["hire_rate_pct"] = (100 * src["hires"] / src["applications"]).round(1)
src["offer_acceptance_pct"] = (100 * hired.groupby("source").size() / offered.groupby("source").size()).round(1)
src["avg_first_year_rating"] = hired.groupby("source")["first_year_performance"].mean().round(2)
src["pct_hires_rated_4plus"] = (100 * hired.groupby("source")["first_year_performance"]
                                .apply(lambda s: (s >= 4).mean())).round(1)
```

| Code | Meaning |
|---|---|
| `.agg(applications=("candidate_id", "size"))` | Named aggregation: count rows per source |
| `("source_cost_per_hire_inr", "first")` | The cost is the same for every row of a source, so take the first |
| `hired.groupby("source").size()` | Hires per source; pandas lines it up with `src` by source name automatically |
| `.apply(lambda s: (s >= 4).mean())` | Share of hires rated 4 or 5 |

**Result:**

| Source | Applications | Hires | Hire rate | Offer acceptance | Avg rating | Cost per hire |
|---|---|---|---|---|---|---|
| Employee Referral | 551 | 69 | **12.5%** | **85.2%** | 3.52 | ₹25,000 |
| Recruitment Agency | 397 | 40 | 10.1% | 65.6% | 3.18 | **₹95,000** |
| Campus Hiring | 346 | 19 | 5.5% | 63.3% | 3.26 | ₹30,000 |
| LinkedIn | 1,027 | 44 | 4.3% | 71.0% | 3.00 | ₹40,000 |
| Company Careers Page | 463 | 17 | 3.7% | 77.3% | **3.59** | **₹8,000** |
| Naukri | 1,216 | 31 | 2.5% | 70.5% | 3.00 | ₹18,000 |

**Bubble chart (quality vs cost):** x = cost per hire, y = average rating, bubble size = number of hires. The best channels sit **top-left** (cheap and good). Each bubble is labelled directly so no legend is needed.

**Total spend** = hires × cost per hire. Agencies cost the most in total (₹38 lakh) despite average-quality hires.

### Step 4: Time to hire

```python
hired = hired.assign(
    days_to_screen=(hired["screened_date"] - hired["applied_date"]).dt.days,
    days_screen_to_interview=(hired["interview_date"] - hired["screened_date"]).dt.days,
    days_interview_to_offer=(hired["offer_date"] - hired["interview_date"]).dt.days,
    days_offer_to_join=(hired["joining_date"] - hired["offer_date"]).dt.days,
    time_to_offer=(hired["offer_date"] - hired["applied_date"]).dt.days,
    time_to_join=(hired["joining_date"] - hired["applied_date"]).dt.days,
)
```

- Subtracting two dates gives a time difference; `.dt.days` turns it into a number of days
- `.assign(...)` adds several new columns at once
- Only **hires** are used, since they're the only candidates with all dates

**Median days:** screening 5.5 → interview 12 → offer 9 → joining **44**. Time to offer 27, time to join 71.

**Timeline chart:** one stacked horizontal bar, with each segment = one step's median. The notice period (offer → joining) is orange because it's the biggest part. Labels are staggered at two heights so short segments don't overlap.

### Step 5: Offer declines

```python
offers = df[df["stage_no"] >= 3]
decl = offers.groupby("role_level").agg(offers=("candidate_id", "size"),
                                        declined=("offer_declined", lambda s: (s == "Yes").sum()))
decl["decline_rate_pct"] = (100 * decl["declined"] / decl["offers"]).round(1)
```

**Result:** overall 26.7% declined. Entry 28.3%, Mid 28.5%, Senior 12.5%. (Senior has only 32 offers, so treat that number with caution: small samples swing a lot.)

### Step 6: Findings and recommendations
In the last notebook cell and `README.md`: grow referrals, invest in the careers page, limit agencies, sharpen job descriptions, make faster offers, and engage candidates during the notice period.

---

## Part 3: How to rebuild it yourself

**In Google Colab**
1. Upload `recruitment_funnel.ipynb` to [Colab](https://colab.research.google.com)
2. Upload `recruitment.csv` using the folder icon
3. Change `"../data/recruitment.csv"` to `"recruitment.csv"`
4. **Runtime → Run all**

**In Excel (good practice for Week 2-3 of your plan)**
1. Open `recruitment.csv`
2. Pivot table: Rows = `source`, Values = count of `candidate_id`
3. Add a helper column `is_hired` = `IF(furthest_stage="Hired",1,0)` and sum it in the pivot → hires per source
4. Hire rate = hires ÷ applications. Compare with the notebook.

**Practice tasks**
1. Build the funnel **for each source separately**. Where does Naukri lose most candidates?
2. Compute **time to offer by department**. Which department is slowest?
3. Compute **cost per quality hire** = cost per hire ÷ share of hires rated 4+. Which source wins?
4. Make a line chart of **applications per month** (hint: `df["applied_date"].dt.to_period("M")`).
5. Compare **offer decline rates by source**.

---

## Part 4: Interview questions you should be ready for

**Q: Which recruitment metrics do you track, and how are they defined?**
Stage conversion, hire rate, offer acceptance, time to offer, time to fill, quality of hire and cost per hire. See the table in Part 1.

**Q: Why use the median for time to hire?**
Time data is skewed: a few very slow hires pull the mean up. The median shows the typical experience.

**Q: Which source would you invest in, and why?**
Employee referrals: the highest hire rate (12.5%), the highest offer acceptance (85%) and above-average quality, at a moderate cost. The careers page is the cheapest with the best quality, but low volume, so I'd invest in employer branding to grow it.

**Q: The agency has a good hire rate (10%). Why recommend cutting it?**
Its cost per hire is about 4× referrals and 12× the careers page, without better quality. It should be kept for hard-to-fill senior roles only.

**Q: What would you do about the 26.7% offer decline rate?**
Find out why (exit surveys for decliners: salary, counter-offers, slow process), make offers faster after the final interview, and discuss salary expectations and notice period before making the offer.

**Q: What's the biggest limitation of this analysis?**
Quality of hire is measured by one first-year rating, and cost per hire is a fixed estimate per source. In a real company I'd add retention after 1 year and the recruiters' time cost.
