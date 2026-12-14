# PipelineIQ — B2B Sales Intelligence Workspace

PipelineIQ is a portfolio prototype that converts a synthetic CRM CSV into a pipeline overview, operational action queue, data-quality review, and evidence-backed management brief.

## Features
- CRM CSV upload and required-column validation.
- Data-quality checks and critical-record holds.
- Rules-based overdue, stalled, near-term close, and urgency flags.
- Searchable and filterable sales action queue.
- Pipeline stage overview and KPI snapshot.
- CSV exports for action queues and data-quality exceptions.
- Deterministic management brief: Python calculates all displayed metrics, evidence, and owner comparisons.
- Optional local Ollama review questions. Ollama cannot create or change metrics, owner rankings, or factual findings.

## Run locally
Python 3.10+ recommended.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Upload a synthetic CRM CSV in the sidebar.

## Optional local AI
Install Ollama from https://ollama.com/download and run:

```bash
ollama pull qwen2.5:3b
```

The evidence-backed brief works without Ollama. Ollama is used only for optional neutral management questions. No paid API key is required.

## Required CSV columns
`opportunity_id`, `company_name`, `industry`, `sales_owner`, `deal_value`, `stage`, `created_date`, `last_activity_date`, `next_follow_up_date`, `expected_close_date`, `outcome`, `loss_reason`.

## Methodology
- Snapshot date: 11 November 2026 (fixed for reproducibility).
- Overdue follow-up: next follow-up date is before the snapshot date and outcome is open.
- Stalled: more than 14 days since last recorded activity.
- Approaching close: expected close date is between the snapshot date and 7 days after it.
- High urgency: both overdue follow-up and approaching close are true.
- Medium urgency: at least one operational risk is true, but High is not met.
- Low urgency: no active risk flag is present.

These are configurable operating rules, not universal sales benchmarks. Risk flags can overlap. Pipeline value is not realised revenue, bookings, or a forecast. The app does not send customer messages or update the source CRM.

## Privacy
Use synthetic or authorised data only. Never commit confidential CRM records, customer information, credentials, or secrets to a public repository.

## Limitations
- A single CRM snapshot cannot support historical stage conversion or cohort analysis without stage-history data.
- Risk flags are operational prompts, not win probabilities.
- Expected close dates are CRM fields, not guaranteed outcomes.
- Optional Ollama questions are qualitative prompts and should be reviewed by a human.
