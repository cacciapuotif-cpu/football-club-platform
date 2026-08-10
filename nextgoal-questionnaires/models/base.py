from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase


class CoreBase(DeclarativeBase):
    """Base for pseudonymized application data accessible to app_role."""

    metadata = MetaData(schema="core")


class RestrictedBase(DeclarativeBase):
    """Base for PII accessible only to identity_service_role."""

    metadata = MetaData(schema="restricted")
