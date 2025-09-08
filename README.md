[demo video](https://drive.google.com/drive/u/0/folders/1_sezcRKAjrfDbKB-vgWC4EFBpcro-wrx)

## AI Commit Message (Auto Conventional Commits)

Generate Conventional Commit messages from your staged changes using an AI model (Gemini or OpenAI), either as a Git hook or as a CLI.

### Setup

1) Python deps

```bash
pip install -r requirements.txt
```

2) API keys (choose one provider or both)

- Google Gemini: set `GOOGLE_API_KEY`
- OpenAI: set `OPENAI_API_KEY`

Windows PowerShell example:

```powershell
$env:GOOGLE_API_KEY = "YOUR_KEY"
# or
$env:OPENAI_API_KEY = "YOUR_KEY"
```

3) Git hook (prepare-commit-msg)

This repo already includes a `prepare-commit-msg` hook at `.git/hooks/prepare-commit-msg` that invokes `autocommit.py`.

If needed, make it executable (Git Bash):

```bash
chmod +x .git/hooks/prepare-commit-msg
```

Now, when you run `git commit`, the hook will auto-fill a commit message based on your staged diff. If you already provided a message via `-m` or the message file has non-comment content, the hook will not overwrite it.

#### How to run (with the hook)

1) Stage your changes

```bash
git add .
```

2) Commit to trigger the hook (let AI write the message)

```bash
git commit
```

- Your editor opens (if configured). The AI-generated Conventional Commit is already written into the message file. Review/edit if needed, then save and close to finish the commit.
- To write your own message and bypass AI, use:

```bash
git commit -m "your message"
```

#### Vim quick reference (commit editor)

- Save and close:
  - Press Esc to exit INSERT
  - Type `:wq` then Enter
  - Alternatives:
    - `:x` then Enter
    - Shift+ZZ (uppercase Z twice)
- Save only (don’t close): `:w` then Enter
- Abort commit (don’t save): `:q!` then Enter
- Abort commit with explicit error code: `:cq` then Enter

### Workflow

- **git add -A**: Stage your changes.
- **git commit**: The `prepare-commit-msg` hook runs.
- **Hook calls `autocommit.py`**, which:
  - Reads staged diff and trims it if needed
  - Selects provider (Gemini if `GOOGLE_API_KEY`, otherwise OpenAI if `OPENAI_API_KEY`)
  - Asks the LLM for a single-line Conventional Commit
  - Writes it into the commit message file only if it’s empty (ignored when you use `-m`)
- **Your editor opens** with the AI message — edit if you want, then save.
- **Commit completes** with a clean, standardized message.

### CLI usage (without hook)

```bash
python autocommit.py --provider auto
```

Options:

- `--provider {auto,gemini,openai}`: provider selection. `auto` picks based on env keys
  - Order: Gemini if `GOOGLE_API_KEY` is set, otherwise OpenAI if `OPENAI_API_KEY` is set
- `--model MODEL_NAME`: override model (defaults: `gemini-2.0-flash` or `gpt-4o-mini`)
- `--max-chars N`: trim diff to N characters (default 30000)
- `--output-file PATH`: write directly to a commit message file (for hooks)

### Notes

- The script reads the staged diff via `git diff --staged`.
- If no staged changes, it exits without error and does not overwrite the commit message.
- Provider selection order for `--provider auto`: Gemini if `GOOGLE_API_KEY` is set, otherwise OpenAI if `OPENAI_API_KEY` is set.

## Reflection: How this project helps my workflow

### The pain it removes

- Context switching: Writing good Conventional Commits breaks flow right after coding.
- Inconsistency: Team history gets noisy (vague "update", "fix bug" messages), hurting reviews and changelogs.
- Friction: Summarizing multi-file diffs under time pressure leads to low-quality messages.

### What changes in practice

- Commit quality by default: Every git commit opens with a clear one-liner (type, optional scope, concise summary). I still edit if needed.
- Zero extra steps: No new commands—runs in `prepare-commit-msg`. My muscle memory stays intact.
- Lower cognitive load: The staged diff is fresh; AI does the first draft so I can stay in dev mode.
- Safe by design: If I pass `-m` or typed anything, the hook won’t overwrite. Missing keys/offline? It exits cleanly.

### Measurable impact

- Time saved: ~20–40 seconds per commit × ~25 commits/week ≈ 8–15 minutes/week solo; hours/month across a team.
- Review efficiency: Cleaner history makes PR triage and release notes faster (less back-and-forth about intent).