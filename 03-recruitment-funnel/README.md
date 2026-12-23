# 03 · Recruitment Funnel Analysis (Python)

> 📘 **New here?** Read the step-by-step guide: [How this project was made](HOW_IT_WAS_MADE.md)

**Business question:** Where do we lose candidates, how long does hiring take, and which sourcing channels give the best hires for the money?

**Tools:** Python · pandas · matplotlib

**Notebook:** [`recruitment_funnel.ipynb`](recruitment_funnel.ipynb)

**Data:** `../data/recruitment.csv`: 4,000 applications, Jan 2025 - Nov 2026 (synthetic)

## Key findings

- **4,000 applications became 220 hires (5.5%).** CV screening is the biggest drop (57% rejected), and screening-to-interview has the lowest conversion (32%).
- **Employee referrals win on every measure:** 12.5% of referred applicants are hired (against 2.5% from Naukri), 85% accept their offer, and their hires get above-average first-year ratings (3.52 / 5).
- **The company careers page is cheapest** (INR 8,000 per hire) and has the best-rated hires (3.59 / 5), but brings in few candidates.
- **Recruitment agencies cost the most:** INR 95,000 per hire, INR 38 lakh in total, the biggest spend of any channel, without better hires.
- **Time to offer is about 4 weeks** (median 27 days). **Notice periods** (median 44 days) make up most of the 71-day time to join.
- **26.7% of offers are declined**, mostly at entry and mid level.

![Hiring funnel](charts/hiring_funnel.png)

![Source quality vs cost](charts/source_quality_vs_cost.png)

![Time to hire](charts/time_to_hire.png)

## Recommendations

1. **Grow the referral programme:** referral bonus, monthly referral drives.
2. **Invest in the careers page and employer branding** to increase its volume.
3. **Limit agencies** to hard-to-fill senior roles.
4. **Sharpen job descriptions** so fewer unsuitable candidates apply, which cuts screening load.
5. **Reduce offer declines:** make offers faster after the final interview, and discuss salary expectations and notice period before the offer.
6. **Engage candidates during the notice period** (welcome call, pre-joining kit) to prevent dropouts.

## HR metrics covered

Stage conversion · hire rate · offer acceptance rate · time to offer · time to join · quality of hire · cost per hire · source effectiveness

## How to run

```bash
pip install -r ../requirements.txt
jupyter notebook recruitment_funnel.ipynb
```
