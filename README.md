# Litigation Workbench

Reusable workflows for business litigators in ChatGPT Work and Codex. Install once on your computer, then start a fresh chat for each matter. You choose which files the agent can use. The plugin contains written instructions and an icon. It adds no account connections, executable scripts or Lexis integration.

## Install on your desktop

**[Open the setup page](https://scarson.github.io/litigation-workbench/)** on the computer where you use the ChatGPT desktop app. Select **Open setup in Codex** and send the prefilled request. Approve the marketplace addition and installation if prompted. After installation, start a new local chat in Work or Codex and select **Litigation Workbench** from the plugin picker. A desktop restart may be needed to refresh the list.

You can also paste this request into a local Codex chat yourself:

> Install the latest litigation-workbench@scarson-legal from the scarson/litigation-workbench GitHub repository for my local desktop account. Use the repository’s default branch and refresh any existing registration for this repository. Show me how to select argument-review in a fresh chat.

If you use the Codex CLI, these are the equivalent commands:

```sh
codex plugin marketplace add scarson/litigation-workbench
codex plugin add litigation-workbench@scarson-legal
```

**Already installed?** Check `codex plugin marketplace list`. If `scarson-legal` points to this repository at a fixed tag or commit, run `codex plugin marketplace remove scarson-legal` once and repeat the two commands above. For later updates, run `codex plugin marketplace upgrade scarson-legal` followed by `codex plugin add litigation-workbench@scarson-legal`.

**Without a CLI:** Download the [current source archive](https://github.com/scarson/litigation-workbench/archive/refs/heads/main.zip), extract it and open the extracted folder containing this README as a local desktop project. Restart the app, open Plugins, choose the **Litigation Workbench** marketplace and install the plugin. Check it in a new local chat for a different folder. Keep the extracted folder for marketplace maintenance. [OpenAI marketplace instructions](https://developers.openai.com/plugins/build/plugins)

**For hosted Work on the web:** Download the [packaged plugin ZIP](https://github.com/scarson/litigation-workbench/releases/latest/download/litigation-workbench.zip). In ChatGPT on the web, open **Plugins**, select **Add ZIP file** if it is offered, and choose the ZIP. Your workspace may restrict uploads. An uploaded copy does not update itself. To update it, download the ZIP again and select **Upload new version** in the plugin’s details if that is available. The source archive above contains the whole marketplace and serves a different purpose. In a managed workspace, an admin can import this repository through **Admin → Plugins → Add → Import marketplace**. Use the repository URL, leave Path blank, and select the default branch (`main`). A desktop install uses the local marketplace. Hosted availability depends on the receiving account and workspace. [Plugin permissions](https://learn.chatgpt.com/docs/enterprise/apps-and-connectors) · [GitHub import](https://learn.chatgpt.com/docs/enterprise/plugin-management)

## Give it a first assignment

After the workshop, keep Workbench installed and switch it off until you want a particular deliverable. Compare your preferred daily litigation bundle on your own material. [How to switch plugins, choose a skill explicitly and compare results](https://scarson.github.io/litigation-workbench/tools.html#overlap).

The [practical guide to the tools](https://scarson.github.io/litigation-workbench/tools.html) covers what each one provides, copyable examples, and how to check the work. For Anthropic’s plugin, [browse the litigation skills and try a civil claim chart](https://scarson.github.io/litigation-workbench/tools.html#claude-for-legal).

**[Choose the work you want to finish](https://scarson.github.io/litigation-workbench/#first-matter)**. Each assignment includes what to bring, a copyable prompt and a way to check the result. The same page includes the LegalQuants Litigation and CourtListener install links. The [guide to legal research connectors](https://scarson.github.io/litigation-workbench/tools.html#research-connectors) uses Descrybe as an example and explains how to use existing firm Lexis access for treatment checks. A browser-only user can use the prompts while sorting out plugin access.

If you cannot use client files in this account, [download the fictional production](https://scarson.github.io/litigation-workbench/practice.html). The later exhibit and worked Excel file are separate. The public-opinion exercise on that page lets you compare two audits against the same reported decision.

Try this in a fresh chat with the plugin selected. The deliberately small example lets you check the result immediately.

> Use damages-reconciliation. On July 1 the ledger shows a $25,000 invoice and a $10,000 receipt applied to it. The contract makes the last $5,000 contingent on a signed acceptance certificate. No certificate is in the supplied record. Assume the other $20,000 was due before July 1 and the receipt applies there. Show the open balance and how much this record supports as due. Give the answer here.

Look for **$15,000 open**, **$10,000 supported as due** and **$5,000 with an unverified trigger**. Then try one of your own approved assignments.

| Choose this skill | A job to give it |
| --- | --- |
| Evidence matrix | Pair each material proposition with its best support, strongest contrary passage and missing proof. |
| Record to deposition | Build an examination around specific admissions, exhibit pinpoints and follow-ups for a qualified answer. |
| Deposition source check | Audit an existing outline from any drafter against its exhibits. Get exact words, a pinpoint and an askable repair. [Run a second pass and see the blind replay](https://scarson.github.io/litigation-workbench/deposition-source-check.html) |
| Damages reconciliation | Bridge the demand to invoices, payments and contractual triggers. Ask for a formula-driven workbook when useful. |
| Lexis research handoff | Prepare searches for counsel to run in Lexis. Draft from independently obtained primary sources and counsel’s authorized verification notes. |
| Brief audit | Locate the draft sentence that exceeds its source, identify the limiting passage and propose a narrower rewrite. |
| Argument review | Read your original beside a written steelman, get a fresh Astra or Sol xhigh challenge where available, and track each objection into a revised position. [Fictional example and reusable prompt](https://scarson.github.io/litigation-workbench/#argument-review) |
| Case treatment check | Ask whether a case still supports a specific proposition. Read subsequent history and adverse opinions, identify the affected passage, and reconcile counsel’s dated Shepard’s check. [Open the assignment](https://scarson.github.io/litigation-workbench/#good-law) |

**What to expect.** We tested the six skills other than the two deposition ones on fictional records. Claude models answered each request with and without the skill. The answers found about as many of the important points either way. Use a skill for a repeatable method and a consistent work product, and check the result as closely as you would without one. The larger model made far fewer unsupported statements than the smaller one, with or without a skill. [Results and limits](evals/README.md#results)

Use approved matter sources and retain originals. A local project can still send relevant content to the model service. The public repository contains the plugin; it is never a destination for matter files. [OpenAI local data handling](https://learn.chatgpt.com/docs/enterprise/chatgpt-work-local-security)

[Compare existing open-source legal tools](LEGAL-TOOLS.md)

## Maintain this repository

`python3 tools/check.py` checks the manifests, skills, site links and downloads. It also runs on every pull request. `python3 tools/build_zip.py` builds the hosted-upload ZIP, and `python3 tools/build_zip.py --compare released.zip` shows whether a released ZIP still matches the plugin. When you change anything under `plugins/litigation-workbench`, raise the version in both `plugin.json` files and publish a release with the rebuilt ZIP attached as `litigation-workbench.zip`.
