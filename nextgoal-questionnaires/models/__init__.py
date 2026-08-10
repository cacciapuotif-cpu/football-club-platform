"""Declarative model bases; domain models follow the approved schema document."""

from models.base import CoreBase, RestrictedBase
from models.consent import Consent, ConsentType

__all__ = ["Consent", "ConsentType", "CoreBase", "RestrictedBase"]
