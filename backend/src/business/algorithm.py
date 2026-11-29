from .passes import position, scraper_segments
from .reinspection import RESURVEY, assess_cell
from .surveys import mean_height, split_surveys
from .transforms import skewness, transformed_scores


def analyze(rows, parameter, transformer, model_version, excluded_sample_ids=()):
    """按指定的已注册模型版本计算待排格建议。

    excluded_sample_ids 中的格（本数据集上已经签发过的测格）不再排入新刮程。
    """
    fit, holdout, candidates = split_surveys(rows)
    holdout_scores = transformed_scores(transformer, holdout)
    excluded = set(excluded_sample_ids)
    pending = [point for point in candidates if point["sample_id"] not in excluded]
    if not pending:
        raise ValueError("待排测格都已签发，没有可排入新刮程的测格。")
    scores = transformed_scores(transformer, [mean_height(point) for point in pending])
    output = sorted(
        (assess_cell(point, score, parameter) for point, score in zip(pending, scores)),
        key=position,
    )
    for row in output:
        row["model_version"] = model_version
    segments = scraper_segments(output)
    remeasure = sum(row["decision"] == RESURVEY for row in output)
    return {
        "summary": (
            f"{len(output)} 格待交接，共形成 {len(segments)} 段模拟刮程，{remeasure} 格须重测，"
            f"采用模型版本 {model_version}。"
        ),
        "model_version": model_version,
        "rows": output,
        "metrics": [
            {"label": "采用模型版本", "value": model_version},
            {"label": "训练可信格数", "value": len(fit)},
            {"label": "独立留出可信格数", "value": len(holdout)},
            {"label": "Yeo–Johnson λ", "value": round(float(transformer.lambdas_[0]), 5)},
            {"label": "留出原始偏度", "value": skewness(holdout)},
            {"label": "留出变换偏度", "value": skewness(holdout_scores)},
            {"label": "已签剔除格数", "value": len(excluded)},
            {"label": "相邻高点刮程段数", "value": len(segments)},
        ],
        "notes": [
            "方向取决于实测高差的正负，变换分数用于模拟高点排程。留出数据不参与拟合。",
            "复测点的分数仅保留作为记录，双测头差值优先决定分流。",
            "刮程只表达同一条带可连续复核的格。交接端点单独列出签发后覆盖的区段。",
            "已签发测格保留其原模型版本，不再排入新刮程。",
        ],
    }
