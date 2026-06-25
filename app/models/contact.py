"""Contact (customer/vendor) model."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(50))
    address: Mapped[str | None] = mapped_column(Text)
    tax_id: Mapped[str | None] = mapped_column(String(100))
    contact_type: Mapped[str] = mapped_column(String(20), default="customer")  # customer | vendor
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    organization: Mapped["Organization"] = relationship("Organization", back_populates="contacts")
    transactions: Mapped[list["Transaction"]] = relationship("Transaction", back_populates="contact")
    invoices: Mapped[list["Invoice"]] = relationship("Invoice", back_populates="contact")

    from app.models.user import Organization  # noqa: F401
    from app.models.invoice import Invoice  # noqa: F401
