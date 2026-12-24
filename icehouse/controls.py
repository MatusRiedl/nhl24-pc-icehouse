"""The engine's keys: user\\input_config\\default.ini, lines of `button = key`. Only the lines for a key that the player
changes are touched; controller lines, comments and anything unknown stay as they are."""
import os
import re
import shutil

from . import config

# button in the file, its name on the page, the key it has when nothing was changed
ROWS = [("cross", "Cross", "n"), ("circle", "Circle", "b"), ("square", "Square", "v"), ("triangle", "Triangle", "c"),
        ("l1", "L1", "q"), ("r1", "R1", "u"), ("l2", "L2", "e"), ("r2", "R2", "o"), ("l3", "L3", "x"), ("r3", "R3", "m"),
        ("options", "Options", "enter"), ("touchpad_center", "Touchpad", "space"),
        ("axis_left_y_minus", "Left stick up", "w"), ("axis_right_y_minus", "Right stick up", "i"),
        ("axis_left_y_plus", "Left stick down", "s"), ("axis_right_y_plus", "Right stick down", "k"),
        ("axis_left_x_minus", "Left stick left", "a"), ("axis_right_x_minus", "Right stick left", "j"),
        ("axis_left_x_plus", "Left stick right", "d"), ("axis_right_x_plus", "Right stick right", "l"),
        ("pad_up", "D-pad up", "up"), ("pad_down", "D-pad down", "down"),
        ("pad_left", "D-pad left", "left"), ("pad_right", "D-pad right", "right")]
DEFAULTS = {name: key for name, _, key in ROWS}
KEYS = frozenset([*"abcdefghijklmnopqrstuvwxyz0123456789", *(f"f{n}" for n in range(1, 13)), *(f"kp{n}" for n in range(10)), *(
    "grave minus equals lbracket rbracket backslash semicolon apostrophe comma period slash backspace delete insert home end "
    "pgup pgdown tab capslock enter lshift rshift lctrl rctrl lalt ralt space up down left right kpperiod kpslash kpasterisk "
    "kpminus kpplus kpenter leftbutton rightbutton middlebutton sidebuttonback sidebuttonforward").split()])
STICKS = {"left": "leftjoystick", "right": "rightjoystick"}
HOTKEYS = {"f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12", "delete", "kpminus", "kpplus"}
_LINE = re.compile(r"\s*([^#=]+?)\s*=\s*([^#]*?)\s*(#.*)?$")


def _read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return f.read().splitlines()


def _pair(line):
    m = _LINE.match(line)
    return (m[1].lower(), re.sub(r"\s", "", m[2]).lower()) if m else (None, None)


def _is_key(value):
    return value != "" and all(part in KEYS or part == "escape" for part in value.split(","))


def reserved(path):
    """Keys that the engine uses for itself, from global.ini beside the file."""
    try:
        lines = _read(os.path.join(os.path.dirname(path), "global.ini"))
    except OSError:
        return HOTKEYS
    return {v for n, v in map(_pair, lines) if n and n.startswith("hotkey_") and "," not in v} | {"escape"}


def read(path):
    """{keys: {button: [key, ...]}, dead: {left, right}}, or None when the engine has no such file yet."""
    try:
        lines = _read(path)
    except OSError:
        return None
    out = {"keys": {name: [] for name in DEFAULTS}, "dead": {"left": 1, "right": 1}}
    for name, value in map(_pair, lines):
        if name in DEFAULTS and _is_key(value):
            out["keys"][name].append(value)
        elif name == "analog_deadzone":
            part = value.split(",")
            for side, device in STICKS.items():
                if part[0] == device and len(part) == 3 and part[1].isdigit():
                    out["dead"][side] = int(part[1])
    return out


def _write(path, change):
    """change(lines) -> lines. The first change keeps a copy of the file as it was."""
    lines = change(_read(path))
    keep = path + ".before-icehouse"
    if not os.path.exists(keep):
        shutil.copy2(path, keep)
    config.write_text(path, "\n".join(lines) + "\n")


def _put(lines, new):
    """The file with these buttons on these keys (None: no key). A button's first key line holds the new one, its others go."""
    out, done = [], set()
    for line in lines:
        name, value = _pair(line)
        if name in new and _is_key(value):
            if name not in done and new[name]:
                out.append(f"{name} = {new[name]}")
            done.add(name)
        else:
            out.append(line)
    return out + [f"{name} = {key}" for name, key in new.items() if key and name not in done]


def set_key(path, button, key):
    """Give a button a key. A key that another button has changes places with this button's old one."""
    if button not in DEFAULTS or key not in KEYS:
        raise ValueError("The game engine doesn't know this key.")
    if key in reserved(path):
        raise ValueError(f"The game engine uses {key.upper()} for itself. Pick another key.")
    now = read(path)["keys"]
    new = {button: key}
    old = (now[button] or [None])[0]
    for other, keys in now.items():
        if other != button and key in keys:
            left = [k for k in keys if k != key]
            new[other] = left[0] if left else old
    _write(path, lambda lines: _put(lines, new))


def reset(path):
    _write(path, lambda lines: _put(lines, dict(DEFAULTS)))


def set_dead(path, side, value):
    if side not in STICKS or isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 60:
        raise ValueError("The dead zone goes from 1 to 60.")

    def change(lines):
        out, done = [], False
        for line in lines:
            name, old = _pair(line)
            if name == "analog_deadzone" and old.split(",")[0] == STICKS[side]:
                outer = old.split(",")[2] if old.count(",") == 2 and old.split(",")[2].isdigit() else "127"
                line, done = f"analog_deadzone = {STICKS[side]}, {value}, {outer}", True
            out.append(line)
        return out if done else out + [f"analog_deadzone = {STICKS[side]}, {value}, 127"]
    _write(path, change)
