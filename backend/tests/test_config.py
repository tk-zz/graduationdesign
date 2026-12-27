from app.core.config import Settings


def test_enabled_platforms_parses_comma_separated_values() -> None:
    settings = Settings(platform_enabled="weibo, bilibili", _env_file=None)
    assert settings.enabled_platforms == ["weibo", "bilibili"]


def test_default_enabled_platforms_include_bilibili(monkeypatch) -> None:
    monkeypatch.delenv("PLATFORM_ENABLED", raising=False)
    settings = Settings(_env_file=None)
    assert "weibo" in settings.enabled_platforms
    assert "bilibili" in settings.enabled_platforms
