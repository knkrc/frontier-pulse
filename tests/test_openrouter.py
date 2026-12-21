from datetime import date

from pipeline.sources import openrouter as orr


def test_windows_respect_366_day_limit():
    w = list(orr._windows(date(2025, 1, 1), date(2026, 12, 20)))
    assert w[0] == (date(2025, 1, 1), date(2026, 1, 1))
    assert w[-1][1] == date(2026, 12, 20)
    assert all((b - a).days + 1 <= orr.MAX_SPAN_DAYS for a, b in w)
    # contiguous, no overlap
    assert all((w[i + 1][0] - w[i][1]).days == 1 for i in range(len(w) - 1))


def test_parse_rankings_types_and_dedup():
    rows = [
        {"date": "2026-12-01", "model_permaslug": "anthropic/claude-x-20261109", "total_tokens": "1000"},
        {"date": "2026-12-01", "model_permaslug": "anthropic/claude-x-20261109", "total_tokens": "1000"},
        {"date": "2026-12-01", "model_permaslug": "other", "total_tokens": "3000"},
    ]
    df = orr.parse_rankings(rows, [{"as_of": "2026-12-02T00:00:00Z"}])
    assert len(df) == 2
    assert df["total_tokens"].sum() == 4000
    assert (df["as_of"] == "2026-12-02T00:00:00Z").all()


def test_parse_models_prices_per_million():
    items = [{
        "id": "x/model", "canonical_slug": "x/model-20260101", "name": "X: Model", "created": 1767225600,
        "context_length": 1000, "pricing": {"prompt": "0.000003", "completion": "-1"},
        "architecture": {"input_modalities": ["text", "image"], "output_modalities": ["text"]},
        "supported_parameters": ["tools"],
    }]
    df = orr.parse_models(items, date(2026, 12, 21))
    r = df.iloc[0]
    assert r.price_in_per_mtok == 3.0
    assert r.price_out_per_mtok is None or r.price_out_per_mtok != r.price_out_per_mtok  # None/NaN
    assert r.input_modalities == "text,image"
    assert bool(r.supports_tools)
    assert r.created == "2026-01-01"
