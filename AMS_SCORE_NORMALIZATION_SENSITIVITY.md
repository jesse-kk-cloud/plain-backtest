# AMS score normalization sensitivity — exploratory, not a new formal run

## Why this sensitivity was necessary

The v4 revised proxy assigned 35/15/15/15/20 weights but replaced the unavailable 15-point valuation/rates input with 7.5 and the unavailable 20-point earnings/cash-flow input with 10. Its effective score maximum was therefore only 82.5. Under the inherited multiplier map, the 85–100 score band (5x) could never be reached. That is a structural scoring defect, not a market finding.

## Alternative tested

Using only the historical inputs actually present in the frozen snapshot, the available 65 weight points were rescaled to 100:

`normalized_score = (0.7 × trend + 0.7 × drawdown + 0.75 × VIX + market_confirmation) × 100 / 65`

This is a proxy-only sensitivity. It does not invent valuation, rates, earnings, cash-flow or breadth history. The same multiplier map, $200 VOO / $100 QQQ contribution schedules, cash reserve, SGOV/DTB3 yield proxy, 5 bp buy cost, and next-session adjusted-close execution proxy were retained. Scores were applied with a one-session lag.

## Results

| Symbol | Model | TWR CAGR | Max drawdown | XIRR | Ending equity | Ending cash | Mean target multiple |
|---|---|---:|---:|---:|---:|---:|---:|
| VOO | v4 revised neutral proxy | 13.59% | -30.34% | 13.34% | $2,664,991 | $83,586 | 0.929x |
| VOO | available-input normalized | 12.35% | -27.31% | 12.43% | $2,446,514 | $204,089 | 0.803x |
| QQQ | v4 revised neutral proxy | 10.33% | -82.98% | 14.45% | $7,677,393 | $27,226 | 1.275x |
| QQQ | available-input normalized | 9.53% | -80.60% | 14.27% | $7,432,161 | $76,949 | 1.252x |

Both versions remain below fixed 1x DCA in full-history TWR CAGR and ending equity. The normalized version reduces VOO maximum drawdown by about 3.03 percentage points and QQQ by about 2.37 points relative to v4 revised neutral proxy, but also lowers TWR CAGR by about 1.24 and 0.79 percentage points, respectively.

## Interpretation

- The neutral-placeholder version overstates the completeness of the 35/15/15/15/20 design and makes the top 5x tier unreachable.
- Renormalizing observed factors fixes that mechanical issue but does not establish that the resulting score is superior.
- Lower drawdown is purchased with more cash drag and lower ending equity in this historical comparison.
- This sensitivity does not include a VXN-based QQQ variant, full market breadth, valuation/rates history, or earnings/cash-flow quality.
- It was recomputed from the frozen v4 daily score components and exact snapshot inputs as an exploratory sensitivity. It is not a separate repository-managed formal run, has not been PyBroker-executed or validated by `validate_run`, and is not a walk-forward or locked holdout.

## Decision

Do not adopt either score mapping as a calibrated investment rule. Preserve fixed 1x as the benchmark. The next model iteration should test (a) a volatility-confirmed VIX/VXN component, (b) an explicit no-add / risk-off quality gate, and (c) cash-reserve deployment efficiency, while keeping the same cumulative external contribution budget. Only then proceed to frozen walk-forward and locked-test evaluation.
