# AllSet Launcher

Signs in to Battle.net, updates your addons and starts WoW Forever, on Bazzite and Linux Mint. This is a test version.

## Before you start

You need Bazzite, or Linux Mint 22.3 or 27, and:

1. **Lutris**, from your system's software store. The Flatpak works too.
2. **Battle.net**, installed in Lutris. Sign in there once with "Keep me logged in" ticked.
3. **WoW Forever**, installed in Battle.net.

## Install

Open a terminal, paste this line and press Enter. It needs no password.

    wget -qO- https://raw.githubusercontent.com/holgua/allset-launcher/main/install.sh | bash

**AllSet Launcher** is now on your desktop, and in the app menu under Games. It keeps itself up to date.

## Play

1. Open AllSet Launcher and click **Choose addons…** to pick your addons.
2. Click **Start WoW now** when it appears. With **Auto-start WoW after updates** ticked, WoW starts by itself.

If you already have an addon from the list, such as Questie, the launcher replaces it with its own copy. Your settings in the game stay.
Unticking an addon deletes it. Addons that aren't in the list are never touched.

## If something doesn't work

- **“Lutris isn’t installed” or “Battle.net isn’t in Lutris”:** go through "Before you start" again.
- **“Where is WoW Forever?”:** choose the folder `_forever_`. It is inside `World of Warcraft`, where Battle.net installed the game.
- **Anything else:** open an [issue](https://github.com/holgua/allset-launcher/issues) with a screenshot, and with what the terminal prints after this line.
  Issues are public, so take out your user name if you see it.

      python3 ~/.local/share/allset-launcher/allset-launcher

## Uninstall

Your addons stay.

    rm -rf ~/.local/share/allset-launcher ~/.local/share/applications/allset-launcher.desktop ~/.config/allset-launcher.json
    rm -f ~/.local/share/icons/hicolor/*/apps/allset-launcher.png "$(xdg-user-dir DESKTOP)/allset-launcher.desktop"

---

From the makers of the addon [AllSet](https://github.com/holgua/wow-forever-addon-allset). Not from Blizzard. [How it works, and how to change it](CONTRIBUTING.md)
