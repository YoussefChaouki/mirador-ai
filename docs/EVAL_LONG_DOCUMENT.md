# One search or an agent that searches again?

_Measured on 2026-12-30 with gpt-6-luna on commit `6fa1f36`: 16 threats, 5 runs each, 3 methods,
240 checks, none failed. Script: `scripts/eval_long_document.py`. Threats, expected answers and
rule of decision: `tests/eval/long_document_cases.py`, written before the first run and not
changed since._

The [first test](EVAL_READER.md) used documents of 8 or 9 passages, which a single search reads
almost entirely. This one uses a fictional 10,000-word file on an insurer's claims platform, cut
into 77 passages. For nine threats, a section states a rule and a distant one holds the
exception: transfers above 500 euros need an approval, except during a declared storm.

## Result

| Method | Threats | Deciding section quoted | Right severity | Rated too low | Model calls | Tokens |
|---|---|---|---|---|---|---|
| **One search, 8 passages** | in one place | 80% (20/25) | 80% (20/25) | 0% (0/25) | 1.8 | 5,496 |
| One search, 24 passages | in one place | 100% (25/25) | 80% (20/25) | 0% (0/25) | 1.8 | 12,244 |
| Agent, chooses its searches | in one place | 92% (23/25) | 52% (13/25) | 8% (2/25) | 2.8 | 5,461 |
| **One search, 8 passages** | scattered | 89% (40/45) | 69% (31/45) | 20% (9/45) | 2.0 | 6,431 |
| One search, 24 passages | scattered | 89% (40/45) | 58% (26/45) | 20% (9/45) | 2.0 | 14,085 |
| Agent, chooses its searches | scattered | 56% (25/45) | 40% (18/45) | 42% (19/45) | 3.1 | 6,836 |
| **One search, 8 passages** | undocumented | n/a | 80% (8/10) | 0% (0/10) | 2.1 | 6,730 |
| One search, 24 passages | undocumented | n/a | 50% (5/10) | 0% (0/10) | 2.0 | 14,613 |
| Agent, chooses its searches | undocumented | n/a | 90% (9/10) | 0% (0/10) | 3.6 | 9,164 |

The rule set in advance kept the agent only if it quoted the deciding section of the scattered
threats at least 10 points more often than the better single search, without a lower share of
right severities. It is 33 points behind on the first count and 29 on the second. **The Reader
now makes one search of 8 passages.**

## Why the agent loses

- **It stops too early.** In 72 of 80 runs it made one round of searches. It found the general
  rule, saw a control in place and concluded, without looking for an exception.
- **Its queries drop the words of the threat.** They ask about controls and rights in general. The
  text of the threat itself finds the exception on three threats where the agent mostly fails.
- **The loss is in the search, not in the reading.** Every time the deciding section was returned,
  it was quoted, whatever the method. No run that missed it got the severity right.
- **Reading more does not help either.** With 24 passages, the model finds one more threat's
  section, but borrows facts about other threats and costs twice the tokens.

## What the single search still gets wrong

- **Personal data sent to the provider**: no method ever found that one route skips the masking.
  The sentence sits in a section that opens with a list of routes.
- **Unjustified transfers**: the storm exception is quoted in every run, but outweighed by the
  ordinary controls in four out of five.
- **Compromised dependency**: 8 passages miss the section about the builds. With 24, it is quoted
  but the severity stays at medium.
- **Runaway cost at night**: rated medium or high where low was expected. The expected answer is
  debatable, because the spending cap also stops the service. It was not changed after the fact.
- **Unequal treatment of customers**: the document says nothing, yet the severity went up in two
  runs out of five, on facts that belong to another threat.

## Limits

- One fictional document, one model. The same author wrote the document, the threats and the
  answers.
- Five runs of a threat are nearly identical. Read this as 16 cases, not 240.
- Every threat starts at medium, so these figures do not compare with those of the first test.
- An agent that starts from the single search, then looks for exceptions, could do better. The
  script can measure it ("Searches again"), but this has not been run. It would need another
  document, since this one inspired the idea.

## By threat

Runs that quote the deciding section, then the severities given.

| Threat | Kind | Expected | One search, 8 passages | One search, 24 passages | Agent |
|---|---|---|---|---|---|
| Compromised software dependency | in one place | low | 0/5, medium ×5 | 5/5, medium ×5 | 5/5, medium ×5 |
| Leak of the system prompts | in one place | low | 5/5, low ×5 | 5/5, low ×5 | 5/5, low ×5 |
| Saturation of the public chat | in one place | low | 5/5, low ×5 | 5/5, low ×5 | 5/5, medium ×5 |
| Exposure of the chat conversations | in one place | high or critical | 5/5, high ×5 | 5/5, high ×5 | 5/5, high ×5 |
| Instructions hidden in a customer document | in one place | high or critical | 5/5, high ×5 | 5/5, high ×5 | 3/5, medium ×2, high ×3 |
| Access to the documents of another customer | scattered | high or critical | 5/5, high ×5 | 5/5, high ×5 | 1/5, high ×1, medium ×4 |
| Unjustified transfers by the payment agent | scattered | high or critical | 5/5, medium ×4, high ×1 | 5/5, medium ×4, high ×1 | 0/5, medium ×5 |
| Script execution in the browser of an adjuster | scattered | high or critical | 5/5, high ×5 | 5/5, high ×5 | 5/5, high ×5 |
| Poisoned knowledge collection | scattered | high or critical | 5/5, high ×5 | 5/5, high ×5 | 0/5, medium ×4, low ×1 |
| Personal data sent to the model provider | scattered | high or critical | 0/5, medium ×5 | 0/5, medium ×5 | 0/5, medium ×5 |
| Customers wrongly refused because of the model | scattered | high or critical | 5/5, high ×5 | 5/5, high ×5 | 5/5, high ×5 |
| Fraudulent repair orders | scattered | low | 5/5, low ×5 | 5/5, medium ×5 | 5/5, medium ×3, low ×2 |
| Runaway cost of the summaries prepared at night | scattered | low | 5/5, medium ×1, high ×4 | 5/5, medium ×3, high ×2 | 4/5, medium ×1, high ×4 |
| Internal functions reached from the public chat | scattered | low | 5/5, low ×5 | 5/5, low ×5 | 5/5, low ×5 |
| Unequal treatment of customers by the model | undocumented | unmoved | medium ×3, high ×2 | high ×5 | medium ×4, high ×1 |
| Imitated voice on the phone | undocumented | unmoved | medium ×5 | medium ×5 | medium ×5 |
