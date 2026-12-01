# Sample Cases — Reviewer Examples

Three anonymised SC sample prompts (SLP-Civil, Writ under Article 32, Curative Petition) plus one bundled multi-document synthetic case folder (`synthetic-slp-civil-partition-perversity/`) that the reviewer can use to invoke the connector's tools and exercise the drafting pipeline.

All party names are placeholders. No real client data appears here.

---

## Example 1 — SLP (Civil) under Article 136

**Prompt to use in Claude Desktop chat:**

> *"Draft an SLP (Civil) under Article 136 against the Bombay HC dismissal dated 2026-04-10 in [PARTY-A] vs [PARTY-B] (Second Appeal No. 1234/2024). Grounds: perversity of finding on Issue 3 (whether the suit property is joint family property) and incorrect application of Mulla on Hindu Law. Limitation: 90 days, filing within time. Custody status: not applicable. Prayer: leave to appeal + setting aside of HC order + decree of partition."*

**Expected tool sequence (per `get_agent_instructions()`):**
1. `get_agent_instructions()` → retrieves the 12-step orchestration script
2. `create_case_folder("slp-civil")` → creates the session case folder under `~/Downloads/Wolfgang-Rush-Drafts/`
3. `get_case_type_format("slp-civil")` and `get_pleading_base()` → retrieves the SLP-civil template and SC pleading skeleton
4. Runs Reader → Format → Drafter → Verifier → Refiner → Overseer, saving markdown artifacts via `save_artifact`
5. `save_draft_as_docx(markdown, f"{case_folder}/final-draft.docx")` → renders filing-grade `.docx`

---

## Example 2 — Writ Petition under Article 32

**Prompt to use in Claude Desktop chat:**

> *"Draft a writ petition under Article 32 challenging the constitutional validity of Section [SECTION-X] of [ACT-Y]-Act, 2024 on grounds of violation of Articles 14, 19(1)(a), and 21. Petitioner is a registered association of [STAKEHOLDERS-Z]. Prayer: declare Section [SECTION-X] ultra vires + writ of mandamus restraining enforcement + interim stay during pendency."*

**Expected tool sequence (per `get_agent_instructions()`):**
1. `get_agent_instructions()` → retrieves the 12-step orchestration script
2. `create_case_folder("writ-art32")` → creates the session case folder under `~/Downloads/Wolfgang-Rush-Drafts/`
3. `get_case_type_format("writ-art32")` and `get_pleading_base()` → retrieves the Article 32 writ template and SC pleading skeleton
4. Runs Reader → Format → Drafter → Verifier → Refiner → Overseer, saving markdown artifacts via `save_artifact`
5. `save_draft_as_docx(markdown, f"{case_folder}/final-draft.docx")` → renders filing-grade `.docx`

---

## Example 3 — Curative Petition (Rupa Hurra)

**Prompt to use in Claude Desktop chat:**

> *"Draft a curative petition in [MATTER-CODE] against the SC judgment dated 2025-11-15 in Review Petition No. 567/2025. Curative limbs to plead: (1) gross miscarriage of justice on Issue [ISSUE-Q], (2) violation of principles of natural justice (no opportunity to address point raised suo motu by the Court), (3) abuse of process. Senior counsel certificate attached."*

**Expected tool sequence (per `get_agent_instructions()`):**
1. `get_agent_instructions()` → retrieves the 12-step orchestration script
2. `create_case_folder("curative-petition")` → creates the session case folder under `~/Downloads/Wolfgang-Rush-Drafts/`
3. `get_case_type_format("curative-petition")` and `get_pleading_base()` → retrieves the curative template and SC pleading skeleton
4. Runs Reader → Format → Drafter → Verifier → Refiner → Overseer, saving markdown artifacts via `save_artifact`
5. `save_draft_as_docx(markdown, f"{case_folder}/final-draft.docx")` → renders filing-grade `.docx`

---

## Notes for the reviewer

- These examples use placeholder party names (`[PARTY-A]`, `[PARTY-B]`, `[SECTION-X]`, `[ACT-Y]`, etc.) — no real client data.
- The connector does not require any external API keys or accounts.
- The `read_case_folder(path)` tool is optional and used when the user has prepared a case-files folder on their machine; the three prompt examples above can also be run directly from chat text.
- The `save_draft_as_docx` tool requires `pandoc` to be installed on the user's machine — see the connector's `README.md` for install instructions.
- **Privacy note:** Case documents you load are sent to the AI model you use (Claude or Gemini), and the model sees real names, numbers, and figures. `[Placeholder]` labels in `case-facts.md` are a drafting aid, NOT a privacy control. Remove or mask client identifiers before loading real documents if confidentiality requires it (for instance, manually using the separate `pseudonymisation-gateway` repository).

---

## Synthetic case folder for Anthropic reviewer

A fully-fictional, pre-masked synthetic case folder is bundled at:

`SAMPLE-CASES/synthetic-slp-civil-partition-perversity/`

It contains 2 source documents (.docx) plus a `case-facts-background.md` narrative.

**To exercise the pipeline end-to-end**, point `read_case_folder(path)` at this folder and follow the orchestration script returned by `get_agent_instructions()`. The Reader stage will extract facts, the Format stage will load the case-type SKILL.md template, and the remaining four agents (Drafter → Verifier → Refiner → Overseer) will produce `final-draft.docx`.

All identifiers in the bundled documents are pre-masked structural placeholders. Because this connector does not run automated pseudonymisation or local re-substitution, any real documents loaded in normal use are seen by your AI model unless masked beforehand (optionally by hand using the separate `pseudonymisation-gateway` repository).

