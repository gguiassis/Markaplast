from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class DemoSeedRun(Base):
    __tablename__ = "demo_seed_runs"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    createdAt: Mapped[datetime] = mapped_column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False)
