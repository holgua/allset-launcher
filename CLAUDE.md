# Working on AllSet Launcher

README.md says what it does and how to test and release it.

- Lean, quick, robust, and maintenance-free for the people that use it. No new files to ship, no dependencies beyond what Bazzite and Linux Mint bring along.
- It follows the system's theme. No WoW visuals. Buttons are only at the bottom right, in the checkbox's place.
- Nothing may flash or jump when the state changes. Work out what the window shows in `Start.current()`, so that a click counts at once.
- Texts are short and in plain words. The user decides when WoW starts, unless auto-start is ticked.
- Addons come only from open sources such as GitHub. Nothing from CurseForge outside its terms.
- A change needs a situation in `tests/drive.py`. Never run that file on a PC with a real Battle.net, because it can close it: use `tests/run.sh`.
- This repository is public. No private details about users or their PCs. Write "the user", never a name.
- Never write a version into the repository or push a tag. `VERSION` stays "dev", and the workflow "Release" numbers the versions.
- An alpha becomes stable only when the user names it.
