"""Install or remove an isolated FluidVoice style on a signed-in Mac."""

from pathlib import Path
import copy
import hashlib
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
    kind="keyboard", keyCode=14, modifierFlagsRawValue=(1 << 18) | (1 << 19) | (1 << 20)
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


def encode(p):
    return {
        k: json.dumps(v, separators=(",", ":")).encode() if k in BINARY else v
        for k, v in p.items()
    }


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
        and not json.loads(p.get("AppPromptBindings", b"[]")),
        "existing app rules need review",
    )
    require(
        not any(x.get("apiKey") for x in p.get("SavedProviders", [])),
        "legacy provider settings",
    )
    for k, v in p.items():
        if "Shortcut" in k and isinstance(v, bytes):
            data = json.loads(v)
            for item in data if isinstance(data, list) else [data]:
                if isinstance(item, dict):
                    require(not conflict(item), "shortcut used")


def conflict(s):
    return (
        s
        and s.get("keyCode") == 14
        and s.get("modifierFlagsRawValue", 0) & 0x1E0000
        == SHORTCUT["modifierFlagsRawValue"]
    )


def added(before, now):
    p = decode(before)
    check(p)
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
        require(key not in d, "existing setting for " + attr)
        d[key] = val
    return encode(p)


def removed(current, before):
    p = decode(current)
    for k, entry in [("SavedProviders", P), ("DictationPromptProfiles", ID)]:
        p[k] = [x for x in p.get(k, []) if x["id"] != entry]
    p["AISettingsAddedProviderIDs"] = [
        x for x in p.get("AISettingsAddedProviderIDs", []) if x != P
    ]
    for key, entry in [
        ("DictationPromptConfigurations", CFG),
        ("AvailableModelsByProvider", K),
        ("SelectedModelByProvider", K),
        ("VerifiedProviderFingerprints", K),
        ("ProviderModelVerificationsV1", identity()),
    ]:
        p.setdefault(key, {}).pop(entry, None)
    for k in list(p):
        if k not in before and p[k] in ([], {}):
            p.pop(k)
    if p.get("PromptModeSelectedPromptID") == ID:
        for k in ("PromptModeSelectedPromptID", "SecondaryDictationPromptOff"):
            if k in before:
                p[k] = before[k]
            else:
                p.pop(k, None)
    require(p.get("SelectedDictationPromptID") != ID, "reassign main shortcut first")
    return encode(p)


def validate(snapshot, before):
    p = decode(snapshot)
    check(p)
    c = p["DictationPromptConfigurations"][CFG]
    require(
        c == dict(shortcut=SHORTCUT, providerID=P, modelName=bridge.NAME),
        "wrong hotkey route",
    )
    require(
        any(
            x["id"] == ID
            and x["mode"] == "dictate"
            and x["prompt"] == bridge.BRIEF
            and not x["includeContext"]
            for x in p["DictationPromptProfiles"]
        ),
        "wrong prompt",
    )
    require(
        any(
            x["id"] == P
            and x["baseURL"] == bridge.BASE
            and x["models"] == [bridge.NAME]
            for x in p["SavedProviders"]
        ),
        "wrong provider",
    )
    require(
        p["VerifiedProviderFingerprints"][K] == fingerprint()
        and identity() in p["ProviderModelVerificationsV1"],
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
        "Verified Engineering Ctrl+Option+Command+E, Fluid-1 primary, auto-send off, mode",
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


def backup(folder, data):
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    (folder / "before.plist").write_bytes(plistlib.dumps(data))
    print("Scoped backup", folder, flush=True)


def launch():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=False)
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
        try:
            with socket.create_connection((bridge.HOST, bridge.PORT), timeout=0.2):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("launch failed")


def archive():
    info = plistlib.loads(AGENT.read_bytes())
    require(
        info["Label"] == LABEL
        and info["ProgramArguments"][-1] == str(ROOT / "bridge.py"),
        "unknown service",
    )
    dest = BACKUPS / time.strftime("removed-%Y%m%d-%H%M%S")
    dest.mkdir(parents=True, mode=0o700)
    run("/bin/launchctl", "bootout", DOMAIN + "/" + LABEL)
    shutil.move(AGENT, dest / AGENT.name)
    shutil.move(ROOT, dest / "runtime")


def existing():
    folder = Path((ROOT / "backup").read_text())
    require(folder.parent == BACKUPS, "unknown backup")
    return plistlib.loads((folder / "before.plist").read_bytes())


def main(action):
    global CTL
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as td:
        CTL = Path(td) / "appctl"
        run("/usr/bin/xcrun", "swiftc", str(SRC / "app.swift"), "-o", str(CTL))
        app = plistlib.loads((APP / "Contents/Info.plist").read_bytes())
        require(
            app["CFBundleIdentifier"] == "com.FluidApp.app"
            and app["CFBundleShortVersionString"] == "1.6.14",
            "review FluidVoice version",
        )
        if action == "check":
            validate(read(), existing())
            smoke.connection()
            return
        if action == "remove":
            before = existing()
            restart = closed()
            try:
                live = read()
                restore = removed(live, before)
                backup(BACKUPS / time.strftime("undo-%Y%m%d-%H%M%S"), live)
                write(live, restore)
            finally:
                if restart:
                    reopen()
            archive()
            return
        require(
            action in ("plan", "install"), "expected plan, install, check or remove"
        )
        require(not ROOT.exists() and not AGENT.exists(), "installation exists")
        with socket.socket() as s:
            s.bind((bridge.HOST, bridge.PORT))
        run(CTL, "check")
        original = read()
        draft = added(original, time.time())
        validate(draft, original)
        require(
            decode(removed(draft, original)) == decode(original), "rollback mismatch"
        )
        if action == "plan":
            return
        folder = BACKUPS / time.strftime("%Y%m%d-%H%M%S")
        backup(folder, original)
        launch()
        (ROOT / "backup").write_text(str(folder))
        try:
            smoke.connection()
            restart = closed()
        except Exception:
            archive()
            raise
        try:
            current = read()
            require(
                decode(current) == decode(original), "settings changed while closing"
            )
            write(current, added(current, time.time()))
            validate(read(), original)
        except Exception:
            live = read()
            if live != original and ID in str(live.get("DictationPromptProfiles", b"")):
                write(live, removed(live, original))
            archive()
            raise
        finally:
            if restart:
                reopen()
        validate(read(), original)


if __name__ == "__main__":
    main(sys.argv[1])
