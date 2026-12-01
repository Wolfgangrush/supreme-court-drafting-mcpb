# Privacy Policy

This connector follows the canonical wolfgang_rush privacy policy.

**Full text:** <https://wolfgangrush.github.io/privacy/>

## Summary

- **Data collected:** none
- **Server operated by Publisher:** none
- **Telemetry / analytics:** none
- **Third-party sharing:** none
- **Data retention:** none

The MCP server runs locally on the user's machine and the Publisher (wolfgang_rush) never receives any user data. However, conversation messages and MCP tool payloads — including any case documents you load — are sent to the AI model you use (Claude or Gemini) per your terms with that AI provider.

## Claude memory · chat history · uploaded files

This connector does **not** read or query Claude memory or unrelated chat history. It operates on files in the folder passed to `read_case_folder(path)` and on source documents you attach or paste in the active drafting chat, which the orchestration script instructs the assistant to save into `<case-folder>/inputs/` with unique filenames via `save_artifact`.

## No automated pseudonymisation

This connector does **not** run a pseudonymisation gateway, three-layer firewall, or local re-substitution. Case documents you load are sent to the AI model you use (Claude or Gemini), and the model sees real names, numbers, and figures. Any `[Placeholder]` labels in `case-facts.md` are a drafting aid, **not** a privacy control. If confidentiality requires it, remove or mask client identifiers before loading documents — for instance, you can use the separate `pseudonymisation-gateway` repository by hand as an optional manual step.

## Contact

wolfgangrush@gmail.com
