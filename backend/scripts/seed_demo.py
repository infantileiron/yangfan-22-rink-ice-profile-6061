import json

from sqlalchemy import func, select

from migrations.bootstrap import migrate
from src.business.demo import demo_rows, night_rows
from src.business.profile import PROFILE
from src.config.settings import Session, engine
from src.constants.workflow import Role
from src.models.account import Account
from src.models.dataset import Dataset
from src.services import model_versions
from src.services.datasets import save_in
from src.utils.csv_data import parse_csv, render_csv
from src.utils.passwords import hash_password

PASSWORD = "Yangfan-demo-2026"


def _load(rows):
    columns = PROFILE["columns"]
    return parse_csv(render_csv(rows, [column["key"] for column in columns]), columns)


def seed():
    with Session.begin() as db:
        for role in Role:
            email = f"{role.value}@demo.local"
            if db.get(Account, email) is None:
                db.add(Account(email=email, role=role.value, password_hash=hash_password(PASSWORD)))
        db.flush()
        base, _ = save_in(db, PROFILE["seed_name"], _load(demo_rows()), "seed", audit=False)
        night, night_created = save_in(db, PROFILE["night_seed_name"], _load(night_rows()), "seed", audit=False)
        # 首版模型用原拟合测次注册；重训由分析员对夜班补录数据集显式触发。
        model, model_created = model_versions.ensure_active_model(db, base.rows, "seed")
        return {
            "accounts": db.scalar(select(func.count()).select_from(Account)),
            "datasets": db.scalar(select(func.count()).select_from(Dataset)),
            "rows": len(base.rows), "checksum": base.checksum,
            "night_rows": len(night.rows), "night_created": night_created,
            "model_version": model.version, "model_created": model_created,
        }


if __name__ == "__main__":
    migrate(engine)
    print(json.dumps(seed(), ensure_ascii=False))
