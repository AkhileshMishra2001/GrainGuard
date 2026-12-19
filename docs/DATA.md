# Dataset and evaluation card

The corpus was generated for this prototype from invented business metadata using fixed Python random seeds. No row-level production data or company catalog is used. Training data was prepared with AI assistance. Review representative cases and labels before reuse. All business definitions are illustrative.

| Split | Domains | Rows | Purpose |
| --- | --- | ---: | --- |
| Train | Invoices, bookings, purchase orders, payroll, trips, returns, loans, campaigns, work orders, projects | 1,800 | 360 related groups of five examples |
| Dev | Contracts and subscriptions | 180 | Choose the recipe and review failure cases |
| Test | Claims, retail orders, shipments | 270 | 54 groups held out by business domain and schema naming convention |
| Stress | Rail tickets, returns desk, donations, subscriber identity, store receipts, parcel tracking | 30 | Six separately authored synthetic scenarios with less templated language |

The diagnostic is small and some topics overlap the generated domains. It has no independent human audit. Keep it separate. The main splits share six task families and some wording, so even a large gain is evidence for this generated task only. Different random seeds by split keep ordering reproducible. The data files record the candidate list and expected answer. The model receives only a prompt and the single expected label during supervised training. Group, domain, ID and gold label are excluded from the input.

## Labels

Each prompt contains a field name, optional meaning and four ordered catalog rows. A–D indicate a unique supporting current candidate. ASK means the supplied meaning is underspecified and multiple interpretations remain. NONE means the requested meaning is absent among current candidates. A retired source does not qualify. A copied total may be displayed when explicitly requested but cannot be summed across repeated rows.

Each scenario contains three answerable requests, one ambiguous request and one request whose target was retired or replaced by an incompatible alternative. Candidate position varies across scenarios. The train distribution is A 265, B 276, C 272, D 267, ASK 360 and NONE 360. The six families are grain, net versus gross amounts, currency, event timing, status history and identifier scope.

## Evidence to report

- Exact decision accuracy equals the number of labels matching the expected answer divided by all examples. Whitespace is stripped. Other text, blank output or multiple labels count as invalid and wrong.
- Selection precision measures correct field selections among outputs A–D. Coverage is the share of all examples on which a field was selected. Read them together.
- Report wrong selections, ASK recall and NONE recall separately. Report false selections on ASK/NONE as a percentage of all such cases.
- The all-correct group metric requires every related decision to be correct. Paired uncertainty estimates resample whole groups 3,000 times. They are descriptive because templates and domains are correlated.
- For real deployment, measure whether the true column appears in the shortlist separately from how well the model selects among supplied candidates.
- The SQL illustration is a deterministic check on three synthetic IDs. It cannot establish real savings or loss prevention.

## Harder data for another iteration

Ask analysts to rewrite training-only requests in their own words without seeing the candidate descriptions. Include terms such as posting date versus service date, currency conversion, source IDs versus global IDs, missing options and deliberate underspecification. Have a second reviewer check each answer. Split by organization and time, strip all sensitive metadata, and recheck release permissions. Do not adapt to errors from the released test set and then present it as a fresh evaluation.
