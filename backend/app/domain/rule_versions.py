"""Version registry for deterministic GST simulation rules."""

from app.domain.gst_rules import RULE_VERSION, GstRuleConfig

ACTIVE_RULE_CONFIG = GstRuleConfig()
AVAILABLE_RULE_VERSIONS = {RULE_VERSION: ACTIVE_RULE_CONFIG}
