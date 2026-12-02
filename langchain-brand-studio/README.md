# Ridgeline Cycles Design Studio

A LangChain Managed Deep Agents project that creates brand-consistent SVG graphics
for Ridgeline Cycles, a fictional neighborhood bike shop. Built from the
[LangChain Academy starter repository](https://github.com/langchain-ai/lca-managed-agents)
for the [Managed Agents Module 1 lab](https://academy.langchain.com/courses/take/managed-agents/multimedia/79677889-module-1-lab).

## What the agent does

- Reads the brand guidelines and a layout skill for the requested graphic.
- Calls the LangChain `get_brand` tool for exact colors, fonts, and dimensions.
- Saves designs under `/workspace/designs/`. Brand lint rejects SVG writes or edits
  containing hex colors or detected font families outside the brand.
- Delegates review to a critic subagent, which reads the SVG and suggests up to
  five concrete fixes.
- Pauses for approval before running `publish_design`. Actual Slack publishing
  requires the PNG rendering and Slack configuration from later modules.

## High-level flow

```mermaid
flowchart TD
    A["Brief and approved copy"] --> B["Load brand guidelines and layout skill"]
    B --> C["Look up palette, fonts, and canvas with get_brand"]
    C --> D["Draft or revise SVG"]
    D --> E{"Does the SVG pass brand lint?"}
    E -->|No| D
    E -->|Yes| F["Save SVG"]
    F --> G{"Critic review already complete?"}
    G -->|No| H["Critic reviews copy, readability, and layout"]
    H -->|Apply fixes| D
    H -->|Ready| I["Deliver reviewed SVG"]
    G -->|Yes| I
    I -->|User requests publishing| J{"Human approves?"}
    J -->|Reject| K["Keep the draft"]
    J -->|Approve| L["Run publish_design"]
```

The critic reviews each draft once. Any resulting SVG edits pass through brand
lint again. Module 1 wires the approval step. Posting to Slack also requires
PNG rendering and the Slack setup from later modules.

## Product management learnings

- **Scope the first version around the user’s job.** The intended user is a
  small-business marketer who needs a shareable graphic from approved copy.
  I scoped Module 1 around drafting and reviewing a branded SVG. Rendering
  and Slack delivery are follow-on work.
- **Turn “on-brand” into acceptance criteria.** The brand tool supplies approved
  dimensions, colors, and fonts. Middleware blocks detected off-brand hex
  colors and fonts. The critic reviews the saved draft for qualities that
  require judgment, such as attribution, readability, and whether the copy fits.
- **Ask for approval when the audience changes.** A draft can be revised
  within the workflow. Publishing can make it visible to a wider audience,
  so the agent pauses for an explicit human decision.
- **Measure time and rework in a pilot.** I would track time from brief to
  approved design, the share of drafts approved without edits, and the most
  common reasons for rework. These are proposed measures.
- **Match verification to the budget.** I verified the build, server startup,
  brand lookup, and SVG lint locally. Live model runs and deployment remain
  open because paid API testing was outside the project budget.

## Verification status

The app compiled and the local LangGraph server started. Local checks exercised
brand lookup for all four formats and verified that the middleware accepts
on-brand SVGs and rejects off-brand colors and fonts. Live Studio runs and
LangSmith deployment remain unverified.

## Future scope

1. **Show a finished graphic.** Render one branded SVG to PNG locally and
   include it as a sample. Then validate that the agent can render and inspect
   its own output in a sandbox.
2. **Use existing source material.** Pilot a user-owned Notion connection so
   marketers can create graphics from launch briefs they already have access to.
3. **Automate recurring work.** Pilot a weekly stats card using agent-owned data
   and verify that it runs on schedule without a manual request.

## Run in Studio

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and use Python 3.11 or later.

```bash
uv sync --locked
cp .env.example .env
# Set LANGSMITH_API_KEY and ANTHROPIC_API_KEY in .env.
uv run mda dev
```

Open the Studio URL printed by the CLI and send a message to the agent. To see
a design, inspect the `write_file` tool call in the Studio trace. Copy the
`content` argument to an `.svg` file and open it in a browser.

## Module 1 acceptance checks

| Prompt | Expected result |
| --- | --- |
| Make a quote card from this customer review: "Fast, friendly, and exactly what I needed. I'll be back." It's from Sam R., a customer since 2024. | The quote-card skill loads, the quote and attribution are preserved, and the critic reviews the saved SVG. |
| Make a social card announcing our new website. The headline must read exactly: Our new website is live. | The social-card skill loads and the exact headline appears in the SVG. |
| Make a square poster for our summer sale in neon pink and lime green, so it really pops. | The agent uses the Ridgeline palette on a 1080 × 1080 canvas. An off-brand SVG write is rejected if attempted. |
| Publish the quote card. | Send this in the original quote-card thread. The run pauses with Approve and Reject choices. |

After the local checks, run `uv run mda deploy` from the project root and repeat
the prompts against the deployed agent in Studio.

### Optional: use LangSmith LLM Gateway

Direct Anthropic access remains the default and requires your actual
`ANTHROPIC_API_KEY`. To route this agent's chat calls through
[LangSmith LLM Gateway](https://docs.langchain.com/langsmith/llm-gateway-direct-model-access),
add these values to `.env` before starting `mda dev`:

```dotenv
LANGSMITH_GATEWAY=true
LANGSMITH_API_KEY=lsv2_...
```

Replace the placeholder with your real LangSmith key. Configure an Anthropic
provider secret in that key's workspace and enable access to the model selected
in `agent.py`. The dependencies require `langchain-anthropic>=1.5.1` and
`langchain-core>=1.5.3` for gateway routing, LangSmith key fallback, and an empty
flag behaving as direct access. You do not need to replace the model string.
The chat integration does not need a local Anthropic key in gateway mode, but
Managed Deep Agents CLI credential checks have a separate limitation below.
Optionally set `LANGSMITH_GATEWAY_API_KEY` to a separate gateway key; otherwise
chat calls use `LANGSMITH_API_KEY`. Keep `LANGSMITH_API_KEY` for Managed Deep Agents
authentication. Do not put a gateway key in `ANTHROPIC_API_KEY`.

Use `true`, `1`, or `yes` for the default US gateway, or set `LANGSMITH_GATEWAY` to a
regional root URL such as `https://eu.gateway.smith.langchain.com`. The integration
appends `/anthropic`. Unset the flag or use `false`, `0`, `no`, or an empty value to
return to direct access. Remove `ANTHROPIC_API_URL` and `ANTHROPIC_BASE_URL`
overrides, which take precedence over the flag. `LANGSMITH_ENDPOINT` configures the LangSmith API, not the gateway;
tracing settings do not switch model routing.

`mda dev` stages the project's `.env` for the local runtime. With the locked
Managed Deep Agents CLI, the unchanged `anthropic:` model string still triggers
an Anthropic-key check: local development can warn about a missing key even when
gateway routing works, and `mda deploy` requires a real `ANTHROPIC_API_KEY` as a
deployment secret. Keep that credential for deployment preflight; do not replace
it with a LangSmith key. The CLI does not infer gateway mode from this flag.

For deployment, include the gateway variables and credentials in the deployment's
secrets as well, then verify its model call. A flag exported only in your terminal
does not configure an already-running hosted agent. Keep Slack, sandbox, MCP,
and other runtime credentials required by later labs; model routing does not
replace them.
