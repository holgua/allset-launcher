# How AllSet Launcher works, and how to change it

To install it, see [README.md](README.md).

## What it does

- Finds the addons of its list that are installed already, whichever way, and keeps them up to date.
- Never touches addons that aren't in its list, but shows them, with a sign if they are too old for the installed WoW.
- WoW starts only once all addons are up to date. If one can't be updated, the launcher says so and waits.
- With "Auto-start WoW after updates", the game starts by itself, unless you opened "Choose addons…" meanwhile. Whatever you can do next
  is always at the bottom right, in the checkbox's place.
- Addons come straight from their makers on GitHub. Auctionator has no free download there, so it is only listed.
  aux-forever follows once its version 0.10.2 is out.
- AllSet comes as "Stable" or "Alpha". Alpha is the newest version of all, so also a stable one if that is newer.
- It sends nothing about you or your PC anywhere, and never sees your password: you enter that in Battle.net's own window. It asks only GitHub for new versions,
  and checks whether Battle.net can be reached.
- If a new version of the launcher crashes, the next start goes back to the one before.

## Versions

Numbered like AllSet's: one number, one higher with every release. Every change comes out as an alpha, such as `12-alpha`. An alpha that has proved good
becomes stable under the same number: `12`. An installed alpha updates itself to the newest alpha, a stable version to the newest stable one.

## Work on it

The program is the one file `allset-launcher`: Python and GTK 3, which both systems bring along. A new addon is a line in `ADDONS`.
The icon is the thumbs up of AllSet. `icon.py` cuts it to size and writes it into the program.

`tests/run.sh` plays 39 situations in the real window, on Bazzite, Mint 22.3 and Mint 27, each in a container. Needs Docker and about 25 GB.
`tests/run.sh mint27 password` plays one. The situations are in `tests/drive.py`.

`check.py` stops a push that contains anything private, or anything that isn't part of AllSet Launcher. Switch it on in a new copy with
`git config core.hooksPath .githooks`.

Releases make themselves: merging a change to `allset-launcher` publishes the next alpha once the tests pass. To make one stable, run the workflow "Release" with its name.

Left for later: other launchers than Lutris, installing WoW, taking care of Proton and the graphics driver.
