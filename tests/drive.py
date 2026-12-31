"""Plays one situation through in the real window, with stand-ins for GitHub, Lutris, Battle.net and WoW.

tests/run.sh runs every situation in a container of its own. Usage there: drive.py <situation>
"""
import ctypes
import faulthandler
import http.server
import io
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import types
import zipfile

TESTS = pathlib.Path(__file__).resolve().parent
PROGRAM = TESTS.parent / "allset-launcher"
SPEED = 8  # the launcher's clock runs this much faster
HOME = pathlib.Path(tempfile.mkdtemp())
PREFIX = HOME / "Games/battlenet"
WOW = PREFIX / "drive_c/Program Files (x86)/World of Warcraft/_forever_"
ADDONS = WOW / "Interface/AddOns"
SETTINGS = HOME / ".config/allset-launcher.json"
OUT = pathlib.Path(os.environ.get("OUT", "/tmp"))


# ---------- GitHub ----------

def addon_zip(folders, inside=""):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for folder, toc in folders.items():
            archive.writestr(f"{inside}{folder}/{folder.split('/')[-1]}.toc", toc)
            archive.writestr(f"{inside}{folder}/code.lua", "x = 1\n" * 20000)
    return data.getvalue()


class GitHub(http.server.BaseHTTPRequestHandler):
    broken = set()  # parts of addresses that fail
    status = 503
    slow = 0.0
    foreign = False  # Pawn's download brings another addon along
    elsewhere = ""  # answers that lead away from GitHub
    own = {}  # AllSet Launcher's own versions
    stable = True  # there is a stable one
    interface = 16001
    asked = []
    stable_again = False  # a stable AllSet that is newer than the newest alpha

    def log_message(self, *_):
        pass

    def allset(self, release):
        """In GitHub's order, which isn't by date. 402 is the newest stable one, behind more alphas than fit on a short page."""
        def one(version, day, alpha=True):
            return release("AllSet", version, f"AllSet-Tests-{version}.zip", f"AllSet-{version}.zip", prerelease=alpha, day=day)
        found = [one(f"{number}-alpha", "20") for number in range(420, 432)] + [one("402", "28", False), one("406-alpha", "29")]
        if self.stable_again:
            found.append(one("407", "30", False))
        return found[:int(self.path.partition("per_page=")[2] or 0)]

    def do_GET(self):
        base = f"http://127.0.0.1:{self.server.server_port}"
        self.asked.append(self.path)
        toc = f"## Interface: 11508, {self.interface}\n"

        def release(name, version, *files, prerelease=False, day="01"):
            return {"draft": False, "published_at": f"2026-12-{day}T10:00:00Z", "prerelease": prerelease, "tag_name": version,
                    "assets": [{"name": file, "browser_download_url": f"{self.elsewhere or base}/file/{name}/{file}"} for file in files]}
        answers = {
            "/repos/Questie/Questie/releases": [release("Questie", "v12.22.1", "Questie-v12.22.1.zip", "release.json")],
            "/repos/VgerMods/Pawn/releases": [release("Pawn", "Pawn-2.14.12", "Pawn-2.14.12-mainline.zip", "Pawn-2.14.12-forever.zip")],
            "/repos/holgua/wow-forever-addon-allset/releases": self.allset(release),
            "/repos/grumpyaddons/MacroManager/releases": [release("MacroManager", "1.9", "MacroManager-1.9-nolib.zip", "MacroManager-1.9.zip")],
            "/repos/Tercioo/Details-Damage-Meter/commits/master": {"sha": "abc123", "commit": {"committer": {"date": "2026-12-20T10:00:00Z"}}},
            "/repos/VampiresInc/Mailwright/releases": [release("Mailwright", "v0.2.19", "Mailwright-0.2.19.zip", "Mailwright-0.2.19-classic.zip",
                                                               "Mailwright-0.2.19-forever.zip", "release.json")],
            "/repos/dibenkobit/upgrade-scout/releases": [release("UpgradeScout", "2.12.0", "UpgradeScout-2.12.0-forever.zip", "release.json")],
            "/file/UpgradeScout/release.json": {"releases": [
                {"filename": "UpgradeScout-2.12.0-forever.zip", "nolib": False, "metadata": [{"flavor": "forever", "interface": 16001}]}]},
            "/file/Mailwright/release.json": {"releases": [
                {"filename": "Mailwright-0.2.19.zip", "nolib": False, "metadata": [{"flavor": "mainline", "interface": 120105}]},
                {"filename": "Mailwright-0.2.19-forever.zip", "nolib": False, "metadata": [{"flavor": "forever", "interface": 16001}]}]},
            "/own/repo/releases/tag/9": {},
            "/file/Questie/release.json": {"releases": [{"filename": "Questie-v12.22.1.zip", "nolib": False, "metadata": [{"flavor": "forever", "interface": 16001}]}]},
        }
        zips = {"/file/Questie/Questie-v12.22.1.zip": addon_zip({"Questie": toc, "QuestieDB": toc}),
                "/file/Pawn/Pawn-2.14.12-forever.zip": addon_zip({"Pawn": toc, **({"Auctionator": toc} if self.foreign else {})}),
                "/file/UpgradeScout/UpgradeScout-2.12.0-forever.zip": addon_zip({"UpgradeScout": toc}),
                "/file/Mailwright/Mailwright-0.2.19-forever.zip": addon_zip({"Mailwright": toc}),
                **{f"/file/AllSet/AllSet-{version}.zip": addon_zip({"AllSet": f"{toc}## Version: {version}\n"}) for version in ("402", "406-alpha", "407")},
                "/file/MacroManager/MacroManager-1.9.zip": addon_zip({"MacroManager": toc, "MacroManagerData": toc}),
                "/Tercioo/Details-Damage-Meter/archive/abc123.zip": addon_zip({"Details-abc123": toc, "Details-abc123/plugins/Details_Streamer": toc})}
        path = self.path.split("?")[0]
        if any(part in path for part in self.broken):
            return self.send_error(self.status)
        if path in ("/own/repo/releases/latest", "/own/repo/releases/latest/download/allset-launcher") and self.stable:
            self.send_response(302)
            self.send_header("Location", f"{base}/own/repo/releases/" + ("download/9/allset-launcher" if "download" in path else "tag/9"))
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if path == "/own/repo/releases.atom":  # not in the order of the numbers, like when an older alpha becomes stable
            tags = ("9", "10-alpha", "11-alpha", "9-alpha")
            data = "".join(f'<link rel="alternate" type="text/html" href="{base}/own/repo/releases/tag/{tag}"/>\n' for tag in tags).encode()
        else:
            data = self.own.get(path.split("/")[-2]) if path.startswith("/own/repo/releases/download/") else (
                zips.get(path) or (json.dumps(answers[path]).encode() if path in answers else None))
        if data is None:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        for start in range(0, len(data), max(1, len(data) // 10)):
            self.wfile.write(data[start:start + max(1, len(data) // 10)])
            time.sleep(self.slow)


def serve(port=0):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), GitHub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# ---------- The PC ----------

def prepare(mode="", addons=("Questie", "Pawn"), flatpak=False, **settings):
    """A home folder with Lutris, Battle.net and WoW in it, and addons that were chosen but not downloaded yet."""
    (HOME / "mode").write_text(mode)
    ADDONS.mkdir(parents=True)
    (WOW / "Wow.exe").touch()
    (WOW.parent / ".build.info").write_text("Branch!STRING:0|Version!STRING:0|Product!STRING:0\neu|1.60.1.65000|wow_forever|\neu|12.0.7.65000|wow|\n")
    (PREFIX / "pfx").symlink_to(".")  # as umu makes it
    data, config = HOME / ".local/share/lutris", HOME / ".config/lutris/games"
    if flatpak:
        data, config = HOME / ".var/app/net.lutris.Lutris/data/lutris", HOME / ".var/app/net.lutris.Lutris/data/lutris/games"
        (HOME / ".config").mkdir()
        (HOME / ".local/share/flatpak/app/net.lutris.Lutris").mkdir(parents=True)
        (data / "runtime/umu").mkdir(parents=True)
        shutil.copy(TESTS / "umu-run", data / "runtime/umu/umu-run")
    data.mkdir(parents=True, exist_ok=True)
    config.mkdir(parents=True)
    with sqlite3.connect(data / "pga.db") as database:
        database.execute("CREATE TABLE games (id INTEGER, slug TEXT, directory TEXT, configpath TEXT, installed INTEGER, lastplayed INTEGER)")
        database.execute("INSERT INTO games VALUES (2, 'other', '/x', 'other', 1, 9), (7, 'battlenet', '/x', 'battlenet-1', 1, 5)")
    (config / "other.yml").write_text("game:\n  exe: /x/Other.exe\n  prefix: /x\n")
    (config / "battlenet-1.yml").write_text(f"game:\n  exe: {PREFIX}/drive_c/Program Files (x86)/Battle.net/Battle.net Launcher.exe\n  prefix: {PREFIX}\n")
    SETTINGS.write_text(json.dumps({"auto": False, "wow": "", "addons": {name: {} for name in addons}, **settings}))


def load(github):
    os.environ.update(HOME=str(HOME), TESTS=str(TESTS), PATH=f"{TESTS}:{os.environ['PATH']}", ALLSET_LAUNCHER_API=github, ALLSET_LAUNCHER_WEB=github,
                      ALLSET_LAUNCHER_REACH=github.removeprefix("http://"))
    for name in ("XDG_DATA_HOME", "XDG_CONFIG_HOME"):
        os.environ.pop(name, None)
    module = types.ModuleType("allset_launcher")
    module.__file__ = str(PROGRAM)
    exec(compile(PROGRAM.read_text(), str(PROGRAM), "exec"), module.__dict__)
    begin = time.time()
    real = module.started
    module.time = types.SimpleNamespace(time=lambda: begin + (time.time() - begin) * SPEED, sleep=lambda s: time.sleep(s / SPEED))
    module.started = lambda pid: begin + (real(pid) - begin) * SPEED
    return module


# ---------- The situations. Each one yields what it waits for ----------

class Window:
    """What the user sees and clicks."""

    def __init__(self, app):
        self.app = app
        self.flashed = False  # the checkbox was there at any moment since the last click

    def look(self):
        self.flashed = self.flashed or self.app.auto.get_visible() and self.app.foot.get_opacity() > 0
        return True

    def head(self):
        return self.app.head.get_text()

    def text(self):
        return self.app.text.get_text()

    def buttons(self):
        return [child.get_label() for child in self.app.actions.get_children()]

    def click(self, name):
        self.app.calm = 0  # a person needs longer than this to find a new button
        self.flashed = False
        next(child for child in self.app.actions.get_children() if child.get_label() == name).clicked()

    def press(self, widget, times=1):
        """A real mouse click, through the X server."""
        x, xtst = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXtst.so.6")
        x.XOpenDisplay.restype = ctypes.c_void_p
        display, window = ctypes.c_void_p(x.XOpenDisplay(None)), self.app.window
        origin, size = window.get_window().get_origin(), widget.get_allocation()
        left, top = widget.translate_coordinates(window, size.width // 2, size.height // 2)
        xtst.XTestFakeMotionEvent(display, -1, origin.x + left, origin.y + top, 0)
        for down in (1, 0) * times:
            xtst.XTestFakeButtonEvent(display, 1, down, 0)
        x.XCloseDisplay(display)

    def addon(self, name):
        return self.app.rows[name].text.get_text()

    def wow(self):
        return subprocess.run(["pgrep", "-f", r"_forever_.Wow\.exe"], capture_output=True).returncode == 0

    def calls(self, name):
        return (HOME / f"{name}-calls").read_text().splitlines() if (HOME / f"{name}-calls").exists() else []

    def hidden(self):
        """True if the stand-in's window is minimised and not in the taskbar. Asks KWin or the X server, not AllSet Launcher."""
        if self.app.windows.bus:
            return kwin_says(self.app.windows.bus) == "true"
        ids = subprocess.run(["xprop", "-root", "_NET_CLIENT_LIST"], capture_output=True, text=True).stdout.partition("#")[2]
        windows = [subprocess.run(["xprop", "-id", number, "WM_CLASS", "WM_STATE"], capture_output=True, text=True).stdout
                   for number in ids.replace(",", " ").split()]
        return any("battle.net.exe" in window and "Iconic" in window for window in windows)


said = ["", "", 0.0]  # KWin's answer, the script that asked, and when


def kwin_says(bus):
    from gi.repository import Gio, GLib
    if time.time() < said[2] + 0.5:  # a script that is unloaded too soon never answers
        return said[0]
    if not said[2]:
        node = Gio.DBusNodeInfo.new_for_xml('<node><interface name="test.State"><method name="Say"><arg type="s" direction="in"/></method></interface></node>')

        def heard(_bus, _sender, _path, _interface, _method, values, call):
            said[0] = values.unpack()[0]
            call.return_value(None)
        bus.register_object("/Test", node.interfaces[0], heard, None, None)
    script = HOME / "ask.js"
    script.write_text('const w = workspace.windowList().find(w => String(w.resourceClass).includes("battle.net"));\n'
                      f'callDBus("{bus.get_unique_name()}", "/Test", "test.State", "Say", String(!!w && w.minimized));')

    def call(path, interface, method, values=None):
        return bus.call_sync("org.kde.KWin", path, interface, method, values, None, 0, 2000, None)
    call("/Scripting", "org.kde.kwin.Scripting", "unloadScript", GLib.Variant("(s)", (said[1],)))
    said[1:] = f"ask-{time.time()}", time.time()
    call("/Scripting", "org.kde.kwin.Scripting", "loadScript", GLib.Variant("(ss)", (str(script), said[1])))
    call("/Scripting", "org.kde.kwin.Scripting", "start")
    return said[0]


def start(w):
    """Addons first, then the button in place of the checkbox, then WoW, and the launcher closes."""
    yield lambda: w.head() == "Signing in"
    assert w.buttons() == [] and w.app.auto.get_visible(), w.buttons()
    yield "picture"
    yield lambda: w.head() == "Ready"
    assert w.addon("Questie") == "Updated" and (ADDONS / "QuestieDB/QuestieDB.toc").exists()
    assert not w.calls("umu"), "it asked for WoW before the click"
    assert w.calls("lutris") == ["lutris:rungameid/7"], w.calls("lutris")
    assert w.buttons() == ["Start WoW now"] and not w.app.auto.get_visible()
    yield "picture"
    w.click("Start WoW now")
    assert w.head() == "Starting WoW" and time.time() < w.app.calm, "a double click hits what comes next"
    yield w.wow
    assert "Battle.net.exe --exec=launch WoWF | " in w.calls("umu")[0] and w.calls("umu")[0].endswith("/battlenet /proton umu-1 runinprefix"), w.calls("umu")
    yield "closed"
    assert not w.flashed, "the checkbox flashed after the click"


def flatpak(w):
    """Lutris is there as a Flatpak only. WoW has to be started in it too, because Battle.net can't be reached from outside."""
    yield from start(w)
    battlenet, wow = w.calls("flatpak")
    assert battlenet == "run --env=LUTRIS_SKIP_INIT=1 net.lutris.Lutris lutris:rungameid/7", battlenet
    assert "/.var/app/net.lutris.Lutris/data/lutris/runtime/umu/umu-run net.lutris.Lutris /" in wow, wow


def mouse(w):
    """Clicks that were meant for what was there a moment ago don't count."""
    yield lambda: w.head() == "Ready"
    if "WAYLAND_DISPLAY" in os.environ:
        return
    yield 1
    w.app.window.present()
    w.app.calm = time.time() * 2  # as long as something has just changed
    w.press(w.app.actions.get_children()[0])
    w.press(w.app.choose)
    yield 0.5
    assert w.head() == "Ready" and w.app.pages.get_visible_child_name() == "main"
    w.app.calm = 0
    w.press(w.app.choose)
    yield lambda: w.app.pages.get_visible_child_name() == "choice"
    yield 0.5
    w.press(w.app.checks["Pawn"])
    yield lambda: w.app.apply.get_label() == "Remove 1"
    w.app.calm = time.time() * 2
    w.press(w.app.checks["Questie"])
    yield 0.5
    assert w.app.apply.get_label() == "Remove 1"
    w.app.turn("main")
    w.app.calm = 0
    yield 0.5
    w.press(w.app.actions.get_children()[0], 2)
    yield w.wow
    yield "closed"


def right_away(w):
    yield w.wow
    assert len(w.calls("umu")) == 1
    yield "closed"


def tick(w):
    """The checkbox counts for this start too, both ways."""
    yield lambda: w.head() == "Signing in"
    w.app.auto.set_active(True)
    assert w.app.start.armed
    w.app.auto.set_active(False)
    assert not w.app.start.armed
    w.app.auto.set_active(True)
    yield w.wow
    yield "closed"
    assert json.loads(SETTINGS.read_text())["auto"]


def choosing_waits(w):
    """After a look at the addon list, the automatic start waits until the user lets it go on."""
    yield lambda: w.head() == "Signing in"
    w.app.open_choice()
    w.app.pages.set_visible_child_name("main")
    yield lambda: w.text() == "WoW waits for you afterwards"
    assert w.buttons() == ["Resume auto-start"] and not w.app.auto.get_visible()
    yield "picture"
    yield lambda: w.head() == "Ready"
    yield 1.5
    assert not w.wow() and w.buttons() == ["Start WoW now"]


def resume(w):
    yield lambda: w.head() == "Signing in"
    w.app.open_choice()
    w.app.pages.set_visible_child_name("main")
    yield lambda: w.buttons() == ["Resume auto-start"]
    w.click("Resume auto-start")
    yield lambda: w.buttons() == [] and w.app.auto.get_visible()
    yield w.wow
    yield "closed"


def failed_update(w):
    yield lambda: w.head() == "1 addon isn’t updated"
    yield 1.5
    assert not w.wow(), "it started although an update failed"
    assert w.addon("Pawn") == "Not updated" and w.addon("Questie") == "Updated"
    assert w.text() == "GitHub doesn’t answer. You can start WoW anyway" and w.buttons() == ["Try again", "Start WoW now"]
    yield "picture"
    GitHub.broken = set()
    w.click("Try again")
    yield lambda: (ADDONS / "Pawn/Pawn.toc").exists()  # the window can be closed before it says so
    yield w.wow  # by itself, as the checkbox says
    yield "closed"
    assert not w.flashed, "the checkbox flashed after the click"


def gone(w):
    """An addon that its author took down doesn't keep WoW from starting."""
    yield w.wow
    assert next(a for a in w.app.addons.all if a.name == "Pawn").state == "soft"


def elsewhere(w):
    """Downloads come only from GitHub, whatever an answer says."""
    yield lambda: w.head() == "2 addons aren’t updated"
    assert w.text().startswith("GitHub sent something unexpected.") and not list(ADDONS.iterdir()), w.text()


def foreign_folder(w):
    """A download that brings the folder of another addon doesn't replace it."""
    yield lambda: w.head() == "Ready"
    assert (ADDONS / "Auctionator/mine").exists() and not (ADDONS / "Pawn").exists() and w.addon("Pawn") == "Not updated", w.addon("Pawn")
    assert (ADDONS / "Questie").exists() and not list((WOW / "Interface").glob(".allset-launcher-*"))


def slow_addons(w):
    yield lambda: w.head() == "Updating addons"
    assert not w.wow()
    yield "picture"
    yield w.wow


def password(w):
    yield lambda: w.head() == "Battle.net needs your password"
    if os.environ.get("HIDES"):
        yield lambda: not w.hidden()
        w.app.windows.hide()
        yield w.hidden
        yield lambda: "Show Battle.net" in w.buttons()
        w.click("Show Battle.net")
        yield lambda: not w.hidden()
    yield "picture"
    (HOME / "password-typed").touch()
    yield lambda: w.head() == "Ready"
    if os.environ.get("HIDES"):
        yield w.hidden


def hidden(w):
    """Battle.net's window hides, comes up on request, hides again, and stays minimised at the end."""
    yield lambda: w.head() == "Signing in"
    yield w.hidden
    yield lambda: w.head() == "Ready"
    yield w.hidden  # up to half a second later on Mint
    w.app.on_button("show")
    yield lambda: not w.hidden()
    yield 1.5
    assert not w.hidden(), "it hid the window again by itself"
    w.app.on_button("hide")
    yield w.hidden
    w.click("Start WoW now")
    yield w.wow
    yield "closed"
    assert w.hidden()


def wow_update(w):
    yield lambda: w.head() == "WoW is being updated" and w.text().endswith(" %, then WoW starts")
    assert not w.wow()
    yield "picture"
    yield w.wow


def self_update(w):
    yield lambda: w.head() == "Updating Battle.net"
    yield "picture"
    yield lambda: w.head() == "Ready"


def closed(w):
    yield lambda: w.head() == "Battle.net was closed"
    assert w.buttons() == ["Try again"]
    (HOME / "mode").write_text("")
    w.click("Try again")
    yield lambda: w.head() == "Ready"  # the checkbox isn't ticked, so WoW waits
    assert not w.wow() and w.buttons() == ["Start WoW now"]


def not_opening(w):
    yield lambda: w.head() == "Battle.net didn’t open"


def hangs(w):
    """Without a sign-in window that AllSet Launcher can see."""
    yield lambda: w.head() in ("Battle.net is taking long", "Battle.net needs your password")
    (HOME / "mode").write_text("")
    if "Restart it" in w.buttons():
        w.click("Restart it")
        yield lambda: len(w.calls("lutris")) == 2
        yield lambda: w.head() == "Ready"


def no_wow(w):
    yield lambda: w.head() == "WoW didn’t open"
    assert w.buttons() == ["Show Battle.net", "Try again"], w.buttons()
    assert len(w.calls("umu")) == 3
    yield "picture"


def offline(w):
    yield lambda: w.head() == "Can’t reach Battle.net"
    assert not w.calls("lutris")
    yield lambda: w.addon("Pawn") == "Not checked"
    yield "picture"
    serve(int(os.environ["ALLSET_LAUNCHER_REACH"].split(":")[1]))
    yield lambda: w.calls("lutris")
    yield lambda: w.addon("Questie") == w.addon("Pawn") == "Updated"  # it tries them again by itself
    yield w.wow  # and then starts, as the checkbox says
    yield "closed"


def find_wow(w):
    yield lambda: w.head() == "Where is WoW Forever?"
    assert w.buttons() == ["Choose folder…"]
    yield "picture"


def not_in_lutris(w):
    yield lambda: w.head() == "Battle.net isn’t in Lutris"
    assert w.text() == "Install it there first" and w.buttons() == ["Try again"]


def no_lutris(w):
    """It doesn't ask for WoW's folder, which wouldn't help."""
    yield lambda: w.head() == "Lutris isn’t installed"
    assert w.text() == "Install it, and Battle.net in it" and w.buttons() == ["Try again"]
    yield "picture"


def running(w):
    """A click on the icon while WoW runs opens the launcher, and nothing starts twice."""
    yield lambda: w.head() == "WoW is running"
    yield 1
    assert not w.calls("lutris")


def wow_quits(w):
    """The launcher was opened during the game and stays open. It notices the end, and starts nothing by itself."""
    yield lambda: w.head() == "WoW is running"
    assert w.addon("Questie") == "Not checked" and w.app.summary.get_text() == "2 addons, not checked"
    subprocess.run(["pkill", "-f", r"_forever_.Wow\.exe"])
    yield lambda: w.head() == "WoW was closed"
    yield 1
    assert not w.calls("lutris") and w.buttons() == ["Start again"]
    w.click("Start again")
    yield w.wow
    yield "closed"


def choose(w):
    yield lambda: w.head() == "Ready"
    mine = ADDONS / "SomethingElse"
    mine.mkdir()
    w.app.open_choice()
    yield "picture"
    checks = w.app.checks
    assert "Auctionator" not in checks and checks["Pawn"].get_active()
    checks["Pawn"].set_active(False)
    checks["Details!"].set_active(True)
    checks["MacroManager"].set_active(True)
    checks["AllSet"].set_active(True)
    checks["Mailwright"].set_active(True)
    assert w.app.apply.get_label() == "Install 4, remove 1", w.app.apply.get_label()
    w.app.apply.clicked()
    yield lambda: all(w.addon(name) == "Updated" for name in ("Details!", "MacroManager", "AllSet", "Mailwright"))
    names = sorted(path.name for path in ADDONS.iterdir())
    assert names == ["AllSet", "Details", "Details_Streamer", "MacroManager", "MacroManagerData", "Mailwright", "Questie", "QuestieDB", "SomethingElse"], names
    assert not (ADDONS / "Details/plugins/Details_Streamer").exists()
    assert not list((WOW / "Interface").glob(".allset-launcher-*"))
    assert "Pawn" not in json.loads(SETTINGS.read_text())["addons"]
    yield "picture"


def installed(w):
    """Addons that are there already are taken over, with their version. Auctionator only shows its version."""
    yield lambda: "Questie" in w.app.rows and "Pawn" in w.app.rows
    assert set(w.app.rows) == {"Questie", "Pawn", "Upgrade Scout"} and w.app.rows["Pawn"].version.get_text() == "2.14.9", w.app.rows["Pawn"].version.get_text()
    w.app.open_choice()
    yield "picture"
    assert [name for name, check in w.app.checks.items() if check.get_active()] == ["Questie", "Pawn", "Upgrade Scout"]
    assert w.app.apply.get_label() == "No changes"
    w.app.pages.set_visible_child_name("main")
    yield lambda: w.head() == "Ready"
    assert w.app.rows["Pawn"].version.get_text() == "2.14.12" and (ADDONS / "Pawn/code.lua").exists()
    assert (ADDONS / "Auctionator/Auctionator.toc").exists()
    assert w.app.rows["Upgrade Scout"].version.get_text() == "2.12.0" and (ADDONS / "UpgradeScout/code.lua").exists()
    yield "picture"
    w.app.open_choice()
    w.app.checks["Pawn"].set_active(False)
    assert w.app.apply.get_label() == "Remove 1"
    w.app.apply.clicked()
    yield lambda: "Pawn" not in w.app.rows
    assert not (ADDONS / "Pawn").exists() and (ADDONS / "Questie").exists()


def alpha(w):
    """AllSet: stable first, then alpha, a newer stable version for alpha users too, and back."""
    def pick(number, label):
        w.app.open_choice()
        assert w.app.apply.get_label() == "No changes"
        w.app.kinds["AllSet"].set_active(number)
        assert w.app.apply.get_label() == label, w.app.apply.get_label()

    def there():
        return (ADDONS / "AllSet/AllSet.toc").read_text().split("Version: ")[1].strip()
    yield lambda: w.head() == "Ready"
    assert there() == "402", there()
    pick(1, "Switch 1")
    yield "picture"
    w.app.apply.clicked()
    yield lambda: w.addon("AllSet") == "Updated" and w.app.rows["AllSet"].version.get_text() == "406-alpha"
    assert there() == "406-alpha" and json.loads(SETTINGS.read_text())["addons"]["AllSet"]["alpha"]
    GitHub.stable_again = True
    w.app.addons.update(w.app.addons.chosen())
    yield lambda: w.app.rows["AllSet"].version.get_text() == "407"
    GitHub.stable_again = False
    pick(0, "Switch 1")
    w.app.apply.clicked()
    yield lambda: w.app.rows["AllSet"].version.get_text() == "402"
    assert there() == "402"


def alpha_there(w):
    """An alpha version that is installed already stays on alpha."""
    yield lambda: w.head() == "Ready"
    assert w.app.rows["AllSet"].version.get_text() == "406-alpha"
    w.app.open_choice()
    assert w.app.kinds["AllSet"].get_active() == 1


def others(w):
    """The addons that AllSet Launcher doesn't update: by title, without parts of others, and with a sign if they are too old."""
    def lines():
        return [" ".join(part.get_text() for part in line.get_children() if hasattr(part, "get_text")) for line in w.app.rest_list.get_children()]
    yield lambda: w.app.fold2.get_visible()
    assert w.app.summary2.get_text() == "3 others, 1 out of date" and not w.app.rest.get_visible(), w.app.summary2.get_text()
    w.app.fold2.clicked()
    assert lines() == ["Auctionator 361", "ForeverMail 2.0.24", "Old One 1.0 Out of date"], lines()
    yield "picture"
    yield lambda: w.head() == "Ready"
    assert lines()[0] == "Auctionator 361" and len(lines()) == 3, lines()
    shutil.rmtree(ADDONS / "Old")
    shutil.rmtree(ADDONS / "Auctionator")
    yield lambda: w.app.summary2.get_text() == "1 other, update it yourself"
    shutil.rmtree(ADDONS / "ForeverMail")
    yield lambda: not w.app.fold2.get_visible()


def old_addon(w):
    yield lambda: w.head() == "Ready"
    yield lambda: w.addon("Questie") == "Out of date"


def power_cut(w):
    """The last update was cut off halfway: the old folder comes back, then the update runs again."""
    yield lambda: w.head() == "Ready"
    assert (ADDONS / "Questie/Questie.toc").exists() and not list((WOW / "Interface").glob(".allset-launcher-*"))


def own_copy(w):
    """A folder that is the user's own working copy is never replaced."""
    yield w.wow
    assert (ADDONS / "Pawn/.git").exists() and not (ADDONS / "Pawn/Pawn.toc").exists()


def new_version(name):
    """Installs AllSet Launcher and starts it like the menu does, while GitHub has a newer one."""
    def make(version):
        assert '\nVERSION = "dev"' in PROGRAM.read_text()
        return PROGRAM.read_text().replace('\nVERSION = "dev"', f'\nVERSION = "{version}"', 1)
    old, new = ("8", "9") if name == "new_stable" else ("8-alpha", "11-alpha")
    newer = {"crashing_version": make(new).replace("\ndef main():\n", "\ndef main():\n    sys.exit(3)\n"),
             "unreadable_version": "<html>Sorry</html>"}.get(name, make(new))
    GitHub.own = {new: newer.encode()}
    server = serve()
    address = f"http://127.0.0.1:{server.server_port}"
    env = {**os.environ, "HOME": str(HOME), "TESTS": str(TESTS), "PATH": f"{TESTS}:{os.environ['PATH']}", "ALLSET_LAUNCHER_API": address,
           "ALLSET_LAUNCHER_WEB": address, "ALLSET_LAUNCHER_REACH": address.removeprefix("http://"), "ALLSET_LAUNCHER_REPO": "own/repo"}
    desktop = HOME / "Schreibtisch"
    desktop.mkdir()
    (HOME / ".config/user-dirs.dirs").write_text('XDG_DESKTOP_DIR="$HOME/Schreibtisch"\n')
    download = HOME / "allset-launcher.py"
    download.write_text(make(old))
    subprocess.run([sys.executable, download, "--install"], env=env, check=True)
    icon = desktop / "allset-launcher.desktop"
    for size in (16, 24, 32, 48, 64, 128, 256):
        picture = (HOME / f".local/share/icons/hicolor/{size}x{size}/apps/allset-launcher.png").read_bytes()
        assert picture.startswith(b"\x89PNG") and int.from_bytes(picture[16:20], "big") == size
    largest = HOME / ".local/share/icons/hicolor/256x256/apps/allset-launcher.png"
    assert f"\nIcon={largest}\n" in icon.read_text()  # KDE doesn't find a new picture by its name
    assert os.access(icon, os.X_OK) and icon.read_text() == (HOME / ".local/share/applications/allset-launcher.desktop").read_text()
    installed = HOME / ".local/share/allset-launcher/allset-launcher"
    assert f'Exec=python3 "{installed}"' in (HOME / ".local/share/applications/allset-launcher.desktop").read_text()

    def version():
        return subprocess.run([sys.executable, installed, "--version"], env=env, capture_output=True, text=True, check=True).stdout.strip()

    def wait(condition):
        until = time.time() + 40
        while not condition():
            assert time.time() < until, f"stuck in line {condition.__code__.co_firstlineno}"
            time.sleep(0.2)
    assert version() == old
    program = subprocess.Popen([sys.executable, installed], env=env)
    if name in ("new_version", "new_stable"):
        wait(lambda: version() == new)
        wait(lambda: not installed.with_name("allset-launcher.trying").exists())  # it runs well
    elif name == "crashing_version":
        assert program.wait(40) == 3 and version() == new
        program = subprocess.Popen([sys.executable, installed], env=env)
        wait(lambda: version() == old)
        time.sleep(3)
        assert version() == old, "it took the crashing version again"
    else:
        wait(lambda: any(path.endswith("/11-alpha/allset-launcher") for path in GitHub.asked))
        time.sleep(3)
        assert version() == old
    wait(lambda: (HOME / "lutris-calls").exists())  # and starts Battle.net
    assert program.poll() is None
    print(f"ok   {name}: ok", flush=True)
    os._exit(0)


def install_script(name):
    """The one line for the terminal: the newest stable version, else the newest alpha. What is installed survives a failure."""
    server = serve()
    env = {**os.environ, "HOME": str(HOME), "ALLSET_LAUNCHER_WEB": f"http://127.0.0.1:{server.server_port}/own/repo"}
    (HOME / "Desktop").mkdir()
    installed = HOME / ".local/share/allset-launcher/allset-launcher"

    def run(*words):
        done = subprocess.run(["bash", "-s", "--", *words], input=(TESTS.parent / "install.sh").read_text(), env=env, capture_output=True, text=True)
        shown = subprocess.run([sys.executable, installed, "--version"], env=env, capture_output=True, text=True).stdout.strip()
        return done.returncode, shown, done.stdout + done.stderr
    GitHub.stable = False
    GitHub.own = {tag: PROGRAM.read_text().replace('\nVERSION = "dev"', f'\nVERSION = "{tag}"', 1).encode() for tag in ("9", "11-alpha")}
    code, version, said = run()
    assert (code, version) == (0, "11-alpha") and ("Lutris is still missing" in said) != bool(shutil.which("lutris")), said
    (HOME / "bin").mkdir()
    shutil.copy(TESTS / "flatpak", HOME / "bin")
    (HOME / ".local/share/flatpak/app/net.lutris.Lutris").mkdir(parents=True)
    env["PATH"] = f"{HOME}/bin:{env['PATH']}"
    GitHub.stable = True
    code, version, said = run()
    assert (code, version) == (0, "9") and "Lutris is still missing" not in said, said
    assert run("alpha")[:2] == (0, "11-alpha")
    GitHub.own = {"9": GitHub.own["9"][:90000]}
    for words in ((), ("alpha",)):
        code, version, said = run(*words)
        assert code and version == "11-alpha" and "went wrong" in said, said
    print(f"ok   {name}: ok", flush=True)
    os._exit(0)


AUTO = {"auto": True}
SITUATIONS = {  # the function, Battle.net's mode, settings
    "start": (start, "", {}), "flatpak": (flatpak, "", {"flatpak": True}), "no_lutris": (no_lutris, "", {}),
    "right_away": (right_away, "", AUTO), "tick": (tick, "", {}), "choosing_waits": (choosing_waits, "", AUTO), "resume": (resume, "", AUTO),
    "failed_update": (failed_update, "", AUTO), "gone": (gone, "", AUTO), "elsewhere": (elsewhere, "", {}), "foreign_folder": (foreign_folder, "", {}),
    "slow_addons": (slow_addons, "", AUTO), "password": (password, "password", {}),
    "hidden": (hidden, "", {}), "wow_update": (wow_update, "wowupdate", AUTO), "self_update": (self_update, "selfupdate", {}), "closed": (closed, "closes", {}),
    "not_opening": (not_opening, "nothing", {}), "hangs": (hangs, "hangs", {}), "no_wow": (no_wow, "nowow", AUTO), "offline": (offline, "", AUTO),
    "find_wow": (find_wow, "", {}), "not_in_lutris": (not_in_lutris, "", {}), "running": (running, "", {}), "wow_quits": (wow_quits, "", AUTO),
    "mouse": (mouse, "", {}), "choose": (choose, "", {}),
    "installed": (installed, "", {"addons": {}}), "alpha": (alpha, "", {"addons": {"AllSet": {}}}), "alpha_there": (alpha_there, "", {"addons": {}}),
    "others": (others, "", {}), "old_addon": (old_addon, "", {}), "power_cut": (power_cut, "", {}), "own_copy": (own_copy, "", AUTO),
    "new_version": (new_version, "", {}), "new_stable": (new_version, "", {}), "install_script": (install_script, "", {}),
    "crashing_version": (new_version, "", {}), "unreadable_version": (new_version, "", {}),
}


def main(name):
    play, mode, settings = SITUATIONS[name]
    prepare(mode, **settings)
    if play in (new_version, install_script):
        return play(name)
    server = serve()
    address = f"http://127.0.0.1:{server.server_port}"
    if name in ("failed_update", "gone"):
        GitHub.broken, GitHub.status = {"Pawn"}, 503 if name == "failed_update" else 404
    elif name == "elsewhere":
        GitHub.elsewhere = address.replace("127.0.0.1", "localhost")
    elif name == "foreign_folder":
        GitHub.foreign = True
        (ADDONS / "Auctionator").mkdir()
        (ADDONS / "Auctionator/mine").touch()
    elif name == "slow_addons":
        GitHub.slow = 0.6
    elif name == "offline":
        server.shutdown()
        server.server_close()
    elif name in ("find_wow", "no_lutris"):
        shutil.rmtree(WOW)
    elif name == "not_in_lutris":
        (HOME / ".local/share/lutris/pga.db").unlink()
        SETTINGS.write_text(json.dumps({"wow": str(WOW)}))
    elif name in ("running", "wow_quits"):
        subprocess.Popen(["bash", "-c", r"exec -a 'C:\_forever_\Wow.exe' sleep 60"])
        time.sleep(0.3)
    elif name == "old_addon":
        (WOW.parent / ".build.info").write_text("Version!STRING:0|Product!STRING:0|\neu|1.60.2.66000|x|\n")
    elif name == "installed":
        GitHub.slow = 0.2
        for folder, version in (("UpgradeScout", "## Version: 2.11.0\n"), ("Questie", ""), ("Pawn", "## Version: 2.14.9\n"), ("Auctionator", "## Version: v315\n")):
            (ADDONS / folder).mkdir()
            (ADDONS / folder / f"{folder}.toc").write_text(f"## Interface: 16001\n{version}")
    elif name == "others":
        for folder, title, more in (("Auctionator", "Auctionator", "Version: 361"), ("Old", "Old One", "Version: 1.0"), ("QuestieDB", "QuestieDB", "Version: 1"),
                                    ("ForeverMail", "|TInterface\\\\AddOns\\\\x:16:16|t |cFFFFFFFFForever|r|cFFFFA500Mail|r", "Version: 2.0.24"),
                                    ("ForeverMail_Part", "Part", "LoadOnDemand: 1")):
            (ADDONS / folder).mkdir()
            (ADDONS / folder / f"{folder}.toc").write_text(f"## Interface: {16000 if folder == 'Old' else 16001}\n## Title: {title}\n## {more}\n")
    elif name == "alpha_there":
        (ADDONS / "AllSet").mkdir()
        (ADDONS / "AllSet/AllSet.toc").write_text("## Interface: 16001\n## Version: 405-alpha\n")
    elif name == "power_cut":
        (WOW / "Interface/.allset-launcher-x/old/Questie").mkdir(parents=True)
        (WOW / "Interface/.allset-launcher-x/old/Questie/Questie.toc").touch()
    elif name == "own_copy":
        (ADDONS / "Pawn/.git").mkdir(parents=True)
    module = load(address)
    if name == "no_lutris":
        module.lutris = lambda: iter(())  # Bazzite has a real one

    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gio, GLib
    result, steps, pictures = [], None, [0]
    until, waiting = 0.0, None

    def finish(text):
        if not result:
            result.append(text)
            print(f"{'ok  ' if text == 'ok' else 'FAIL'} {name}: {text}", flush=True)
        os._exit(0 if result == ["ok"] else 1)

    def picture(window):
        if "WAYLAND_DISPLAY" in os.environ:  # without a screen, KWin never lets a window draw
            return
        pictures[0] += 1
        import cairo
        image = cairo.ImageSurface(cairo.FORMAT_ARGB32, window.get_allocated_width(), window.get_allocated_height())
        window.draw(cairo.Context(image))
        image.write_to_png(str(OUT / f"{name}-{pictures[0]}.png"))

    def tick():
        nonlocal steps, until, waiting
        app = Gio.Application.get_default()
        if not getattr(app, "start", None) or not app.window:
            return True
        if steps is None:
            window = Window(app)
            steps = play(window)
            GLib.timeout_add(5, window.look)
            waiting, until = lambda: True, time.time() + 50
        try:
            if isinstance(waiting, float) and time.time() < waiting:
                return True
            if callable(waiting) and not waiting():
                if time.time() > until:
                    faulthandler.dump_traceback()  # what each thread is doing, and what runs
                    subprocess.run(["ps", "-eo", "pid,stat,etimes,args"], stdout=sys.stderr)
                    finish(f"stuck at “{app.head.get_text()} / {app.text.get_text()}”, line {steps.gi_frame.f_lineno}")
                return True
            waiting = next(steps)
            if waiting == "picture":
                GLib.timeout_add(500, picture, app.window)
                waiting = time.time() + 0.7  # the window needs a moment to be drawn
            elif waiting == "closed":
                return True  # the end of the program goes on from here
            elif isinstance(waiting, (int, float)):
                waiting = time.time() + waiting
            until = time.time() + 50
        except StopIteration:
            finish("ok")
        except Exception as error:
            finish(f"{type(error).__name__}: {error}, line {error.__traceback__.tb_next.tb_lineno if error.__traceback__.tb_next else 0}")
        return True
    GLib.timeout_add(80, tick)
    threading.Timer(100, lambda: finish("it takes too long")).start()
    module.main()
    while callable(waiting) and waiting():  # it can notice WoW, and close, a moment before the test does
        waiting = next(steps, "closed")
    if waiting != "closed":
        finish("the launcher closed too early")
    try:
        next(steps)
    except StopIteration:
        finish("ok")
    except AssertionError as error:
        finish(f"after closing: {error}")


if __name__ == "__main__":
    if not os.path.exists("/.dockerenv"):
        sys.exit("Only for a container, because it could close a real Battle.net. Use tests/run.sh.")
    main(sys.argv[1])
