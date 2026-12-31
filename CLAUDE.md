# Working on AllSet Launcher

README.md is the installation manual that players get: short and precise. CONTRIBUTING.md says what the launcher does and how to test and release it.

- Lean, quick, robust, and maintenance-free for the people that use it. No new files to ship, no dependencies beyond what Bazzite and Linux Mint bring along.
- It follows the system's theme. No WoW visuals. Buttons are only at the bottom right, in the checkbox's place.
- Nothing may flash or jump when the state changes. Work out what the window shows in `Start.current()`, so that a click counts at once.
- Texts are short and in plain words. The user decides when WoW starts, unless auto-start is ticked.
- Addons come only from open sources such as GitHub. Nothing from CurseForge outside its terms.
- A change needs a situation in `tests/drive.py`. Run it with `tests/run.sh`.
- Before a change to `allset-launcher` goes to `main`, `tests/run.sh` has to pass on all three systems, on your own machine. The release repeats only the Mint tests.
- **Hard border: this repository is public, and nothing gets in that is private or has nothing to do with AllSet Launcher.** No names, addresses, keys, folders or
  devices of users, no other projects, no links to Claude sessions, also when a tool wants to add one to a commit. That counts for files, commit messages, branches,
  pull requests, issues, releases and pictures. Write "the user", never a name.
- `check.py` stops such a push before it becomes public. Before the first commit in a new copy, run `git config core.hooksPath .githooks`.
  Never push with `--no-verify`. If it stops something harmless, change its rules in a commit of its own and say so to the user.
  It can't judge pictures or what is typed on GitHub: read those yourself first.
- GitHub writes the account's name into the commit when a pull request is merged with its button. So once the tests of a pull request have passed, push its commits to
  `main` instead (`git push origin HEAD:main`), with the author "Claude <noreply@anthropic.com>". GitHub then marks it as merged.
- Never write a version into the repository or push a tag. `VERSION` stays "dev", and the workflow "Release" numbers the versions.
- An alpha becomes stable only when the user names it.
