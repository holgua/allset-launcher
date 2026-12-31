#!/usr/bin/env python3
"""Stops anything private, or anything that has nothing to do with AllSet Launcher, before it becomes public.

Git runs it before every push (.githooks/pre-push), once `git config core.hooksPath .githooks` is set. tests/run.sh sets that.
    ./check.py          the commits that aren't on GitHub yet
    ./check.py --all    everything, as GitHub does it with every push, pull request and release

This file is public too, so it names nothing private. It takes such words from the machine it runs on: the names of its user, of the computer, of the
GitHub account and of other repositories beside this one. More can stand in .git/info/private-words, one on each line. Git never publishes that file.
"""
import os
import re
import socket
import subprocess
import sys

FILES = r"""allset-launcher|check\.py|icon\.py|install\.sh|release\.sh|README\.md|CONTRIBUTING\.md|CLAUDE\.md|LICENSE|\.gitignore|\.githooks/pre-push|\.claude/settings\.json
|\.github/workflows/(check|test|release)\.yml|tests/(battlenet\.py|drive\.py|flatpak|lutris|run\.sh|umu-run)""".replace("\n", "")
AUTHOR = "Claude <noreply@anthropic.com>"
HOSTS = {"github.com", "api.github.com", "raw.githubusercontent.com", "127.0.0.1"}
PRIVATE = {
    "an email address": r"(?<![\w.])[\w.+-]+@(?!v?\d)[\w-]+\.[a-z]{2,}(?<!noreply@anthropic\.com)\b",
    "a folder of someone's PC": r"/(?:var/)?home/\w+|/run/media/\w+|/mnt/\w+|/Users/\w+|C:\\Users\\\w+",
    "an address in a home network": r"\b(?:192\.168|10\.\d+|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b|\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b",
    "a key or token": r"\bgh[opsur]_\w{20,}|github_pat_\w+|\bsk-[\w-]{20,}|\bAKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|\bxox[bp]-\w+",
    "a link to a Claude session": r"claude\.ai/\S+|\b(?:session|cse|cmsg|chan)_\w{10,}",
}
HARMLESS = {"user", "root", "home", "claude", "runner", "admin", "localhost", "allset", "launcher", "allset-launcher", "wow-forever-addon-allset",
            "bazzite", "mint", "linux"}


def git(*words):
    return subprocess.run(["git", *words], capture_output=True, check=True).stdout.decode(errors="replace")


def private_words():
    """The names that this machine knows."""
    top = git("rev-parse", "--show-toplevel").strip()
    found = [os.environ.get("USER", ""), os.path.basename(os.path.expanduser("~")), socket.gethostname().split(".")[0]]
    for command in (["git", "config", "user.name"], ["git", "config", "user.email"], ["gh", "api", "user", "--jq", '.name // "", .email // ""']):
        try:
            found += re.split(r"[\s@]+", subprocess.run(command, capture_output=True, text=True, timeout=10).stdout)
        except (OSError, subprocess.TimeoutExpired):
            pass
    beside = os.path.dirname(top)
    found += [name for name in os.listdir(beside) if name != os.path.basename(top) and os.path.isdir(os.path.join(beside, name, ".git"))]
    extra = os.path.join(git("rev-parse", "--absolute-git-dir").strip(), "info/private-words")
    if os.path.exists(extra):
        with open(extra) as file:
            found += file.read().split("\n")
    found += [word.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss") for word in found]
    return {word.strip().lower() for word in found if len(word.strip()) > 3} - HARMLESS - {"noreply", "anthropic.com", "gmail.com"}


def problems(text, words):
    text = re.sub(r"^[A-Za-z0-9+/=]{40,76}(\"\"\",?)?$", "", text, flags=re.M)  # the icon
    for what, pattern in PRIVATE.items():
        for match in re.finditer(pattern, text):
            yield f"{what}: {match[0]}"
    for host in re.findall(r"https?://([\w.-]+)", text):
        if host not in HOSTS:
            yield f"a link that leads elsewhere: {host}"
    for word in words:
        if re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", text, re.I):
            yield f"a private name: {word}"


def main():
    everything = "--all" in sys.argv
    refs = [line.split() for line in sys.stdin] if "--push" in sys.argv else []  # git says what it is about to push
    ends = [ref[1] for ref in refs if set(ref[1]) != {"0"}] if refs else ["HEAD"]
    words, bad = private_words(), []
    for ref in refs:
        if not re.fullmatch(r"refs/heads/(main|claude/[\w-]+)", ref[2]):
            bad.append(f"{ref[2]}: only main and claude/… are pushed. Releases make their own tags.")
        bad += [f"The branch’s name: {problem}" for problem in problems(ref[2], words)]
    commits = git("rev-list", *ends, *([] if everything else ["--not", "--remotes=origin"])).split() if ends else []
    for commit in commits:
        short, message = commit[:7], git("log", "-1", "--format=%B", commit)
        bad += [f"{short}, its message: {problem}" for problem in problems(message, words)]
        if not everything:  # other people may put their own names into their own pull requests
            bad += [f"{short}: made by {who}, not by {AUTHOR}" for who in set(git("log", "-1", "--format=%an <%ae>%n%cn <%ce>", commit).strip().split("\n")) - {AUTHOR}]
        for line in git("diff-tree", "-r", "--root", "--no-commit-id", "--diff-filter=d", "-m", commit).splitlines():
            blob, path = line.split()[3], line.split("\t")[1]
            if not re.fullmatch(FILES, path):
                bad.append(f"{short}, {path}: not a file of AllSet Launcher. If it is one, add it to FILES in check.py.")
            bad += [f"{short}, {path}: {problem}" for problem in problems(git("cat-file", "blob", blob), words)]
    if bad:
        print("Stopped, so that nothing private or unrelated becomes public:", *dict.fromkeys(bad), sep="\n  ", file=sys.stderr)
        sys.exit(1)
    print(f"{len(commits)} commits checked, nothing private in them")


if __name__ == "__main__":
    main()
