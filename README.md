# Claude Skills Encyclopedia

A curated encyclopedia of Claude Agent Skills: a set of our own skills you can install in one command, plus a catalog of external skills from the community, published as a static website. The site is available in English and Slovak.

Website: https://krivanikm.github.io/claude-skills/

## How it was made

This encyclopedia is my idea, and I use it myself. I wanted one place to find useful skills and install them with a single command. I decided what it should do, and AI coding agents wrote our own skills, the website, the scripts and the translations. External skills belong to their original authors.

## Quick install

Install one of our skills:

```bash
curl -fsSL https://raw.githubusercontent.com/krivanikm/claude-skills/main/install.sh | bash -s arch-update
```

Install any skill folder from GitHub:

```bash
curl -fsSL https://raw.githubusercontent.com/krivanikm/claude-skills/main/install.sh | bash -s gh:anthropics/skills/skills/pdf@main
```

Skills are installed into `${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}`. Use `--force` to overwrite an existing folder and `--list` to print our skill ids.

## Our skills

| Id | Category | Summary |
|----|----------|---------|
| arch-update | Linux & sysadmin | Safe Arch Linux updates with news and pacnew checks. |
| linux-diagnose | Linux & sysadmin | Find out why Wi-Fi, audio, Bluetooth, graphics or services fail. |
| system-cleanup | Linux & sysadmin | Find what fills the disk and clean it up safely. |
| repo-status | Developer workflow | Overview of all local git repositories and what is unpushed. |
| daily-plan | Productivity | Daily plan and tasks kept in plain Markdown files. |
| study-buddy | Learning | Explains topics, quizzes and builds flashcards and cheat sheets. |
| folder-tidy | Productivity | Reorganizes a messy folder in safe, reversible steps. |
| worker-router | AI agents & orchestration | Routes tasks between AI workers by difficulty and remaining quota. |
| commit-craft | Developer workflow | Splits changes into clean commits with clear messages. |
| release-notes | Developer workflow | Generates release notes from the git history. |
| readme-refresh | Writing | Updates a README so it matches the current code. |
| dependency-audit | Security & privacy | Audits project dependencies for outdated and vulnerable packages. |
| secret-scan | Security & privacy | Looks for leaked secrets in files and git history. |
| privacy-scrub | Security & privacy | Removes personal data from a repository before publishing. |
| skill-auditor | Skills about skills | Reviews a skill for quality, safety and trigger accuracy. |
| arduino-dev | Hardware & embedded | Headless Arduino builds, uploads and serial debugging with arduino-cli. |
| esp32-dev | Hardware & embedded | ESP32 development with ESP-IDF, Arduino, PlatformIO or MicroPython. |
| fpga-dev | Hardware & embedded | Open-source FPGA flow: lint, simulate, synthesize, place and route, program. |

## External skills

`catalog/external.yaml` lists skills and collections written by other people. They are only linked, never copied, and every entry names its original author and license. Credit goes to the original authors. External skills keep their own licenses.

## Repository layout

```
skills/<id>/SKILL.md      our skills
skills/<id>/meta.yaml     catalog metadata
catalog/external.yaml     external skills and collections
scripts/build.py          builds site/data/skills.json
scripts/lint.py           validates skills and catalog
install.sh                installer
site/                     static website
```

## Local preview

```bash
python3 scripts/build.py && python3 -m http.server -d site
```

## License

MIT, see [LICENSE](LICENSE). External skills keep their own licenses and are only linked, not copied.
