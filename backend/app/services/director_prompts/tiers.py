"""director 档位真源：公开版只保留普通（SFW）内容。"""

TIERS = {
    "sfw": {
        "label": "普通",
        "anchor": "",
        "clause": ("Keep the content non-explicit and suitable for all audiences: "
                   "clothing remains in place, no sexual content."),
    },
}

# 公开版不提供内容级别细分；只保留普通档。
TIER_ALIAS = {}


def normalize_tier(v):
    """归一化档位：只认普通（SFW）；历史受限档位值统一折成空串。"""
    v = (v or "").strip()
    return "sfw" if v == "sfw" else ""


def tier_list():
    return [{"key": k, "label": v["label"]} for k, v in TIERS.items()]


__all__ = ["TIERS", "TIER_ALIAS", "normalize_tier", "tier_list"]
