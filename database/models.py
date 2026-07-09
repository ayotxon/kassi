from __future__ import annotations
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import Integer, String, Float, Boolean, DateTime, Date, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.connection import Base


class Vendor(Base):
    """Représente un vendeur identifié par son numéro de téléphone."""

    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    phone: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    transactions: Mapped[List["Transaction"]] = relationship(
        "Transaction", back_populates="vendor", cascade="all, delete-orphan"
    )
    savings_logs: Mapped[List["SavingsLog"]] = relationship(
        "SavingsLog", back_populates="vendor", cascade="all, delete-orphan"
    )


class Transaction(Base):
    """Enregistre chaque vente ou dépense d'un vendeur."""

    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendors.id"), nullable=False)
    type: Mapped[str] = mapped_column(String, nullable=False)  # "vente" ou "depense"
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    note: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    savings_amount: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    vendor: Mapped["Vendor"] = relationship("Vendor", back_populates="transactions")


class SavingsLog(Base):
    """Résumé de l'épargne cumulée par vendeur et par jour."""

    __tablename__ = "savings_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendors.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    amount_saved: Mapped[float] = mapped_column(Float, default=0.0)
    cumulative_total: Mapped[float] = mapped_column(Float, default=0.0)

    vendor: Mapped["Vendor"] = relationship("Vendor", back_populates="savings_logs")
