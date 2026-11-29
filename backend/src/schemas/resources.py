from datetime import datetime, timezone


def utc(value: datetime | None):
    return value.replace(tzinfo=timezone.utc).isoformat() if value else None


def dataset_view(dataset, include_rows=False):
    item = {
        "id": dataset.id, "name": dataset.name, "count": len(dataset.rows),
        "checksum": dataset.checksum, "author": dataset.author, "created_at": utc(dataset.created_at),
    }
    if include_rows:
        item["rows"] = dataset.rows
    return item


def run_view(run, include_result=False):
    item = {
        "id": run.id, "dataset_id": run.dataset_id, "label": run.label, "parameter": run.parameter,
        "status": run.status, "error": run.error, "actor": run.actor,
        "model_version": run.model_version,
        "created_at": utc(run.created_at), "started_at": utc(run.started_at),
        "finished_at": utc(run.finished_at),
    }
    if include_result:
        item["result"] = run.result
    return item


def model_view(model):
    return {
        "id": model.id, "version": model.version, "status": model.status,
        "is_active": model.is_active, "gate_passed": model.gate_passed,
        "gate_reason": model.gate_reason, "lambda_yj": model.lambda_yj,
        "transform_mean": model.transform_mean, "transform_scale": model.transform_scale,
        "fit_sample_count": model.fit_sample_count,
        "holdout_sample_count": model.holdout_sample_count,
        "fit_scan_ids": model.fit_scan_ids, "dataset_checksum": model.dataset_checksum,
        "comparison": model.comparison, "actor": model.actor,
        "created_at": utc(model.created_at), "promoted_at": utc(model.promoted_at),
    }


def review_view(review):
    return {
        "id": review.id, "run_id": review.run_id, "decision": review.decision,
        "samples": review.samples, "note": review.note, "reviewer": review.reviewer,
        "created_at": utc(review.created_at),
    }


def audit_view(event):
    return {"actor": event.actor, "action": event.action, "subject": event.subject, "created_at": utc(event.created_at)}
