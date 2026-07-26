from __future__ import annotations

from typing import Optional

import uuid

from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.mixins import uuid_pk


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String, nullable=False)
    registration_address: Mapped[Optional[str]] = mapped_column(Text)
    bank_account_ref: Mapped[Optional[str]] = mapped_column(String)
    contact_info: Mapped[Optional[dict]] = mapped_column(JSONB)

    contracts: Mapped[list["Contract"]] = relationship(back_populates="vendor")
    purchase_orders: Mapped[list["PurchaseOrder"]] = relationship(back_populates="vendor")
    vendor_history: Mapped[list["VendorHistory"]] = relationship(back_populates="vendor")
