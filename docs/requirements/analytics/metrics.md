# Metrics, freshness and retention

[Admin analytics](../analytics.md) · [Events](events.md) · [Grafana](grafana.md)

## Confirmed requirements

**MET-01** Include funnels, cohort analysis, retention, daily, weekly and monthly active users (DAU, WAU and MAU), token and cost attribution, and search conversion in the MVP.

**MET-02** Make freshness targets configurable in application settings. Account for processing, reporting refresh and dashboard display delays together.

| Metric | Default freshness |
| --- | --- |
| Credit balances | Live, read current committed balances |
| Execution status | 30 seconds |
| Execution statistics, email and AI processing | 1 minute |
| Search analytics | 5 minutes |
| Prompt popularity | 15 minutes |
| User engagement | Hourly |
| Retention and cohorts | Daily |

**MET-03** Automate cleanup with configurable retention periods.

| Data | Default retention |
| --- | --- |
| Raw analytics events | 90 days |
| Detailed analytical facts | 12 months |
| Daily aggregates | 3 years |
| Application logs | 14 days |
| Audit logs | 12 months |

Preserve eligible aggregates as source rows expire. The separate retention policy for private [execution history](../execution.md) remains open.

## Proposed definitions for review

| Measure | Calculation |
| --- | --- |
| Active users | Count distinct accounts creating, editing, forking or running a prompt in rolling 1, 7 or 30 day windows ending on the reporting date in UTC. |
| Cohort retention | Group users by signup week. Divide those active in week N by the original cohort size. Exclude incomplete observation weeks. |
| Funnel | Count distinct searches reaching each ordered step from search to result click to successful execution of the selected prompt within 30 minutes. |
| Search conversion | Divide converted searches by all searches, including zero-result searches. Count each search ID once. |
| Cost attribution | Group token counts and estimated cost by runner, provider, model and funding source. Separate personal key estimates from platform spend. |

## Acceptance checks

- Change a balance while scheduled refreshes are paused. The next live balance query reflects the change.
- Check each metric against its configured freshness target using a timestamped test action.
- Run cleanup on records straddling each cutoff. Verify expired details disappear and retained daily totals remain unchanged.
