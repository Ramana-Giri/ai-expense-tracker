from app.config import Settings


def test_settings_ignore_unknown_environment_values():
    settings = Settings(
        _env_file=None,
        mongodb_uri="mongodb://127.0.0.1:27017",
        mongodb_database="test_finance",
        finance_mcp_developer_email="dev@example.com",
        unrecognised_legacy_setting="ignored",
    )
    assert settings.mongodb_database == "test_finance"
    assert settings.finance_mcp_developer_email == "dev@example.com"
