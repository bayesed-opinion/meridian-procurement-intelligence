import uuid

from sqlalchemy import Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String)
    registration_address: Mapped[str] = mapped_column(Text)
    bank_account_ref: Mapped[str] = mapped_column(String)
    contact_info: Mapped[dict] = mapped_column(JSONB)

class VendorHistory(Base):
    __tablename__ = "vendor_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"))
    category: Mapped[str] = mapped_column(String)
    late_delivery_rate: Mapped[float] = mapped_column(Float)
    dispute_count: Mapped[int] = mapped_column(Integer)
    avg_order_value: Mapped[float] = mapped_column(Numeric)
    price_volatility_index: Mapped[float] = mapped_column(Float)
