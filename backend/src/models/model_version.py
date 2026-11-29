from datetime import datetime

from sqlalchemy import JSON, Boolean, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, new_id, utcnow


class ModelVersion(Base):
    """一次高差模型重训的记录：参数、同批留出偏度对比与换版门控结果。"""

    __tablename__ = "model_versions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    version: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), default="candidate", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    lambda_yj: Mapped[float] = mapped_column(Float)
    transform_mean: Mapped[float] = mapped_column(Float)
    transform_scale: Mapped[float] = mapped_column(Float)
    fit_sample_count: Mapped[int] = mapped_column(Integer)
    holdout_sample_count: Mapped[int] = mapped_column(Integer)
    fit_scan_ids: Mapped[list] = mapped_column(JSON)
    dataset_checksum: Mapped[str] = mapped_column(String(64))
    # 同一份原留出测次上，旧版（baseline）与候选（candidate）的偏度对比。
    comparison: Mapped[dict] = mapped_column(JSON)
    gate_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    gate_reason: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)
    promoted_at: Mapped[datetime | None]
