"""Install or remove an isolated FluidVoice style on a signed-in Mac."""

from contextlib import closing
from pathlib import Path
import copy
import hashlib
import re
import http.client
import json
import os
import plistlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import bridge
from editor import PROFILE
import smoke

HOME = Path.home()
SRC = Path(__file__).resolve().parent
LABEL = "com.zerosum.fluid-engineering"
DOMAIN = f"gui/{os.getuid()}"
AGENT = HOME / "Library/LaunchAgents" / f"{LABEL}.plist"
ROOT = HOME / "Library/Application Support/ZeroSum/FluidEngineering"
BACKUPS = HOME / "Backups/fluidvoice/engineering"
APP = Path("/Applications/FluidVoice.app")
BINARY = (
    "SavedProviders",
    "VerifiedProviderFingerprints",
    "DictationPromptProfiles",
    "DictationPromptConfigurations",
)
ID = bridge.PROFILE_ID
P = bridge.PROVIDER
K = "custom:" + P
CFG = "profile:" + ID
SHORTCUT = dict(
    kind="keyboard", keyCode=58, modifierFlagsRawValue=0, modifierKeyCodes=[58]
)
CODE = ("bridge.py", "editor.py", "smoke.py")
CTL = None


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def run(*args):
    subprocess.run(args, check=True)


def read():
    return plistlib.loads(subprocess.check_output([CTL, "read"]))


def decode(prefs):
    p = copy.deepcopy(prefs)
    for k in BINARY:
        if k in p:
            p[k] = json.loads(p[k])
    return p


def encode(p, raw=None):
    """JSON-encode BINARY keys; keep the app's own bytes for values that did not change."""
    out = {}
    for k, v in p.items():
        if k not in BINARY:
            out[k] = v
        elif raw and isinstance(raw.get(k), bytes) and json.loads(raw[k]) == v:
            out[k] = raw[k]
        else:
            out[k] = json.dumps(v, separators=(",", ":")).encode()
    return out


def loaded(value, default):
    if value is None:
        return default
    return json.loads(value) if isinstance(value, (bytes, str)) else value


def mentions(value, token):
    if isinstance(value, bytes):
        value = value.decode("utf-8", "replace")
    return token in (value if isinstance(value, str) else repr(value))


def references(prefs):
    return any(mentions(v, ID) or mentions(v, P) for v in prefs.values())


def fingerprint():
    return hashlib.sha256((bridge.BASE + "|").encode()).hexdigest()


def identity():
    values = json.dumps(
        [P, bridge.BASE, "", bridge.NAME], separators=(",", ":")
    ).replace("/", "\\/")
    return hashlib.sha256(values.encode()).hexdigest()


def check(p):
    require(
        p.get("SelectedDictationPromptID") == "__FLUID_1__"
        and not p.get("DictationPromptOff"),
        "unexpected default",
    )
    require(
        not p.get("SpokenSendEnabled") and not p.get("PromptModeShortcutEnabled"),
        "check existing send or alternate shortcut",
    )
    require(
        p.get("DictationPromptRoutingScope", "allApps") == "allApps"
        and not loaded(p.get("AppPromptBindings"), []),
        "existing app rules need review",
    )
    require(
        not any(x.get("apiKey") for x in p.get("SavedProviders", [])),
        "legacy provider settings",
    )
    for k, v in p.items():
        # Native dictionaries and arrays are checked too; flags and key codes are skipped.
        if "Shortcut" in k and not isinstance(v, (bool, int, float)):
            data = loaded(v, [])
            for item in data if isinstance(data, list) else [data]:
                if isinstance(item, dict):
                    require(not conflict(item), "shortcut used")


def conflict(s):
    """A modifier-only binding can overlap another modifier-only press."""
    if not s or s.get("kind", "keyboard") != "keyboard":
        return False
    return s.get("keyCode") == SHORTCUT["keyCode"] or SHORTCUT["keyCode"] in (
        s.get("modifierKeyCodes") or []
    )


def added(before, now):
    p = decode(before)
    check(p)
    require(not references(before), "settings already reference this style")
    ids = p.get("AISettingsAddedProviderIDs", [])
    require(
        isinstance(ids, list) and all(isinstance(x, str) for x in ids),
        "unexpected AISettingsAddedProviderIDs",
    )
    require(
        not any(
            x["id"] == P or x["baseURL"] == bridge.BASE
            for x in p.get("SavedProviders", [])
        ),
        "provider exists",
    )
    require(
        not any(
            x["id"] == ID or x["name"] == PROFILE
            for x in p.get("DictationPromptProfiles", [])
        ),
        "style exists",
    )
    require(
        not any(
            conflict(x.get("shortcut"))
            for x in p.get("DictationPromptConfigurations", {}).values()
        ),
        "style shortcut conflict",
    )
    p.setdefault("SavedProviders", []).append(
        dict(
            id=P,
            name="Engineering on this Mac",
            baseURL=bridge.BASE,
            apiKey="",
            models=[bridge.NAME],
        )
    )
    p.setdefault("DictationPromptProfiles", []).append(
        dict(
            id=ID,
            name=PROFILE,
            prompt=bridge.BRIEF,
            mode="dictate",
            includeContext=False,
            usesExplicitDictationPrompt=True,
            usesLegacyEmptyPromptFallback=False,
            legacyEmptyShortcutUsesBasePrompt=False,
            createdAt=now - 978307200,
            updatedAt=now - 978307200,
        )
    )
    a = p.setdefault("AISettingsAddedProviderIDs", [])
    require(P not in a, "provider already added")
    a.append(P)
    for attr, key, val in [
        (
            "DictationPromptConfigurations",
            CFG,
            dict(shortcut=SHORTCUT, providerID=P, modelName=bridge.NAME),
        ),
        ("AvailableModelsByProvider", K, [bridge.NAME]),
        ("SelectedModelByProvider", K, bridge.NAME),
        ("VerifiedProviderFingerprints", K, fingerprint()),
        ("ProviderModelVerificationsV1", identity(), now),
    ]:
        d = p.setdefault(attr, {})
        require(isinstance(d, dict) and key not in d, "existing setting for " + attr)
        d[key] = val
    return encode(p, before)


def removed(current, before):
    """Remove only this style's entries; prune only containers it emptied."""
    p = decode(current)
    touched = []
    for k, entry in [("SavedProviders", P), ("DictationPromptProfiles", ID)]:
        if isinstance(p.get(k), list):
            p[k] = [
                x for x in p[k] if not (isinstance(x, dict) and x.get("id") == entry)
            ]
            touched.append(k)
    if isinstance(p.get("AISettingsAddedProviderIDs"), list):
        p["AISettingsAddedProviderIDs"] = [
            x for x in p["AISettingsAddedProviderIDs"] if x != P
        ]
        touched.append("AISettingsAddedProviderIDs")
    for key, entry in [
        ("DictationPromptConfigurations", CFG),
        ("AvailableModelsByProvider", K),
        ("SelectedModelByProvider", K),
        ("VerifiedProviderFingerprints", K),
        ("ProviderModelVerificationsV1", identity()),
    ]:
        if isinstance(p.get(key), dict) and entry in p[key]:
            p[key].pop(entry)
            touched.append(key)
    for k in touched:
        if k not in before and p[k] in ([], {}):
            p.pop(k)
    if p.get("PromptModeSelectedPromptID") == ID:
        for k in ("PromptModeSelectedPromptID", "SecondaryDictationPromptOff"):
            if k in before:
                p[k] = before[k]
            else:
                p.pop(k, None)
    require(p.get("SelectedDictationPromptID") != ID, "reassign main shortcut first")
    require(not references(p), "other settings still use this style")
    return encode(p, current)


def validate(snapshot, before):
    p = decode(snapshot)
    check(p)
    # The app may add fields of its own; ours must be present and unchanged.
    c = p.get("DictationPromptConfigurations", {}).get(CFG) or {}
    route = dict(shortcut=SHORTCUT, providerID=P, modelName=bridge.NAME)
    require(all(c.get(k) == v for k, v in route.items()), "wrong hotkey route")
    require(
        any(
            x.get("id") == ID
            and x.get("mode") == "dictate"
            and x.get("prompt") == bridge.BRIEF
            and x.get("includeContext") is False
            for x in p.get("DictationPromptProfiles", [])
        ),
        "wrong prompt",
    )
    require(
        any(
            x.get("id") == P
            and x.get("baseURL") == bridge.BASE
            and x.get("models") == [bridge.NAME]
            for x in p.get("SavedProviders", [])
        ),
        "wrong provider",
    )
    require(
        p.get("VerifiedProviderFingerprints", {}).get(K) == fingerprint()
        and identity() in p.get("ProviderModelVerificationsV1", {}),
        "verification differs",
    )
    for k in (
        "HotkeyMode",
        "PressAndHoldMode",
        "PrimaryDictationShortcuts",
        "HotkeyShortcutKey",
        "SelectedDictationPromptID",
        "DictationPromptOff",
        "AutoSendDictationShortcuts",
    ):
        require(snapshot.get(k) == before.get(k), "changed " + k)
    print(
        "Verified Engineering Left Option, Fluid-1 primary, auto-send off, mode",
        p.get("HotkeyMode", "hold" if p.get("PressAndHoldMode") else "toggle"),
    )


def write(before, after):
    subprocess.run(
        [CTL, "write"],
        input=plistlib.dumps(dict(before=before, after=after)),
        check=True,
    )


def closed():
    state = subprocess.check_output([CTL, "close"], text=True).strip()
    return state == "closed cleanly"


def reopen():
    run("/usr/bin/open", "-gj", str(APP))
    time.sleep(4)


def fresh(prefix):
    stamp = prefix + time.strftime("%Y%m%d-%H%M%S")
    for n in range(100):
        folder = BACKUPS / (stamp + (f"-{n}" if n else ""))
        if not folder.exists():
            return folder
    raise RuntimeError("no free backup folder")


def backup(prefix, data):
    folder = fresh(prefix)
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    (folder / "before.plist").write_bytes(plistlib.dumps(data))
    print("Scoped backup", folder, flush=True)
    return folder


def scrubbed(snapshot):
    p = decode(snapshot)
    for x in p.get("SavedProviders", []):
        if isinstance(x, dict) and x.get("apiKey"):
            x["apiKey"] = ""
    return encode(p, snapshot)


def owns_socket():
    job = subprocess.run(
        ["/bin/launchctl", "print", DOMAIN + "/" + LABEL],
        capture_output=True,
        text=True,
        timeout=3,
    )
    pid = re.search(r"^\s*pid = (\d+)$", job.stdout, flags=re.M)
    if job.returncode or not pid:
        return False
    listener = subprocess.run(
        [
            "/usr/sbin/lsof",
            "-nP",
            "-a",
            "-p",
            pid[1],
            f"-iTCP:{bridge.PORT}",
            "-sTCP:LISTEN",
            "-Fn",
        ],
        capture_output=True,
        text=True,
        timeout=3,
    )
    return listener.returncode == 0 and [
        x for x in listener.stdout.splitlines() if x.startswith("n")
    ] == [f"n{bridge.HOST}:{bridge.PORT}"]


def served():
    """The bridge answers on the fixed loopback URL with exactly our model."""
    try:
        with closing(
            http.client.HTTPConnection(bridge.HOST, bridge.PORT, timeout=2)
        ) as c:
            c.request("GET", "/v1/models")
            r = c.getresponse()
            data = json.loads(r.read(65536)) if r.status == 200 else {}
        return [x.get("id") for x in data.get("data", [])] == [
            bridge.NAME
        ] and owns_socket()
    except (OSError, http.client.HTTPException, ValueError, AttributeError):
        return False


def launch(folder):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((bridge.HOST, bridge.PORT))
        s.listen(1)
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=False)
    # The pointer comes first so remove can always find the backup.
    (ROOT / "backup").write_text(str(folder))
    for f in CODE:
        shutil.copyfile(SRC / f, ROOT / f)
    job = dict(
        Label=LABEL,
        ProgramArguments=[sys.executable, "-B", "-s", "-E", str(ROOT / "bridge.py")],
        KeepAlive=True,
        RunAtLoad=True,
        ProcessType="Interactive",
        StandardOutPath="/dev/null",
        StandardErrorPath="/dev/null",
    )
    with AGENT.open("xb") as fp:
        plistlib.dump(job, fp)
    run("/bin/launchctl", "bootstrap", DOMAIN, str(AGENT))
    for _ in range(60):
        if served():
            return
        time.sleep(0.1)
    raise RuntimeError("launch failed")


def loaded_job():
    return (
        subprocess.run(
            ["/bin/launchctl", "print", DOMAIN + "/" + LABEL],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode
        == 0
    )


def archive():
    """Stop and move aside whatever this tool installed. Safe to repeat."""
    if AGENT.exists():
        info = plistlib.loads(AGENT.read_bytes())
        require(
            info.get("Label") == LABEL
            and info.get("ProgramArguments", [""])[-1] == str(ROOT / "bridge.py"),
            "unknown service",
        )
    if not (AGENT.exists() or ROOT.exists() or loaded_job()):
        return
    subprocess.run(
        ["/bin/launchctl", "bootout", DOMAIN + "/" + LABEL],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(50):
        if not loaded_job():
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("service still loaded")
    dest = fresh("removed-")
    dest.mkdir(parents=True, mode=0o700)
    if AGENT.exists():
        shutil.move(AGENT, dest / AGENT.name)
    if ROOT.exists():
        shutil.move(ROOT, dest / "runtime")


def revert(before):
    """Remove this style from the live settings; write only when something changes."""
    live = read()
    restore = removed(live, before)
    if decode(restore) != decode(live):
        write(live, restore)


def uninstall_style(before):
    restart = closed()
    try:
        backup("undo-", scrubbed(read()))
        revert(before)
        archive()
    finally:
        if restart:
            reopen()


def install_style(original):
    folder = backup("", original)
    try:
        launch(folder)
        smoke.connection()
        restart = closed()
    except BaseException:
        archive()
        raise
    try:
        current = read()
        require(decode(current) == decode(original), "settings changed while closing")
        write(current, added(current, time.time()))
        validate(read(), original)
    except BaseException:
        try:
            revert(original)
        except BaseException:
            # Keep the runtime and its backup pointer so remove can finish later.
            print("Restore failed; run remove after review", file=sys.stderr)
            raise
        archive()
        raise
    finally:
        if restart:
            reopen()
    try:
        validate(read(), original)
    except BaseException:
        uninstall_style(original)
        raise


def existing():
    folder = Path((ROOT / "backup").read_text())
    require(folder.parent == BACKUPS, "unknown backup")
    return plistlib.loads((folder / "before.plist").read_bytes())


def main(action):
    global CTL
    require(
        action in ("plan", "install", "check", "remove"),
        "expected plan, install, check or remove",
    )
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as td:
        CTL = Path(td) / "appctl"
        run("/usr/bin/xcrun", "swiftc", str(SRC / "app.swift"), "-o", str(CTL))
        app = plistlib.loads((APP / "Contents/Info.plist").read_bytes())
        require(app.get("CFBundleIdentifier") == "com.FluidApp.app", "unexpected app")
        # Removal must still work after a FluidVoice update.
        require(
            action == "remove" or app.get("CFBundleShortVersionString") == "1.6.14",
            "review FluidVoice version",
        )
        if action == "check":
            validate(read(), existing())
            require(served(), "bridge not serving")
            smoke.connection()
            return
        if action == "remove":
            if (ROOT / "backup").exists():
                uninstall_style(existing())
            else:
                require(not references(read()), "settings use this style; no backup")
                archive()
            return
        require(
            not ROOT.exists() and not AGENT.exists() and not loaded_job(),
            "installation exists",
        )
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((bridge.HOST, bridge.PORT))
            s.listen(1)
        run(CTL, "check")
        original = read()
        draft = added(original, time.time())
        validate(draft, original)
        require(
            decode(removed(draft, original)) == decode(original), "rollback mismatch"
        )
        if action == "plan":
            return
        install_style(original)


if __name__ == "__main__":
    main(sys.argv[1])
