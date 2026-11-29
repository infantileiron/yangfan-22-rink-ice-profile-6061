"""高差模型重训与换版门控。

门控规则（同一份原留出测次）：
1. 候选模型变换后的总体留出偏度，绝对值严格小于当前生效模型——整体更接近零；
2. 每个条带的变换偏度绝对值都不大于当前生效模型——各条带都不变差。
两条同时满足才允许换版；首版模型没有基线，注册即生效。
"""

from .surveys import FIT, HOLDOUT, GAUGE_LIMIT_MM, gauge_gap, mean_height, split_surveys
from .transforms import fit_reference, model_params, rebuild_reference, skewness, transformed_scores

STRIP_NAMES = ("东侧", "中线", "西侧")
MIN_STRIP_HOLDOUT = 3


def _reliable(rows, split):
    return [row for row in rows if row["split"] == split and gauge_gap(row) <= GAUGE_LIMIT_MM]


def _strip_skew(strip, holdout_rows, baseline, candidate):
    group = [mean_height(row) for row in holdout_rows if row["strip"] == strip]
    if len(group) < MIN_STRIP_HOLDOUT:
        raise ValueError(f"留出测次在{strip}的可信格不足 {MIN_STRIP_HOLDOUT} 个，无法比较分条带偏度。")
    entry = {
        "strip": strip,
        "sample_count": len(group),
        "raw_skew": skewness(group),
        "candidate_transformed_skew": skewness(transformed_scores(candidate, group)),
    }
    if baseline is not None:
        entry["baseline_transformed_skew"] = skewness(transformed_scores(baseline, group))
    return entry


def train_candidate(rows, baseline_params):
    """拟合候选模型并在同一批留出可信格上与基线做偏度对比，返回门控结论。"""
    fit_values, holdout_values, _ = split_surveys(rows)
    fit_rows = _reliable(rows, FIT)
    holdout_rows = _reliable(rows, HOLDOUT)
    candidate = fit_reference(fit_values)
    baseline = rebuild_reference(baseline_params) if baseline_params else None

    strips = [_strip_skew(strip, holdout_rows, baseline, candidate) for strip in STRIP_NAMES]
    overall = {
        "sample_count": len(holdout_values),
        "raw_skew": skewness(holdout_values),
        "candidate_transformed_skew": skewness(transformed_scores(candidate, holdout_values)),
    }
    if baseline is not None:
        overall["baseline_transformed_skew"] = skewness(transformed_scores(baseline, holdout_values))

    if baseline is None:
        gate_passed, gate_reason = True, "首版模型注册，无历史基线可比较。"
    else:
        overall_ok = abs(overall["candidate_transformed_skew"]) < abs(overall["baseline_transformed_skew"])
        worse_strips = [
            entry["strip"]
            for entry in strips
            if abs(entry["candidate_transformed_skew"]) > abs(entry["baseline_transformed_skew"])
        ]
        gate_passed = overall_ok and not worse_strips
        reasons = []
        if not overall_ok:
            reasons.append("总体留出偏度未比当前生效模型更接近零")
        if worse_strips:
            reasons.append(f"{'、'.join(worse_strips)}条带偏度变差")
        gate_reason = "门控通过：总体偏度更接近零且各条带均未变差。" if gate_passed else "门控拒绝：" + "；".join(reasons) + "。"

    return {
        "params": model_params(candidate),
        "fit_sample_count": len(fit_rows),
        "holdout_sample_count": len(holdout_rows),
        "fit_scan_ids": sorted({row["scan_id"] for row in fit_rows}),
        "holdout_scan_ids": sorted({row["scan_id"] for row in holdout_rows}),
        "comparison": {"overall": overall, "strips": strips},
        "gate_passed": gate_passed,
        "gate_reason": gate_reason,
    }
