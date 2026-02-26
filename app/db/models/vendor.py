"""Vendor and Remote Access Profile models."""

from sqlalchemy import (
    Boolean, Column, Date, ForeignKey, Integer, String, Text,
)
from app.db.base import Base, TenantMixin, AuditMixin


class Vendor(TenantMixin, AuditMixin, Base):
    __tablename__ = "vendors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(300), nullable=False)
    vendor_type = Column(String(50), nullable=False)  # dienstleister/hersteller/cloud_provider/berater
    contact_name = Column(String(200))
    contact_email = Column(String(255))
    contract_ref = Column(String(200))
    contract_start = Column(Date)
    contract_end = Column(Date)
    has_remote_access = Column(Boolean, default=False)
    data_processing_agreement = Column(Boolean, default=False)  # AVV vorhanden
    risk_classification = Column(String(20))  # critical/high/medium/low
    notes = Column(Text)


class RemoteAccessProfile(TenantMixin, AuditMixin, Base):
    __tablename__ = "remote_access_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    access_type = Column(String(50), nullable=False)  # vpn/jumphost/gateway/direct
    target_description = Column(Text)
    mfa_required = Column(Boolean, default=False)
    logging_enabled = Column(Boolean, default=False)
    approval_required = Column(Boolean, default=False)
    session_recording = Column(Boolean, default=False)
    allowed_hours = Column(String(100))  # e.g. "Mo-Fr 08:00-18:00"
    next_review_date = Column(Date)
    status = Column(String(30), default='active')  # active/suspended/revoked
    notes = Column(Text)
