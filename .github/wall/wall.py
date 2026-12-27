"""The brick wall in the profile README.

A visitor clicks a brick, which opens a pre-filled issue titled "break|12".
This script reads those issues, removes the bricks, redraws the wall in
README.md, then replies and closes the issues.

Issue titles are written by strangers: they are only ever compared with the
patterns below, and never reach a shell.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
STATE = HERE / "state.json"
REPLIES = HERE / "replies.json"  # not committed
README = HERE.parent.parent / "README.md"
REPO = "StarDeep18/StarDeep18"
COLS, ROWS = 10, 4
COLOURS = ["blue", "red", "yellow", "teal", "purple"]
BREAK = re.compile(r"break\|([1-9][0-9]?)")
REBUILD = re.compile(r"rebuild\|wall")
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})")


def draw(state):
    down = set(state["down"])
    full = len(down) == COLS * ROWS
    new = f"https://github.com/{REPO}/issues/new"
    rows = []
    for r in range(ROWS):
        row = ""
        for c in range(COLS):
            n = r * COLS + c + 1
            if full:
                href = f"{new}?title=rebuild%7Cwall&body=Press+the+green+button+and+the+wall+goes+back+up."
                src, alt = f"{n:02d}", "Rebuild the wall"
            elif n in down:
                href, src, alt = "#break", f"{n:02d}", "Broken"
            else:
                href = f"{new}?title=break%7C{n}&body=Press+the+green+button+and+brick+{n}+is+gone."
                src, alt = COLOURS[(c + r * 2) % 5], f"Break brick {n}"
            row += f'<a href="{href}"><img src="assets/wall/{src}.svg" alt="{alt}" width="9.7%" align="top"></a>'
        rows.append(row)
    left = COLS * ROWS - len(down)
    last = f'Last hit by <a href="https://github.com/{state["last"]}">{state["last"]}</a>.' if state["last"] else "" if down else "Nobody has hit it yet."
    note = "The wall is down. Click it to build the next one." if full else f"{left} of {COLS * ROWS} bricks standing. {last}"
    wall = '<p align="center">' + "<br>".join(rows) + "</p>\n"
    text = README.read_text(encoding="utf-8")
    text, hits = re.subn(r"(<!-- wall -->\n).*?(<!-- /wall -->)", lambda m: f'{m[1]}{wall}\n<p align="center">{note}</p>\n{m[2]}', text, flags=re.S)
    if hits != 1:
        sys.exit("README.md has lost its wall markers")
    README.write_text(text, encoding="utf-8")


def play(state, title, login):
    """Apply one move and return the reply for its issue, or None if it isn't a move."""
    title = title.strip()
    down = state["down"]
    if REBUILD.fullmatch(title):
        if len(down) < COLS * ROWS:
            return "There are still bricks standing. Break those first!"
        state.update(down=[], last=None, wall=state["wall"] + 1)
        return f"Wall {state['wall']} is up. Thanks for the rebuild!"
    move = BREAK.fullmatch(title)
    if not move or int(move[1]) > COLS * ROWS:
        return None
    n = int(move[1])
    if n in down:
        return f"Someone got to brick {n} before you. Pick another one!"
    down.append(n)
    down.sort()
    state["last"] = login if LOGIN.fullmatch(login) else None
    left = COLS * ROWS - len(down)
    return f"Brick {n} is down, {left} to go." if left else "That was the last brick. The whole wall is down!"


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def main():
    step = sys.argv[1]
    state = json.loads(STATE.read_text())
    if step == "draw":
        draw(state)
    elif step == "play":
        issues = json.loads(gh("issue", "list", "-R", REPO, "--state", "open", "--limit", "100", "--json", "number,title,author"))
        replies = {}
        for issue in sorted(issues, key=lambda i: i["number"]):
            reply = play(state, issue["title"], issue["author"]["login"])
            if reply:
                replies[issue["number"]] = reply
        STATE.write_text(json.dumps(state) + "\n")
        REPLIES.write_text(json.dumps(replies))
        draw(state)
    elif step == "reply":
        for number, reply in json.loads(REPLIES.read_text()).items():
            gh("issue", "close", str(int(number)), "-R", REPO, "--comment", f"{reply}\n\nSee it at https://github.com/StarDeep18")


if __name__ == "__main__":
    main()
