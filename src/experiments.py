"""A/B test analysis: sample-size planning, confidence intervals and significance testing.

Three simulated scenarios, each with a known true effect, show how the analysis behaves:
  checkout_redesign      real +1.5pp lift, test sized to detect it      -> should be significant
  recommendation_widget  no real effect                                 -> should not be significant
  free_shipping_banner   real +0.5pp lift, test sized for 1.5pp         -> underpowered: often missed,
                                                                           and a "win" overstates the effect
Because the data is simulated, the outcomes show the method, not real product findings.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass
class Scenario:
    name: str
    baseline_rate: float
    true_treatment_rate: float
    planned_mde: float  # minimum detectable effect (absolute) the test was sized for


SCENARIOS = [
    Scenario("checkout_redesign", 0.10, 0.115, 0.015),
    Scenario("recommendation_widget", 0.10, 0.10, 0.015),
    Scenario("free_shipping_banner", 0.10, 0.105, 0.015),
]


def required_sample_size(baseline: float, mde: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Users needed per group for a two-sided two-proportion z-test."""
    p1, p2 = baseline, baseline + mde
    p_bar = (p1 + p2) / 2
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_beta = stats.norm.ppf(power)
    numerator = (z_alpha * math.sqrt(2 * p_bar * (1 - p_bar))
                 + z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(numerator / mde ** 2)


def analyse(conv_a: int, n_a: int, conv_b: int, n_b: int, alpha: float = 0.05) -> dict:
    """Compare conversion of control (A) and treatment (B)."""
    rate_a, rate_b = conv_a / n_a, conv_b / n_b
    diff = rate_b - rate_a

    # Confidence interval for the difference (unpooled standard error)
    se = math.sqrt(rate_a * (1 - rate_a) / n_a + rate_b * (1 - rate_b) / n_b)
    z_crit = stats.norm.ppf(1 - alpha / 2)

    # Two-sided z-test (pooled standard error under the null hypothesis)
    pooled = (conv_a + conv_b) / (n_a + n_b)
    se_pooled = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    p_value = 2 * (1 - stats.norm.cdf(abs(diff / se_pooled)))

    # Sample ratio mismatch: was traffic really split 50/50?
    srm_p = stats.chisquare([n_a, n_b]).pvalue

    return {
        "control_users": n_a, "control_conversions": conv_a, "control_rate": round(rate_a, 4),
        "treatment_users": n_b, "treatment_conversions": conv_b, "treatment_rate": round(rate_b, 4),
        "abs_lift": round(diff, 4),
        "rel_lift": round(diff / rate_a, 4),
        "ci_low": round(diff - z_crit * se, 4),
        "ci_high": round(diff + z_crit * se, 4),
        "p_value": round(p_value, 4),
        "significant": bool(p_value < alpha),
        "srm_p_value": round(srm_p, 4),
    }


def run(seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for s in SCENARIOS:
        n_per_group = required_sample_size(s.baseline_rate, s.planned_mde)
        total = 2 * n_per_group
        n_b = int(rng.binomial(total, 0.5))         # random 50/50 assignment
        n_a = total - n_b
        conv_a = int(rng.binomial(n_a, s.baseline_rate))
        conv_b = int(rng.binomial(n_b, s.true_treatment_rate))
        result = analyse(conv_a, n_a, conv_b, n_b)
        rows.append({
            "scenario": s.name,
            "planned_mde": s.planned_mde,
            "required_per_group": n_per_group,
            "true_effect": round(s.true_treatment_rate - s.baseline_rate, 4),
            **result,
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print(run().to_string(index=False))
