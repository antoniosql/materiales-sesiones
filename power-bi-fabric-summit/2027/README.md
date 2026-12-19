# Autopsy of a Fabric migration: what the capacity bill said six months later

**Power BI & Fabric Summit 2027** · 22–26 February 2027 · online · Antonio Soto (Microsoft MVP, Fabric & Foundry)

> The migration was delivered on time. The architecture diagram was sound. Six months later the capacity bill had grown 40% and a third of the workspaces had no active users. This is the post-mortem, anonymised and with numbers.

The case is presented on **FraSoHome**, a fictional home-and-décor retailer. All data in this folder is synthetic, and the figures used in the session are an anonymised reconstruction.

## What's in this folder

### `cost-lab/` · the FraSoHome Cost Lab

These are the scripts behind the demos. Run them on your own tenant to reproduce the scenario:

- A small Fabric estate (an **F4** for "production" and an **F2** for monitoring), deliberately seeded with the cost and adoption mistakes from the session:
  - migrated reports nobody opens
  - training workspaces without a domain
  - duplicated import models refreshed 8 times a day
  - full reloads at month-end close
  - pilots left running
  - a pipeline owned by an external account
- **Twin Delta tables** built from the same source. One gets no maintenance (hourly small-file appends plus a daily full overwrite, with no `OPTIMIZE` or `VACUUM`). The other is maintained (incremental `MERGE`, auto compaction, V-Order and weekly `VACUUM`). A daily notebook measures both, so you can see where the hidden OneLake cost goes.
- The **30-minute monthly capacity review**: detect → attribute → decide → act → verify. The lab runs for 14 days "before" and 7 days "after", so both periods fit in the Capacity Metrics app's 14-day window.

⚠️ The lab **creates paid Azure resources**. At list price it costs roughly **US$500 for three weeks**, and it creates a budget with alerts for you. Read `cost-lab/README.md` before running anything. The instructions are in Spanish for now; an English version will follow.

### Slides

They will be published here after the event.

## The day-one kit (before go-live, not after)

1. Run a 90-day activity census and don't migrate the dead.
2. Install the Capacity Metrics app and the Chargeback app, and name a person who reviews them every week.
3. Set up an Activator alert on capacity events: 80% smoothed usage and capacity state changes.
4. Use workspace-level surge protection, with a *Mission critical* list owned by the business.
5. Review capacity overage. It is on by default, so set a deliberate spending threshold.
6. Restrict "Create workspaces" and publish a workspace contract: two owners, a domain, a cost centre and an expiry date.
7. Assign a default domain by security group and tag items with a cost centre.
8. Put Copilot and data agents on a Fabric Copilot capacity, and pause dev/test capacities on a schedule.
9. Make Delta hygiene the default: incremental loads, auto compaction, scheduled `VACUUM`, and shortcuts instead of copies.
10. Collect history from day 0 with FUAM or an equivalent. The admin APIs forget.

## Further reading

- [Capacity Metrics app](https://learn.microsoft.com/fabric/enterprise/metrics-app) · [Chargeback app](https://learn.microsoft.com/fabric/enterprise/chargeback-app)
- [Capacity overage](https://learn.microsoft.com/fabric/enterprise/capacity-overage-overview) · [Surge protection](https://learn.microsoft.com/fabric/enterprise/surge-protection) · [On-demand billing and F0](https://learn.microsoft.com/fabric/enterprise/on-demand-billing)
- [OneLake compute and storage consumption](https://learn.microsoft.com/fabric/onelake/onelake-consumption) · [Cross-workload table maintenance](https://learn.microsoft.com/fabric/fundamentals/table-maintenance-optimization)
- [Direct Lake: how it works (framing, guardrails, fallback)](https://learn.microsoft.com/fabric/fundamentals/direct-lake-how-it-works)
- [OneLake catalog – Govern](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern) · [Capacity events in Real-Time hub](https://learn.microsoft.com/fabric/real-time-hub/create-streams-fabric-capacity-overview-events)
- [FUAM and Fabric Cost Analysis (microsoft/fabric-toolbox)](https://github.com/microsoft/fabric-toolbox)

Feature status changes quickly. The links and statuses above were checked in December 2026.
