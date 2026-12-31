# AllSet Launcher

Starts WoW Forever on Linux: signs in to Battle.net, updates your addons, starts the game, and closes itself.
Made for Bazzite and Linux Mint, with Battle.net in Lutris. From the makers of the addon [AllSet](https://github.com/holgua/wow-forever-addon-allset). Not from Blizzard.

**This is a test version.** On Bazzite it has run with the real Battle.net. On Linux Mint it has only been tested with stand-ins for Battle.net and WoW,
and so has Lutris as a Flatpak.

## Install

You need:

- Bazzite, or Linux Mint 22.3 or 27
- Lutris, from the system's own packages or as a Flatpak
- Battle.net installed in Lutris, with "Keep me logged in" ticked, and WoW Forever installed in Battle.net

Paste this into a terminal:

    wget -qO- https://raw.githubusercontent.com/holgua/allset-launcher/main/install.sh | bash

It needs no password. AllSet Launcher is then on the desktop, and in the app menu under Games. From then on it updates itself.
[install.sh](install.sh) is short, if you want to read first what it does.

If you already have addons from the launcher's list, such as Questie or Details!, it replaces them with its own copy and keeps that up to date. Your settings in the
game stay. Unticking an addon under "Choose addons…" deletes it.

**Something doesn't work?** Open an [issue](https://github.com/holgua/allset-launcher/issues) with a screenshot, and with what the terminal prints after
`python3 ~/.local/share/allset-launcher/allset-launcher`. Issues are public, so take out your user name if it shows up in there.

**Uninstall:** delete `~/.local/share/allset-launcher`, `~/.local/share/applications/allset-launcher.desktop`, `~/.config/allset-launcher.json`,
`~/.local/share/icons/hicolor/*/apps/allset-launcher.png` and the icon on the desktop. The addons stay.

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
