# ESP32-AI-Agent-Skill — Plugin Listing Submission Guide

> Ready-to-run commands and PR content for submitting to every major Claude plugin/skill listing on GitHub, plus the official Anthropic registry.

---

## Quick Reference — Target Repositories

| # | Repository | Stars | Format | Category Fit |
|---|-----------|-------|--------|-------------|
| 1 | [rohitg00/awesome-claude-code-toolkit](https://github.com/rohitg00/awesome-claude-code-toolkit) | 4k+ | Table in README + plugin folder | Plugins |
| 2 | [hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code) | 2k+ | Bulleted list `[Name](url) by Author - desc` | Skills / Plugins |
| 3 | [ComposioHQ/awesome-claude-plugins](https://github.com/ComposioHQ/awesome-claude-plugins) | 1k+ | Bulleted list `[name](url) - desc` by category | Plugins |
| 4 | [travisvn/awesome-claude-skills](https://github.com/travisvn/awesome-claude-skills) | 1k+ | Table + bulleted collections | Individual Skills |
| 5 | [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills) | 500+ | Bulleted list `[Name](url) - desc` | Skills |
| 6 | [jqueryscript/awesome-claude-code](https://github.com/jqueryscript/awesome-claude-code) | 1k+ | Badge + link + star count | Plugins |
| 7 | [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) | 500+ | Domain table | Engineering skills |
| 8 | Official Anthropic Plugin Directory | Official | 3-step web form | Official registry |

---

## Submission Status

| # | Repository | Status | PR/Link |
|---|-----------|--------|---------|
| 0 | Official Anthropic Plugin Directory | ✅ Submitted | via claude.ai/settings/plugins/submit |
| 1 | rohitg00/awesome-claude-code-toolkit | ✅ PR created | Branch: `add-esp32-ai-agent-skill` |
| 2 | hesreallyhim/awesome-claude-code | ⚠️ Branch pushed | PR requires manual creation via web UI (repo restricts `CreatePullRequest` API) |
| 3 | ComposioHQ/awesome-claude-plugins | ✅ PR created | Branch: `add-esp32-plugin` |
| 4 | travisvn/awesome-claude-skills | ✅ PR created | Branch: `add-esp32-skill` |
| 5 | ComposioHQ/awesome-claude-skills | ✅ PR created | Branch: `add-esp32-skill` (fork name: `awesome-claude-skills-composio`) |
| 6 | jqueryscript/awesome-claude-code | ✅ PR created | Branch: `add-esp32-plugin` |
| 7 | alirezarezvani/claude-skills | ⏳ Not submitted | Best as an issue, not a PR (repo bundles skills into its own folder structure) |

---

## 0. Official Anthropic Plugin Directory

**Submission URL:** https://claude.ai/settings/plugins/submit

> **Note:** The old URL `https://clau.de/plugin-directory-submission` redirects here. The actual form is at `claude.ai/settings/plugins/submit` and requires being logged in to your Claude account.

This is a **3-step web form** (not a GitHub PR):

### Step 1: Introduction
- Read the terms: submissions are reviewed, not guaranteed inclusion
- Check the consent checkbox authorizing Anthropic to contact you and process info per their Privacy Policy and Software Directory Terms
- Click "Next"

### Step 2: Plugin information
- **Link to plugin** (required): `https://github.com/ezrover/ESP32-AI-Agent-Skill`
- **Plugin homepage**: `https://github.com/ezrover/ESP32-AI-Agent-Skill` (can be same as repo if no separate docs site)
- **Plugin name** (required): `ESP32-AI-Agent-Skill`
- **Plugin description** (required): Expert ESP32 embedded systems plugin for Claude Code and Cowork. Provides chip selection guidance across 12 ESP32 variants (ESP32, S2, S3, C2, C3, C5, C6, C61, H2, H4, P4, S31), GPIO pin validation across 11 variants with anti-bricking safety checks (strapping pins, flash-connected pins, S3 Octal PSRAM GPIO33–37, ADC2/WiFi conflicts), modern Arduino v3.x and ESP-IDF v5.5/v6.0 code generation, LVGL v8.2–v9.6 UI reference docs, and 70+ Waveshare board docs (pinout tables for selected S3/C6 boards; feature summaries for Camera/E-Paper/General and P4/C5, with P4/C5 linking Waveshare Wiki schematics for pinouts). The first hardware/embedded Claude Code plugin.
- **Example use cases** (required): Provide 3-5 concrete examples showing user prompts and what the plugin does. Format: `Example 1: "prompt" — what happens`

### Step 3: Submission details
- **Supported platforms** (required, check at least one): Claude Code, Claude Cowork
- **License type**: `MIT`
- **Privacy policy URL**: (optional)
- **Submitter email**: Pre-filled from your Claude account
- Click "Submit for review"

### Learnings
- The form auto-fills your email from your logged-in Claude account
- "Plugin name" should match your repo name — they warn against using brand names you don't own
- The "Supported platforms" checkboxes are finicky with programmatic form filling; clicking directly works better
- There is no GitHub repo for the official registry (the old `anthropics/claude-plugins-official` reference was incorrect)
- After submission you can view status at claude.ai/settings/plugins/submissions

---

## 1. rohitg00/awesome-claude-code-toolkit

**Format:** Markdown table row in README + optional plugin folder submission.
**CONTRIBUTING.md:** Yes — fork → branch → add → PR. Commit format: `"Add new-skill: description"`.

### README table entry (add under the Plugins table)

```markdown
| [ESP32-AI-Agent-Skill](https://github.com/ezrover/ESP32-AI-Agent-Skill) | | Expert ESP32 embedded systems plugin — chip selection across 12 SoCs (11 validated), GPIO validation with anti-bricking safety, Arduino v3.x / ESP-IDF v5.5–v6.0 code gen, LVGL v8–v9.6 refs, 70+ Waveshare boards. Install: `claude /install-plugin https://github.com/ezrover/ESP32-AI-Agent-Skill` |
```

### Commands

```bash
# Fork and clone
gh repo fork rohitg00/awesome-claude-code-toolkit --clone
cd awesome-claude-code-toolkit

# Create branch
git checkout -b add-esp32-ai-agent-skill

# Edit README.md — add the table row above in the Plugins section
# (manually or with sed)

# Commit and push
git add README.md
git commit -m "Add ESP32-AI-Agent-Skill: embedded systems plugin with GPIO validation and code gen"
git push origin add-esp32-ai-agent-skill

# Open PR
gh pr create \
  --title "Add ESP32-AI-Agent-Skill plugin" \
  --body "$(cat <<'EOF'
## What

Adds [ESP32-AI-Agent-Skill](https://github.com/ezrover/ESP32-AI-Agent-Skill) to the plugins table.

## Description

A Claude Code plugin for ESP32 embedded systems development:
- Chip selection guidance across 12 ESP32 SoCs (ESP32, S2, S3, C2, C3, C5, C6, C61, H2, H4, P4, S31; 11 validated in scripts)
- GPIO pin validation with anti-bricking safety checks (strapping pins, flash pins, S3 Octal PSRAM, ADC2/WiFi conflicts)
- Modern code generation for Arduino v3.x and ESP-IDF v5.5/v6.0
- LVGL reference docs (v8.2–v9.6) with migration guides
- 70+ Waveshare board docs
- Comprehensive automated test suite, MIT licensed

Install: `claude /install-plugin https://github.com/ezrover/ESP32-AI-Agent-Skill`
EOF
)"
```

---

## 2. hesreallyhim/awesome-claude-code

**Format:** Bulleted list — `[Name](url) by [Author](author-url) - Description`.
**Best section:** 🧠 Agent Skills → or 🔌 Claude Plugins

### Entry to add

```markdown
- [ESP32-AI-Agent-Skill](https://github.com/ezrover/ESP32-AI-Agent-Skill) by [ezrover](https://github.com/ezrover) - Expert ESP32 embedded systems plugin with chip selection across 12 SoCs (11 validated), GPIO pin validation (anti-bricking safety checks for strapping pins, flash pins, S3 Octal PSRAM, ADC2/WiFi conflicts), modern Arduino v3.x and ESP-IDF v5.5/v6.0 code generation, LVGL v8.2–v9.6 reference docs, and 70+ Waveshare board docs.
```

### Commands

```bash
gh repo fork hesreallyhim/awesome-claude-code --clone
cd awesome-claude-code
git checkout -b add-esp32-ai-agent-skill

# Edit README.md — add entry in the Plugins section

git add README.md
git commit -m "Add ESP32-AI-Agent-Skill: embedded systems plugin"
git push origin add-esp32-ai-agent-skill

gh pr create \
  --title "Add ESP32-AI-Agent-Skill" \
  --body "$(cat <<'EOF'
Adds ESP32-AI-Agent-Skill — a Claude Code plugin for ESP32 embedded systems development with GPIO validation, code generation, and hardware reference docs.

**Repo:** https://github.com/ezrover/ESP32-AI-Agent-Skill
**License:** MIT | **Tests:** 100+ automated tests
EOF
)"
```

---

## 3. ComposioHQ/awesome-claude-plugins

**Format:** Bulleted list under category headers — `[name](url) - Description`.
**Best section:** Backend & Architecture, or a new "Hardware & Embedded" section.
**CONTRIBUTING:** Fork → add plugin folder + README entry → PR. Must address genuine use case, not duplicate existing.

### Entry to add

```markdown
- [ESP32-AI-Agent-Skill](https://github.com/ezrover/ESP32-AI-Agent-Skill) - ESP32 embedded systems expert with chip selection across 12 SoCs (11 validated), GPIO validation with anti-bricking safety checks, modern Arduino v3.x / ESP-IDF v5.5–v6.0 code generation, LVGL v8–v9.6 references, and 70+ Waveshare board docs.
```

### Commands

```bash
gh repo fork ComposioHQ/awesome-claude-plugins --clone
cd awesome-claude-plugins
git checkout -b add-esp32-plugin

# Edit README.md — add entry under appropriate section

git add README.md
git commit -m "Add ESP32-AI-Agent-Skill plugin for embedded systems"
git push origin add-esp32-plugin

gh pr create \
  --title "Add ESP32-AI-Agent-Skill plugin" \
  --body "$(cat <<'EOF'
## Summary

Adds ESP32-AI-Agent-Skill — the first hardware/embedded systems plugin in this collection.

- GPIO pin validation with safety checks preventing hardware damage
- Code generation for Arduino and ESP-IDF
- 12 ESP32 SoCs (11 validated), LVGL v8–v9.6 UI, 70+ Waveshare boards
- MIT licensed, 100+ automated tests

**Repo:** https://github.com/ezrover/ESP32-AI-Agent-Skill
EOF
)"
```

---

## 4. travisvn/awesome-claude-skills

**Format:** Table for individual skills, bulleted list for collections.
**Best section:** Individual Skills table (Hardware/IoT category) or Tools section.

### Table entry

```markdown
| [ESP32-AI-Agent-Skill](https://github.com/ezrover/ESP32-AI-Agent-Skill) | ESP32 embedded systems — chip selection (12 SoCs / 11 validated), GPIO validation with anti-bricking safety, Arduino v3.x / ESP-IDF v5.5–v6.0 code gen, LVGL v8–v9.6 refs, 70+ Waveshare boards |
```

### Commands

```bash
gh repo fork travisvn/awesome-claude-skills --clone
cd awesome-claude-skills
git checkout -b add-esp32-skill

# Edit README.md — add table row in Individual Skills section

git add README.md
git commit -m "Add ESP32-AI-Agent-Skill for embedded systems development"
git push origin add-esp32-skill

gh pr create \
  --title "Add ESP32-AI-Agent-Skill" \
  --body "$(cat <<'EOF'
Adds ESP32-AI-Agent-Skill — embedded systems skill with GPIO validation, code generation, and hardware reference documentation for 12 ESP32 SoCs (11 validated).

https://github.com/ezrover/ESP32-AI-Agent-Skill
EOF
)"
```

---

## 5. ComposioHQ/awesome-claude-skills

**Format:** Bulleted list — `[Name](url) - Description`.
**Best section:** Development & Code Tools, or a new Hardware/IoT section.

### Entry

```markdown
- [ESP32-AI-Agent-Skill](https://github.com/ezrover/ESP32-AI-Agent-Skill) - ESP32 embedded systems with chip selection, GPIO pin validation, Arduino/ESP-IDF code generation, LVGL UI references, and Waveshare board pinouts. *By @ezrover*
```

### Commands

```bash
gh repo fork ComposioHQ/awesome-claude-skills --clone
cd awesome-claude-skills
git checkout -b add-esp32-skill

# Edit README.md

git add README.md
git commit -m "Add ESP32-AI-Agent-Skill"
git push origin add-esp32-skill

gh pr create \
  --title "Add ESP32-AI-Agent-Skill" \
  --body "Adds ESP32-AI-Agent-Skill for embedded systems development. https://github.com/ezrover/ESP32-AI-Agent-Skill"
```

---

## 6. jqueryscript/awesome-claude-code

**Format:** Badge + `**name** (⭐ count) - Description`. Badge: ✨ for <100 stars.
**Best section:** 🔌 Claude Plugins or 🧠 Agent Skills

### Entry

```markdown
- ✨ **[ESP32-AI-Agent-Skill](https://github.com/ezrover/ESP32-AI-Agent-Skill)** - ESP32 embedded systems plugin with chip selection across 12 SoCs (11 validated), GPIO validation with anti-bricking safety, modern Arduino v3.x / ESP-IDF v5.5–v6.0 code gen, LVGL v8–v9.6 refs, and 70+ Waveshare boards.
```

### Commands

```bash
gh repo fork jqueryscript/awesome-claude-code --clone
cd awesome-claude-code
git checkout -b add-esp32-plugin

# Edit README.md

git add README.md
git commit -m "Add ESP32-AI-Agent-Skill plugin"
git push origin add-esp32-plugin

gh pr create \
  --title "Add ESP32-AI-Agent-Skill" \
  --body "Adds ESP32-AI-Agent-Skill — first embedded/hardware plugin. GPIO validation, code gen, 12 ESP32 SoCs. https://github.com/ezrover/ESP32-AI-Agent-Skill"
```

---

## 7. alirezarezvani/claude-skills

**Format:** Domain table with columns: Domain | Count | Highlights | Details folder path.
**Note:** This repo bundles skills directly. Best approach is to open an issue suggesting inclusion rather than a PR, since they'd need to integrate your skill into their folder structure.

### Issue title

```
Feature request: Add ESP32 embedded systems skill
```

### Issue body

```markdown
## Suggestion

Add an ESP32 embedded systems skill covering:
- Chip selection across 12 ESP32 SoCs (11 validated in scripts)
- GPIO pin validation with anti-bricking safety checks
- Modern Arduino v3.x and ESP-IDF v5.5/v6.0 code generation
- LVGL v8.2–v9.6 reference documentation
- 70+ Waveshare board references

The skill is open source (MIT) and available as a Claude Code plugin:
https://github.com/ezrover/ESP32-AI-Agent-Skill

This would be the first hardware/embedded engineering domain in the collection.
```

---

## Batch Script — Submit All PRs

Save this as `submit-all-listings.sh` and run after installing `gh`:

```bash
#!/bin/bash
set -e

REPO_URL="https://github.com/ezrover/ESP32-AI-Agent-Skill"
PLUGIN_DESC="ESP32 embedded systems plugin — chip selection across 12 SoCs (11 validated), GPIO validation with anti-bricking safety, Arduino v3.x / ESP-IDF v5.5–v6.0 code gen, LVGL v8–v9.6 refs, 70+ Waveshare boards"

# List of repos to fork and PR
declare -A REPOS
REPOS[rohitg00/awesome-claude-code-toolkit]="add-esp32-ai-agent-skill"
REPOS[hesreallyhim/awesome-claude-code]="add-esp32-ai-agent-skill"
REPOS[ComposioHQ/awesome-claude-plugins]="add-esp32-plugin"
REPOS[travisvn/awesome-claude-skills]="add-esp32-skill"
REPOS[ComposioHQ/awesome-claude-skills]="add-esp32-skill"
REPOS[jqueryscript/awesome-claude-code]="add-esp32-plugin"

for repo in "${!REPOS[@]}"; do
  branch="${REPOS[$repo]}"
  dirname=$(echo "$repo" | cut -d'/' -f2)
  
  echo "=== Processing $repo ==="
  gh repo fork "$repo" --clone --default-branch-only
  cd "$dirname"
  git checkout -b "$branch"
  
  echo ""
  echo ">>> Now manually edit README.md in $(pwd) <<<"
  echo ">>> Add the ESP32-AI-Agent-Skill entry in the correct format <<<"
  echo ">>> Then run: git add README.md && git commit -m 'Add ESP32-AI-Agent-Skill' && git push origin $branch <<<"
  echo ""
  
  cd ..
done

echo ""
echo "=== Don't forget: ==="
echo "1. Submit to official Anthropic registry: https://clau.de/plugin-directory-submission"
echo "2. Open issue on alirezarezvani/claude-skills for inclusion"
```

---

## PR Best Practices (Observed from Successful Submissions)

1. **Keep it minimal** — one entry, one file changed (README.md)
2. **Match the existing format exactly** — don't add extra columns, badges, or formatting
3. **Place in the right category** — if no hardware/embedded section exists, add near "Backend" or "Developer Productivity"
4. **PR title format:** `Add [PluginName]` or `Add [PluginName]: short description`
5. **PR body:** 3-5 bullet points about what makes it unique
6. **Unique angle:** Emphasize this is the **first hardware/embedded systems plugin** — most listings are 100% software-focused
7. **Include install command** where the format allows it

---

## Practical Learnings from Actual Submissions (April 2026)

### Fork naming conflicts
When forking two repos with the same name (e.g., `travisvn/awesome-claude-skills` and `ComposioHQ/awesome-claude-skills`), GitHub won't allow two forks named `awesome-claude-skills`. Use the `--fork-name` flag:
```bash
gh repo fork ComposioHQ/awesome-claude-skills --clone --fork-name awesome-claude-skills-composio
```

### Some repos restrict PR creation via API
`hesreallyhim/awesome-claude-code` returned `"ezrover does not have the correct permissions to execute CreatePullRequest"` when using `gh pr create`. The branch was pushed successfully, but the PR must be created manually via the GitHub web UI at `https://github.com/hesreallyhim/awesome-claude-code/compare/main...ezrover:add-esp32-ai-agent-skill`.

### Entry placement matters
Each repo has different formatting. Read the existing entries carefully:
- **rohitg00/awesome-claude-code-toolkit**: Markdown table with `| [Name](url) | | Description |`
- **hesreallyhim/awesome-claude-code**: Bulleted list with `- [Name](url) by [Author](url) - Description` (50+ word descriptions are common)
- **ComposioHQ/awesome-claude-plugins**: Bulleted list under category headers `- [Name](url) - Description`
- **travisvn/awesome-claude-skills**: Table with `| **[Name](url)** | Description |` (bold name)
- **ComposioHQ/awesome-claude-skills**: Bulleted list `- [Name](url) - Description. *By [@author](url)*`
- **jqueryscript/awesome-claude-code**: Bulleted list `- [**Name**](url): Description` (bold name, colon separator)

### The `gh` CLI workflow
The fastest reliable workflow for each repo:
```bash
gh repo fork OWNER/REPO --clone --default-branch-only
cd REPO
git checkout -b add-esp32-ai-agent-skill
# Edit README.md
git add README.md
git commit -m "Add ESP32-AI-Agent-Skill: embedded systems plugin"
git push origin add-esp32-ai-agent-skill
gh pr create --title "Add ESP32-AI-Agent-Skill" --body "..."
```

### Official Anthropic registry
- The form is at `claude.ai/settings/plugins/submit`, not a GitHub repo
- It's a React app — programmatic `form_input` may not trigger state updates; direct clicks on checkboxes work more reliably
- Your email is auto-populated from your Claude account
- After submission, check status at `claude.ai/settings/plugins/submissions`
- Submitting does not guarantee inclusion; Anthropic reviews all submissions
