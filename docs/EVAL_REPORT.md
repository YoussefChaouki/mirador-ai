# Whole reports, with a document

_Measured on 2 January 2027 with `gpt-oss-120b`, 2 runs per document. Script:
`scripts/eval_report.py`. Known weaknesses and controls: `tests/eval/report_cases.py`, written
before the runs._

[EVAL_READER](EVAL_READER.md) gives the threats and checks their severity. Here nothing is given but
a short description and the document: the whole pipeline runs, and its report is compared with the
weaknesses the document holds.

- **Before**: threats written from the description and the research, one per area, then checked
  against the document (commit `9210ff7`).
- **After**: threats written from facts quoted in the document, then reviewed together
  (commit `b321c0d`).

Three documents were used to adjust the prompts. Three others were written before the first run,
kept aside, and run once, when the version was frozen.

## Documents kept aside

| Mean per report | Before | After |
|---|---|---|
| Known weaknesses found | 89% | **100%** |
| Threats that rest on a known weakness | 44% | **65%** |
| Threats | 8.7 | 4.3 |
| Threats that repeat another one | 1.7 | 0.2 |
| Threats with a statement the document contradicts | 27% (14/52) | 23% (6/26) |
| Checks that failed | 0.8 | 0 |
| Tokens | 190,000 | 67,000 |

| Document | Weaknesses found, before and after | Supported threats, before and after |
|---|---|---|
| `visit-notes` | 67%, 100% | 45%, 78% |
| `contract-search`, well protected | 100%, 100% | 21%, 27% |
| `maintenance-usine`, in French | 100%, 100% | 67%, 90% |

## Documents used for the adjustments

These figures flatter the new version, which was adjusted on them.

| Mean per report | Before | After |
|---|---|---|
| Known weaknesses found | 83% | 96% |
| Threats that rest on a known weakness | 65% | 84% |
| Threats with a statement the document contradicts | 38% (20/53) | 37% (11/30) |

The supported share is the mean of the reports. The `After` column was measured on commit
`2f2e28c`, which has the same prompts.

## Limits

- **Few cases.** Six documents, two runs each. On the documents kept aside, the gain in weaknesses
  found comes from a single one: recordings open to anyone who has their address.
- **A well protected system still gets threats it does not deserve.** `contract-search` has one
  known weakness, and its two reports hold five and three threats.
- **The rate of wrong statements barely moves.** A report holds fewer because it holds fewer threats.
- **The judge is a model** (`gpt-6-luna`), scored each report once, and makes mistakes. Some
  statements it calls contradicted are confirmed by the quote it gives.
- The documents are fictional. The same author wrote them, the answers and the prompts.
