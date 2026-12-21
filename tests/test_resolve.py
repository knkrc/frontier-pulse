import pandas as pd
import pytest

from pipeline.resolve import parse_name, resolve


@pytest.mark.parametrize(
    "raw, org, key, variant",
    [
        ("anthropic/claude-opus-5.5:batch", None, "claude-opus-5.5", "batch"),
        ("Claude Opus 5.5 (High)", "anthropic", "claude-opus-5.5", "high"),
        ("claude-opus-4-5-20251101_48K", "Anthropic", "claude-opus-4.5", "48k"),
        ("Claude Opus 4.5 (20251101)", "anthropic", "claude-opus-4.5", None),
        ("gpt-5.4-mini-2026-03-17_unknown", "OpenAI", "gpt-5.4-mini", "unknown"),
        ("Grok 4.20 Beta (Reasoning, 0309)", "xai", "grok-4.20-beta", "reasoning"),
        ("Anthropic: Claude Fable 5.2", None, "claude-fable-5.2", None),
        ("deepinfra/Qwen3-Next-80B-A3B-Instruct", "Alibaba", "qwen3-next-80b-a3b-instruct", None),
        ("Llama-3-70B", "meta", "llama-3-70b", None),     # no false "3.70b"
        ("qwen/qwen3.8-max-0902", None, "qwen3.8-max-0902", None),
        ("muse-ember-1.0_max", "Meta AI", "muse-ember-1.0", "max"),
        ("gemini-4-argon_high", "Google DeepMind", "gemini-4-argon", "high"),
        ("Qwen 3.8 Max", "qwen", "qwen-3.8-max", None),       # "max" is part of the name here
        ("mistral-medium", "mistral", "mistral-medium", None),
        ("Kimi K2 Thinking", "moonshot", "kimi-k2-thinking", None),
        ("fireworks/deepseek-v3p2", "DeepSeek", "deepseek-v3.2", None),
        ("claude-opus-4-1-20250805-thinking-16k", "anthropic", "claude-opus-4.1", "thinking-16k"),
        ("gemini-2.5-flash-preview-05-20", "google", "gemini-2.5-flash-preview", None),
        ("gemini-2.5-flash-lite-preview-09-2025", "google", "gemini-2.5-flash-lite-preview", None),
    ],
)
def test_parse_name(raw, org, key, variant):
    p = parse_name(raw, org)
    assert p.key == key
    assert p.variant == variant


def test_org_normalisation():
    assert parse_name("x-ai/grok-4.7").org == "xai"
    assert parse_name("Qwen3.8-Max", "alibaba").org == "qwen"
    assert parse_name("glm-5.2_max", "Z.ai (Zhipu AI)").org == "zai"
    assert parse_name("mistral-large", "Mistral AI,Nvidia").org == "mistral"


def test_base_strips_release_tags_and_stage_words():
    # release tag dropped, and the repeated org prefix too
    assert parse_name("deepseek/deepseek-v4.1-flash-1214").base == "v4.1-flash"
    assert parse_name("DeepSeek-V4.1-Flash", "deepseek").base == "v4.1-flash"
    assert parse_name("Gemini 3.1 Pro Preview", "google").base == "gemini-3.1-pro"
    assert parse_name("mistralai/mistral-large-4-0").base == "large-4"  # org prefix dropped too
    assert parse_name("muse-ember-1.0_max", "Meta AI").base == "muse-ember"
    assert parse_name("nvidia-nemotron-3-ultra-550b-a55b", "nvidia").base == "nemotron-3-ultra-550b-a55b"


def test_resolve_links_to_openrouter_anchor():
    names = pd.DataFrame(
        [
            ("openrouter", "anthropic/claude-opus-5.5", None),
            ("openrouter", "anthropic/claude-opus-5.5:batch", None),
            ("lmarena", "Claude Opus 5.5 (High)", "anthropic"),
            ("epoch", "claude-opus-5-5_xhigh", "Anthropic"),
            ("openrouter", "deepseek/deepseek-v4.1-flash", None),
            ("lmarena", "DeepSeek-V4.1-Flash-1214", "deepseek"),
            ("lmarena", "Some Old Model", "lmsys"),
        ],
        columns=["source", "raw_name", "org"],
    )
    r = resolve(names).set_index("raw_name")
    assert r.loc["Claude Opus 5.5 (High)", "canonical_id"] == "anthropic/claude-opus-5.5"
    assert r.loc["claude-opus-5-5_xhigh", "canonical_id"] == "anthropic/claude-opus-5.5"
    assert r.loc["DeepSeek-V4.1-Flash-1214", "canonical_id"] == "deepseek/deepseek-v4.1-flash"
    assert r.loc["DeepSeek-V4.1-Flash-1214", "method"] == "base"
    assert r.loc["Some Old Model", "method"] == "unanchored"


def test_squash_links_spacing_variants():
    names = pd.DataFrame(
        [("openrouter", "qwen/qwen3.8-27b", None), ("epoch_eci", "Qwen 3.8 27B", "Alibaba"),
         ("openrouter", "upstage/solar-pro4", None), ("lmarena", "Solar Pro 4", "upstage")],
        columns=["source", "raw_name", "org"],
    )
    r = resolve(names).set_index("raw_name")
    assert r.loc["Qwen 3.8 27B", "canonical_id"] == "qwen/qwen3.8-27b"
    assert r.loc["Solar Pro 4", "canonical_id"] == "upstage/solar-pro4"


def test_mode_suffixes_merge_only_for_mode_orgs():
    names = pd.DataFrame({
        "source": ["openrouter", "openrouter", "lmarena", "lmarena", "lmarena"],
        "raw_name": ["anthropic/claude-opus-4.6", "moonshotai/kimi-k2", "claude-opus-4-6-thinking",
                     "claude-opus-4-6-high", "kimi-k2-thinking"],
        "org": [None, None, "Anthropic", "Anthropic", "Moonshot"],
    })
    r = resolve(names).set_index("raw_name")
    assert r.loc["claude-opus-4-6-thinking", "canonical_id"] == "anthropic/claude-opus-4.6"
    assert r.loc["claude-opus-4-6-high", "canonical_id"] == "anthropic/claude-opus-4.6"
    assert r.loc["kimi-k2-thinking", "canonical_id"] != "moonshot/kimi-k2"
