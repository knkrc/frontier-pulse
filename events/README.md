# events/: AI-company decision log

A hand-curated, source-linked log of decisions by AI companies that may change how usable their
models are, such as price changes, rate-limit cuts, sudden deprecations, policy changes, quality
regressions and access restrictions. Frontier Pulse uses it to measure how such decisions move real
usage and to predict the impact of new ones.

Files: one YAML file per year (`2025.yaml`, `2026.yaml`). Each file holds a list of events. Validate
with `python -m pipeline events`.

## Schema

```yaml
- id: 2025-08-anthropic-claude-code-weekly-limits   # YYYY-MM-org-short-slug, unique
  date: 2025-08-28            # when it took effect for users (ISO date)
  announced: 2025-07-28       # optional: when it was announced, if different
  started: 2025-08-05         # optional, gradual events: when the problem began (≤ date)
  ended: 2025-09-18           # optional, gradual events: when it was fully fixed
  org: anthropic              # canonical org slug (same as in canonical_id)
  type: rate_limit_cut        # see "Types"
  models: []                  # canonical IDs affected; empty = org-wide
  surface: [subscription]     # api | subscription | consumer_app | open_weights
  severity: 2                 # 1 minor · 2 notable · 3 major (breadth × how hard it hits users)
  confidence: confirmed       # confirmed (company statement) | reported (credible press) | alleged
  title: "Weekly usage limits added to Claude Code subscriptions"
  summary: >
    One or two neutral, factual sentences. What changed, for whom.
  sources:
    - url: https://...
      publisher: Anthropic
      date: 2025-07-28
```

## Types

| type | Meaning | Expected direction for users |
|------|---------|------------------------------|
| `price_increase` | API price per token raised (incl. "same name, pricier tier") | − |
| `price_decrease` | API price cut | + |
| `rate_limit_cut` | Lower usage caps, quotas or free-tier allowances | − |
| `rate_limit_increase` | Higher caps or quotas | + |
| `deprecation` | Model retired or scheduled for retirement, or a pinned version silently re-pointed | − |
| `quality_regression` | Widely reported or acknowledged drop in output quality | − |
| `outage` | Major multi-hour service disruption | − |
| `policy_change` | ToS, privacy or data-training changes that affect users | − / ± |
| `access_restriction` | Cutting off customers, competitors, regions or third-party tools; new verification gates | − |
| `safety_incident` | Model behaviour incident with wide coverage | − |
| `corporate_controversy` | Company decision outside the product (e.g. a contract or partnership) that triggers boycotts | − |
| `open_weight_release` | Weights of a strong model released | + (for that org's ecosystem) |

Model **launches** are not logged here. Launch dates come from the data (`models.first_seen`), so they
are controlled for automatically.

## Editorial rules

- **Neutral wording.** Describe what happened, not what we think of it. Whether a decision was a
  mistake is for the impact study and the reader to judge; the log does not pass judgement.
- **At least one public source per event**, preferably the company's own announcement. Press reports
  are fine with `confidence: reported`. Anything only rumoured on social media is `alleged` and is
  excluded from training unless it is later confirmed.
- **Dates are effective dates.** When an announcement precedes the change, record both. For
  gradual problems such as quality regressions, `date` is when the company acknowledged the issue,
  and `started` / `ended` bound the period users were affected.
- Corrections go through pull requests. Disputed entries are discussed in the PR, not silently
  removed.
