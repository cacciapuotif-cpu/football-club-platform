from models import Consent, ConsentType, CoreBase, RestrictedBase


def test_model_bases_target_separate_schemas() -> None:
    assert CoreBase.metadata.schema == "core"
    assert RestrictedBase.metadata.schema == "restricted"
    assert CoreBase.metadata is not RestrictedBase.metadata


def test_consent_model_maps_existing_core_contract() -> None:
    assert Consent.__table__.schema == "core"
    assert set(Consent.__table__.columns.keys()) == {
        "consent_id",
        "athlete_id",
        "type",
        "version",
        "granted_at",
        "withdrawn_at",
    }
    assert [member.value for member in ConsentType] == [
        "processing",
        "art9_special",
        "minor_guardian",
        "whatsapp_optin",
    ]
