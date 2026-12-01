<div align="center">

<img src="docs/banner.png" width="820"/>

**A drafting connector for the Supreme Court of India.**

Visit the live site: [wolfgangrush.github.io](https://wolfgangrush.github.io)

![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)
![Jurisdiction](https://img.shields.io/badge/jurisdiction-Supreme%20Court%20of%20India-000080)
![Petition types](https://img.shields.io/badge/petition%20types-6-blue)
![Local-first](https://img.shields.io/badge/local--first-yes-success)

</div>


# wolfgang_rush — Supreme Court Drafting

**MCPB Desktop Extension** for drafting pleadings before the Supreme Court of India.

Designed for Indian advocates using **Claude Desktop App**. Local MCP server execution; zero publisher data collection (case documents you load are sent to the AI model you use).

> *Also available as a Claude Code Plugin (for developers using the Claude Code CLI):*
> *[github.com/Wolfgangrush/supreme-court-drafting-litigation](https://github.com/Wolfgangrush/supreme-court-drafting-litigation)*

---

## What this connector does

Exposes the wolfgang_rush six-agent SC drafting pipeline as MCP tools that Claude can orchestrate from a Claude Desktop chat. Drafts the following case types:

| Case type | Statutory anchor |
|---|---|
| SLP (Civil) | Article 136 of the Constitution |
| SLP (Criminal) | Article 136 of the Constitution |
| Writ Petition (Article 32) | Article 32 of the Constitution |
| Transfer Petition | Section 25 CPC / Section 446 BNSS (Section 406 CrPC) |
| Review Petition | Article 137 + Order XLVII SC Rules 2013 |
| Curative Petition | Rupa Hurra (2002) 4 SCC 388 framework |

Output is rendered as filing-grade `.docx` via pandoc using the bundled SC reference.docx (A4, Times New Roman 14, 1.5 line spacing, 4 cm left margin).

---

## Install

1. Open **Claude Desktop App**
2. **Settings → Extensions → Install Extension**
3. Select `wolfgang-supreme-court-drafting.mcpb`
4. Enable the extension
5. Start a new chat

## System requirements

- macOS, Windows, or Linux with Claude Desktop App ≥ 0.10.0
- Python ≥ 3.10 (Claude Desktop App bundles uv runtime automatically)
- **`pandoc`** for `.docx` output (`brew install pandoc` on macOS · `apt-get install pandoc` on Linux · download from pandoc.org on Windows)
- **`pdftotext`** for PDF reading (`brew install poppler` on macOS · `apt-get install poppler-utils` on Linux · Poppler for Windows via `winget install oschwartz10612.Poppler` or poppler-windows releases on Windows)

## Usage

In a Claude Desktop chat, simply describe what you want to draft. Claude will discover and call the connector's tools as needed.

Example prompts:

- *"Draft an SLP-civil under Article 136 against the Bombay HC dismissal dated 2026-04-10, with grounds based on perversity of finding on issue 3."*
- *"Draft a writ petition under Article 32 challenging Section X of [ACT-Y] on Article 14 and 21 grounds, with prayer for interim stay."*
- *"Draft a curative petition within the Rupa Hurra limbs — gross miscarriage of justice plus abuse of process."*

Claude will:
1. Call `get_agent_instructions()` first to retrieve the 12-step orchestration script
2. Call `list_case_types()` / `create_case_folder(case_type)` to create a session case folder under `~/Downloads/Wolfgang-Rush-Drafts/`
3. Call `read_case_folder(path)` (for a local folder) and/or `save_artifact(...)` to save attached input documents under `inputs/` with unique filenames
4. Call `get_case_type_format(case_type)` and `get_pleading_base()` to retrieve the drafting template and universal SC pleading structure
5. Run the six pipeline agents (Reader → Format → Drafter → Verifier → Refiner → Overseer), saving markdown artifacts via `save_artifact(...)`
6. Call `save_draft_as_docx(...)` to render `draft-v1.docx`, `draft-v2.docx`, and `final-draft.docx` inside the case folder

## Tools

| Tool | Purpose |
|---|---|
| `list_case_types` | Discover available SC case types and acronym mappings |
| `create_case_folder` | Create a timestamped case folder (`inputs/` + artifacts) under `~/Downloads/Wolfgang-Rush-Drafts/` |
| `get_case_type_format` | Retrieve the drafting template (`SKILL.md` + `format-from-user.md`) for a specific case type |
| `get_agent_instructions` | Retrieve the 12-step orchestration script or a single stage's instructions |
| `get_pleading_base` | Retrieve the universal SC pleading skeleton + Registry formatting |
| `read_case_folder` | Read files in a case folder for fact extraction |
| `save_artifact` | Save markdown/text pipeline artifacts and `inputs/` source documents into the case folder |
| `save_draft_as_docx` | Render markdown as filing-grade `.docx` inside an existing case folder |

## Output location & permissions

By default, `create_case_folder` creates a timestamped session folder under `~/Downloads/Wolfgang-Rush-Drafts/` (or a user-supplied `base_dir`), and `save_draft_as_docx` confines `.docx` output to an existing case folder. `read_case_folder` reads `.md`, `.txt`, `.pdf`, and `.docx` files from the user-specified directory without following symlinks and skips hidden dot-prefixed paths.

## Privacy

This connector collects **zero** publisher telemetry or analytics: the MCP server runs locally on your machine and the publisher (`wolfgang_rush`) operates no remote server and never receives user data.

However, **case documents you load (via `read_case_folder` or chat attachments) are sent to the AI model you use (Claude or Gemini), and the model sees real names, numbers, and figures.** This connector does **not** run a pseudonymisation gateway, three-layer firewall, or local re-substitution. Any `[Placeholder]` labels in `case-facts.md` are a drafting aid, **not** a privacy control. If confidentiality requires it, remove or mask client identifiers before loading documents — you can use the separate `pseudonymisation-gateway` repository by hand as an optional manual step.

Read the canonical privacy policy at **<https://wolfgangrush.github.io/privacy/>**.

## Confidentiality and professional privilege

Case-folder contents passed to this connector may include material attracting attorney-client privilege under **Section 132 of the Bharatiya Sakshya Adhiniyam 2023** / **Section 126 of the Indian Evidence Act 1872**. Decisions about what material to supply remain the user's professional responsibility consistent with applicable Bar Council of India rules and client-engagement terms.


## Architecture · how the six agents work

This connector runs a strict six-agent pipeline locally on your machine:

| Agent | What it does | Output |
|---|---|---|
| **Reader** | Reads every input document. Extracts facts with per-document audit log and marks structural `[Placeholder]` labels as a drafting aid (not a privacy control). Flags missing law PDFs and unconfirmed citations. | `case-facts.md` |
| **Format** | Loads the case-type-specific skill + baseline + pleading base. Maps Reader's facts into the format placeholders. | `format-shell.md` |
| **Drafter** | Writes the first complete draft — Cause Title, Statutory Opening, Synopsis, Statement of Facts, Grounds, Prayer, Verification, Counsel Block, Index, Annexure List. | `draft-v1.md` + `draft-v1.docx` |
| **Verifier** | Anti-hallucination firewall. Compares draft-v1 against case-facts.md fact-by-fact. Flags hallucinated dates, fabricated citations, unsupported assertions, orphan annexure markers, missing factual basis. | `verification-report.md` |
| **Refiner** | Applies every Verifier flag. Polishes language to formal Indian pleading register. Enforces Registry formatting. Strips AI-style markers. | `draft-v2.md` + `draft-v2.docx` |
| **Overseer** | Reads draft-v2 with opposing-counsel lens. Finds weak prayers, contradictory facts, attackable defects, missing limbs of argument. Suggests hardening. | `opposing-notes.md` + `final-draft.docx` |

The pipeline is **guided by the connector itself** — the `get_agent_instructions()` tool is the mandatory first call when you ask for a draft and returns a 12-step orchestration script that names every agent's tool call. The `save_artifact` tool's allow-list accepts markdown/text pipeline artifacts (and `inputs/` files) while `.docx` drafts are rendered via `save_draft_as_docx`.

→ **Full pipeline architecture: [wolfgangrush.github.io/mcpb/agents/](https://wolfgangrush.github.io/mcpb/agents/)**

## Structural placeholders — drafting aid (not a privacy control)

The Reader agent may structure facts with `[Placeholder]` labels (for party identifiers, addresses, government identifiers, case numbers, financial figures, and statutory notice references) as a **drafting aid**, NOT a privacy control:

- **Party identifiers** — `[Petitioner-A]`, `[Respondent-B]`, `[Witness-A]`
- **Addresses** — `[Address-Placeholder]`
- **Government identifiers** — `[PAN-Placeholder]`, `[Aadhaar-Placeholder]`, etc.
- **Case numbers** — `[Crime-No-Placeholder]`, `[SLP-No-Placeholder]`, `[Lower-Court-Case-No-Placeholder]`
- **Financial figures** — `[Amount-Placeholder]`
- **Statutory notice references** — `[Notice-Date-Placeholder]`

This connector does **not** run a pseudonymisation gateway, three-layer firewall, or local re-substitution. **Case documents you load are sent to the AI model you use (Claude or Gemini), and the model sees real names, numbers, and figures** (and `case-facts.md` sits in the case folder where downstream steps read it). If confidentiality requires it, remove or mask client identifiers before loading documents — you can use the separate `pseudonymisation-gateway` repository by hand as an optional manual step.

## ⚖️ DPDP Act 2023 — what this means for you

**Publisher position.** wolfgang_rush, in its capacity as software publisher, is **neither a Data Fiduciary nor a Data Processor** under the DPDP Act 2023 in respect of this connector. The MCP server runs locally on your machine. There is no wolfgang_rush server, no telemetry, no API endpoint that the publisher controls. Section 2(i) requires "determining purpose and means of processing" — wolfgang_rush determines neither.

**User position.** You — the advocate using this connector — are the **Data Fiduciary** for your own client's personal data. This was true before installing the connector and remains true after. Your obligations under Sections 4, 5, 6, 8, 9, 11, 13 of the DPDP Act 2023 continue independent of this connector.

**What the connector does and does not do.** The Reader's per-document audit log supports data accuracy (Section 8(8)). The Section 17(2)(a) exemption ("personal data processed for the purposes of any legal proceeding") applies to many litigation workflows. However, this connector does **not** itself pseudonymise client data before sending prompts or tool outputs to your AI model provider; if you need masking or minimisation under Section 8(5), remove or mask client identifiers manually beforehand (for example, using the separate `pseudonymisation-gateway` repository). It also does not satisfy DPDP notice / consent / grievance-redressal obligations, nor cover your AI provider's (Anthropic / Google) data-processing terms.

→ **Full DPDP applicability analysis: [wolfgangrush.github.io/mcpb/dpdp/](https://wolfgangrush.github.io/mcpb/dpdp/)**

## Multilingual install guides

[हिन्दी](https://wolfgangrush.github.io/mcpb/hi/) · [मराठी](https://wolfgangrush.github.io/mcpb/mr/) · [தமிழ்](https://wolfgangrush.github.io/mcpb/ta/) · [తెలుగు](https://wolfgangrush.github.io/mcpb/te/) · [বাংলা](https://wolfgangrush.github.io/mcpb/bn/) · [ગુજરાતી](https://wolfgangrush.github.io/mcpb/gu/) · [ಕನ್ನಡ](https://wolfgangrush.github.io/mcpb/kn/) · [ਪੰਜਾਬੀ](https://wolfgangrush.github.io/mcpb/pa/) · [മലയാളം](https://wolfgangrush.github.io/mcpb/ml/) · [اردو](https://wolfgangrush.github.io/mcpb/ur/)

## ⚠️ AI verification disclaimer · Confidentiality reminder

> **⚠️ AI can make mistakes — please verify the information before filing.**
> Every draft produced by this connector is a STARTING POINT. The Verifier
> agent runs an anti-hallucination firewall and the Overseer agent runs an
> opposing-counsel review, but neither replaces an advocate's independent
> verification of statutory references, citation accuracy, factual fidelity,
> and Supreme Court Registry-formatting compliance.
> The advocate filing the pleading remains responsible for the contents.
>
> **Confidentiality notice.** Case documents you load are sent to the AI
> model you use (Claude or Gemini), and the model sees real names, numbers,
> and figures. `[Placeholder]` labels in `case-facts.md` are a drafting aid,
> NOT a privacy control. Remove or mask client identifiers before loading
> documents if confidentiality requires it (for example, manually using the
> separate `pseudonymisation-gateway` repository).

## License

MIT. See LICENSE.

## Publisher

**wolfgang_rush** — independent open-source legal-tech publisher. Contact: wolfgangrush@gmail.com

## Source

<https://github.com/Wolfgangrush/supreme-court-drafting-mcpb>

## Sample cases

See `SAMPLE-CASES/` for three anonymised sample prompts (SLP-Civil, Writ under Article 32, Curative Petition) and one bundled multi-document synthetic case folder (`synthetic-slp-civil-partition-perversity/`).
