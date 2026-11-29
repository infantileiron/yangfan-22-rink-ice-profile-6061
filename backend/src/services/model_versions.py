from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from src.business.modeling import train_candidate
from src.config.settings import Session
from src.constants.workflow import Decision, Stage
from src.models.base import utcnow
from src.models.model_version import ModelVersion
from src.models.review import Review
from src.models.run import Run
from src.schemas.resources import model_view
from src.services import datasets
from src.services.audit import record
from src.utils.csv_data import digest

ACTIVE = "active"
ARCHIVED = "archived"
REJECTED = "rejected"


def params_of(model):
    return {
        "lambda_yj": model.lambda_yj,
        "transform_mean": model.transform_mean,
        "transform_scale": model.transform_scale,
    }


def active_model(db):
    return db.scalar(select(ModelVersion).where(ModelVersion.is_active.is_(True)))


def version_by_name(db, version):
    model = db.scalar(select(ModelVersion).where(ModelVersion.version == version))
    if model is None:  # 注册表只增不删，缺失属于数据损坏，快速失败而不是静默换版。
        raise HTTPException(500, f"运行绑定的模型版本 {version} 已不存在，请联系管理员。")
    return model


def _next_version(db):
    return f"v{db.scalar(select(func.count()).select_from(ModelVersion)) + 1}"


def _register(db, rows, baseline, actor):
    """训练候选并写入注册表；门控通过时在同一事务内原子换版。"""
    result = train_candidate(rows, params_of(baseline) if baseline else None)
    item = ModelVersion(
        version=_next_version(db),
        lambda_yj=result["params"]["lambda_yj"],
        transform_mean=result["params"]["transform_mean"],
        transform_scale=result["params"]["transform_scale"],
        fit_sample_count=result["fit_sample_count"],
        holdout_sample_count=result["holdout_sample_count"],
        fit_scan_ids=result["fit_scan_ids"],
        dataset_checksum=digest(rows),
        comparison=result["comparison"],
        gate_passed=result["gate_passed"],
        gate_reason=result["gate_reason"],
        actor=actor,
    )
    if result["gate_passed"]:
        # 单事务内撤下旧版、提升新版，保证任意时刻只有一个生效模型。
        db.execute(
            update(ModelVersion).where(ModelVersion.is_active.is_(True))
            .values(is_active=False, status=ARCHIVED)
        )
        item.is_active = True
        item.status = ACTIVE
        item.promoted_at = utcnow()
    else:
        item.is_active = False
        item.status = REJECTED
    db.add(item)
    try:
        db.flush()
    except IntegrityError as exc:
        raise HTTPException(409, "已有重训任务在处理，请勿重复提交。") from exc
    return item


def ensure_active_model(db, rows, actor):
    """领取排程单时确保存在生效模型；无模型时用本批数据注册首版。"""
    model = active_model(db)
    if model is not None:
        return model, False
    model = _register(db, rows, None, actor)
    record(db, actor, "model_bootstrapped", model.id)
    return model, True


def signed_sample_ids(db, dataset_id):
    """本数据集上所有已签发 run 勾选过的测格，不再排入新刮程。"""
    reviews = db.scalars(
        select(Review)
        .join(Run, Run.id == Review.run_id)
        .where(Run.dataset_id == dataset_id, Review.decision == Decision.APPROVE.value,
               Run.status == Stage.SUCCEEDED.value)
    )
    return {sample for review in reviews for sample in review.samples}


def list_models():
    with Session() as db:
        models = db.scalars(select(ModelVersion).order_by(ModelVersion.created_at.desc(), ModelVersion.id.desc()))
        return [model_view(model) for model in models]


def retrain(dataset_id, actor):
    with Session.begin() as db:
        dataset = datasets.require(db, dataset_id)
        baseline = active_model(db)
        try:
            model = _register(db, dataset.rows, baseline, actor)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        record(db, actor, "model_promoted" if model.gate_passed else "model_rejected", model.id)
        return model_view(model)
