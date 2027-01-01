# Threat model

## What it is
A Quick skill (instructions plus Python scripts) and a static web page. Both turn a LinkedIn analytics export that the user downloaded themselves into an image or video. There is no server, no database, no credentials and no AWS resources.

## Data flow
1. The user downloads an `.xlsx` from LinkedIn.
2. **Skill:** the user attaches it to an AWS Quick chat. `parse_export.py` reads it in Quick's sandbox; the render scripts write an MP4/PNG to the user's session workspace.
   **Web page:** the browser reads it with FileReader. Nothing is uploaded.
3. The user downloads the output and posts it on LinkedIn manually.

## Threats (STRIDE) and mitigations

| Threat | Where | Mitigation |
|---|---|---|
| Tampering: a crafted `.xlsx` triggers a parser bug | `parse_export.py` (pandas/openpyxl), web page (SheetJS) | Pinned, maintained parsers. Read-only parsing, with no formulas evaluated and no macros run. Only numeric cells next to known headers are used. |
| Information disclosure: analytics or photo leave the user's control | Both | Skill: data stays in the user's Quick session. Web page: no network calls with user data, and libraries load only from pinned CDN URLs. |
| Information disclosure: a maintainer's personal data in the repo | Repo | The repo ships only synthetic sample data (`docs/sample-daily.json`). |
| Spoofing / misuse: the tool is used to read someone else's analytics | Skill | The skill only works from a file the user provides. The optional browser mode is opt-in, warns about LinkedIn's automation policy, and is restricted to the user's own signed-in account. |
| Repudiation / integrity: misleading numbers posted publicly | Both | The skill never invents numbers, confirms the table with the user before rendering, and shows no third-party rankings. |
| Elevation of privilege / code injection via text fields (name, footer) | Renderers, web page | Text is drawn as pixels (Pillow) or inserted with `textContent` / escaped HTML, so it's never executed. |
| Supply chain: compromised CDN library (web page) | `web/index.html` | Only two libraries, both pinned to exact versions: SheetJS (import) and mp4-muxer (loaded only on export). Rendering is first-party code in `web/renderer.js`. Subresource Integrity hashes are an open item. |

## Open items before going public
- Add SRI hashes to the SheetJS `<script>` tag and pin mp4-muxer by hash.
