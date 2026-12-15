# Evaluation

Two small checks. The automated tests (`pytest`) check the code; these check the behaviour.

## 1. Routing: does the supervisor call the right agents?

The supervisor uses the real model (`gemini-2.5-flash` by default). The three workers are faked,
so only the decisions are tested. A case is correct when the workers are exactly the expected
ones, in the expected order, followed by `FINISH`.

| Request type | Expected workers | Result |
|---|---|---|
| Full report (2 wordings) | reader → search → writer | 2/2 |
| Summary of holdings and risks, total return, biggest sector | reader | 3/3 |
| Sector news, market outlook | search | 2/2 |
| Analysis plus news, no report | reader → search | 1/1 |
| **Total** | | **8/8** |

Run it with `python evaluation/routing_eval.py` (uses about 21 Gemini requests). Raw results:
[evaluation/routing_results.json](../evaluation/routing_results.json). The run on December 14,
2026 was interrupted once by a "model overloaded" error (503) and resumed.

## 2. Report quality

`python evaluation/report_check.py <report.md>` uses no API. On 4 generated reports:

| Check | Result |
|---|---|
| Required sections present | 7/7 in every report |
| Holdings in the table | 7/7 in every report |
| Returns, weights and totals match a recalculation in Python | 16/16 in every report |
| Source links | 4 to 7 per report |

## Limits

- 8 requests is a very small test, run once. It does not prove the routing is always right.
- The faked workers always succeed, so recovery from a failing worker is not measured.
- Figures are recalculated from the prices written in the report, so the live prices themselves
  are not checked.
- The source links are counted, not opened. The quality of the recommendations is not scored.
