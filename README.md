# GrainGuard

After a database migration, the same SQL query reports \$600 in payments instead of \$320. The column is still called `paid_amount`, but each row now represents a service line. A claim with three lines gets counted three times.

GrainGuard helps analysts find the right column for a report and check whether the numbers still match after a migration. The demo uses synthetic claims.

## Run the demo

From the project folder, run the following with Python 3.11 or 3.12. The demo uses only the standard library.

```bash
python app.py
```

Open [GrainGuard](http://127.0.0.1:8765/) and select **Claim total**. Switch between **Before migration** and **After migration** to see why the total changed.

| Calculation | Total | What happened |
| --- | ---: | --- |
| Original report | $320 | Each claim appears once. |
| Same query after migration | $600 | The full payment repeats on every service line. |
| `SUM(DISTINCT paid_amount)` | $200 | Two claims paid $120 each. SQL counts that amount once. |
| `SUM(net_paid_usd)` from `finance.settlement` | $320 | Each claim contributes one payment. |

Now select **Move $10 between two claims**. The total still matches, but GrainGuard flags both claims because it compares payments by claim ID.

## How it chooses a column

Search for `paid_amount` to see every exact match. Add a description such as “net paid total once per claim” to narrow the search.

GrainGuard shortlists candidates from the catalog. A local model ranks them and either selects a column, asks for clarification or reports that none of the candidates fit. Separate checks flag retired columns and repeated totals. The [SQL checks](engine.py) in the demo use a fixed [sample database](data/proof.sql).

## Local model results

The model trained on 1,800 synthetic examples. Both methods saw the same four candidates per question. A correct answer could be a column, a request for clarification or a rejection of all four options.

| Test set | Keyword matching | Local model |
| --- | ---: | ---: |
| 270 questions from held-out domains | 65.19% | 90.00% |
| 30 conversational questions | 33.33% | 30.00% |

The model made 8 incorrect column selections on the held-out set, down from 24 with keyword matching. It struggled with conversational wording and selected a column on only 2 of 30 questions.

[Dataset and evaluation details](docs/DATA.md) · [Adaption training workflow](docs/ADAPTION.md)
