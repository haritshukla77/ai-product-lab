"""Ridgeline Cycles' design studio."""

from managed_deepagents import define_deep_agent

from middleware.brand_lint import brand_lint
from tools.brand import get_brand
from tools.slack_tools import publish_design

# TODO (Lab 2): import get_weekly_metrics from tools/data.py.
# TODO (Lab 3): import choose_concept from tools/slack_tools.py.

critic = {
    "name": "critic",
    "description": "Review a saved SVG before delivery. Provide its file path, format, and the user's exact copy.",
    "system_prompt": (
        "Read the SVG with read_file and read /skills/brand-guidelines/SKILL.md. "
        "Call get_brand for the requested format and check the canvas, palette, and fonts. "
        "Compare the copy with the brief and check attribution, contrast, hierarchy, "
        "and whether text fits the available space. Return at most five concrete fixes, "
        "most important first. If no fixes are needed, say so. Leave the SVG unchanged."
    ),
    "tools": [get_brand],
    "skills": ["/skills/"],
}

agent = define_deep_agent(
    name="design-studio",
    model="anthropic:claude-sonnet-4-6",
    tools=[get_brand, publish_design],
    interrupt_on={"publish_design": {"allowed_decisions": ["approve", "reject"]}},
    middleware=[brand_lint],
    subagents=[critic],
)
