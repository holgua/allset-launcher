"""A stand-in for Battle.net: a window called "Battle.net", the log that says it has signed in, and the updater's log."""
import datetime
import os
import pathlib
import sys
import time

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

home, prefix = pathlib.Path(os.environ["HOME"]), pathlib.Path(os.environ["WINEPREFIX"])
mode = (home / "mode").read_text().split()
GLib.set_prgname("battle.net.exe")
window = Gtk.Window(title="Battle.net Login")
window.set_default_size(500, 300)
window.connect("window-state-event", lambda _, event: (home / "window").write_text(str(event.new_window_state)))
window.show_all()


def later(hours=1):  # the tests' clock runs fast, so everything here is dated ahead
    return datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=hours)


def sign_in():
    logs = prefix / "drive_c/users/steamuser/AppData/Local/Battle.net/Logs"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / f"battle.net-{later():%Y%m%dT%H%M%S}.123.log").write_text("[BNLogin] Logged into Battle.net successfully.")
    window.set_title("Battle.net")
    if "wowupdate" in mode:
        GLib.timeout_add(500, update)


part = 0


def update():
    global part
    part = min(1, part + 0.12)
    log = prefix / "drive_c/ProgramData/Battle.net/Agent/Agent.9000/Logs/Agent-20261230T080000.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as file:
        file.write('{"playable_progress": 0.9, "progress": %.4f, "estimated_time_in_sec": 60}\n' % part)
    os.utime(log, (time.time() + 7200, time.time() + 7200))
    if part == 1:
        (home / "wow-ready").touch()
    return part < 1


if "closes" in mode:
    GLib.timeout_add(1500, sys.exit)
elif "password" in mode:
    GLib.timeout_add(500, lambda: sign_in() if (home / "password-typed").exists() else True)
elif "hangs" not in mode:
    GLib.timeout_add(1500, sign_in)
Gtk.main()
