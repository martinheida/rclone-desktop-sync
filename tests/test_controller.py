#!/usr/bin/env python3
"""Isolated controller tests. No real rclone, HiDrive, systemd or GUI calls."""
import os, pathlib, subprocess, tempfile, shutil, fcntl, json, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "src/cloud-sync.sh"
CONFIG_HELPER = ROOT / "src/config.py"
RCLONE = r'''#!/bin/bash
if [[ "$1 $2" == "bisync --help" ]]; then
    if [[ "$SCENARIO" == old ]]; then echo "--check-access --force"; else
        echo "--backup-dir1 --backup-dir2 --workdir --check-access --resync --force"
    fi
    exit 0
fi
echo "$*" >> "$CALLS"
if [[ "$1" == lsjson ]]; then
    if [[ "$SCENARIO" == listing_error ]]; then exit 1; fi
    if [[ "$SCENARIO" == init ]]; then echo '[{"Path":"RCLONE_TEST","Size":0}]'; exit 0; fi
    if [[ "$SCENARIO" == init_populated ]]; then echo '[{"Path":"RCLONE_TEST","Size":0},{"Path":"data.txt","Size":1}]'; exit 0; fi
    if [[ -f "$CHANGED" ]]; then echo '[{"Path":"a","Size":2,"ModTime":"x"}]'; else echo '[{"Path":"a","Size":1,"ModTime":"x"}]'; fi
    exit 0
fi
case " $* " in
    *" --dry-run "*) [[ "$SCENARIO" != preview_error ]] || exit 1; echo "Path1: 9 changes: 0 new, 0 modified, 9 deleted"; echo "NOTICE: - Path1 File was deleted - a.txt"; echo "Bisync successful"; exit 0 ;;
esac
case "$SCENARIO" in
    normal|init) echo "Bisync successful"; exit 0 ;;
    mass|listing_error|preview_error)
        case " $* " in
            *" --max-delete 100 "*|*" --force "*) echo "Bisync successful"; exit 0 ;;
        esac
        echo "ERROR : Safety abort: too many deletes (>10%, 9 of 20) on Path1. Run with --force if desired."
        exit 1 ;;
    network) echo "network is unreachable"; exit 1 ;;
    critical) echo "Bisync critical error: cannot find prior Path1 or Path2 listings"; echo "Bisync aborted. Must run --resync to recover."; exit 1 ;;
esac
exit 9
'''
ZENITY = r'''#!/bin/bash
if [[ "$1" == --file-selection ]]; then
    echo file >> "$FILES"
    [[ "$ANSWER" != save_cancel ]] || exit 1
    printf '%s\n' "$DEST"
    if [[ "$ANSWER" == save_changed ]]; then touch "$CHANGED"; fi
    exit 0
fi
echo dialog >> "$DIALOGS"
if [[ "$ANSWER" == timeout ]]; then exit 5; fi
if [[ "$ANSWER" == unexpected ]]; then echo "unexpected output"; exit 0; fi
if [[ "$ANSWER" == save_* && ! -f "$FILES" ]]; then
    printf '%s\n' 'Save change list...'
    # Zenity can return nonzero for an extra button.
    exit 1
fi
if [[ "$ANSWER" == changed ]]; then touch "$CHANGED"; exit 0; fi
[[ "$ANSWER" == yes || "$ANSWER" == save_yes || "$ANSWER" == save_changed ]]
'''
NOTIFY = r'''#!/bin/bash
echo notification >> "$NOTICES"
exit 0
'''

with tempfile.TemporaryDirectory() as t:
    temp = pathlib.Path(t)
    home, bin = temp / "home", temp / "bin"
    home.mkdir(); bin.mkdir(); (home/"cloud").mkdir()
    config_dir = home/".config/rclone-desktop-sync"
    config_dir.mkdir(parents=True)
    config_path = config_dir/"config.json"
    valid_config = {"local":"~/cloud", "remote":"mock:Cloud", "local_backup":"~/.local/share/cloud-backup", "remote_backup":"mock:Backup"}
    config_path.write_text(json.dumps(valid_config))
    for name, body in (("rclone", RCLONE), ("zenity", ZENITY), ("notify-send", NOTIFY)):
        path = bin / name
        path.write_text(body); path.chmod(0o700)
    for name in ("cloud-sync-init", "cloud-sync", "cloud-force", "cloud-preview", "cloud-review"):
        (bin / name).symlink_to(SCRIPT)
    env = dict({k:v for k,v in os.environ.items() if not k.startswith("RCLONE_")}, HOME=str(home), PATH=f"{bin}:{pathlib.Path(sys.executable).parent}:/usr/bin:/bin", DISPLAY=":fake",
               CALLS=str(temp/"calls"), DIALOGS=str(temp/"dialogs"), NOTICES=str(temp/"notices"),
               CHANGED=str(temp/"changed"), FILES=str(temp/"files"), DEST=str(temp/"vorschau.txt"))
    base = home / ".local/state/rclone-desktop-sync"
    profile = subprocess.check_output(["python3", str(CONFIG_HELPER)], env=env, text=True).splitlines()[-1]
    state = base/"profiles"/profile

    def count(name):
        p = temp/name
        return len(p.read_text().splitlines()) if p.exists() else 0

    def calls():
        p = temp/"calls"
        return p.read_text() if p.exists() else ""

    def reset(initialized=True):
        shutil.rmtree(base, ignore_errors=True)
        config_path.write_text(json.dumps(valid_config))
        if initialized:
            state.mkdir(parents=True)
            (state/"initialized").touch()
        for name in ("calls","dialogs","notices","changed","files","vorschau.txt"):
            (temp/name).unlink(missing_ok=True)

    def run(name="cloud-sync", scenario="normal", answer="yes", ok=True, dest=None, args=(), extra_env=None):
        cmd = ["bash", str(SCRIPT)] if name == "auto" else ["bash", str(bin/name)]
        test_env=dict(env, SCENARIO=scenario, ANSWER=answer, DEST=str(dest or temp/"vorschau.txt"))
        test_env.update(extra_env or {})
        result = subprocess.run(cmd + list(args), env=test_env,
                                capture_output=True, text=True, timeout=10)
        assert (result.returncode == 0) == ok, (name, scenario, result.returncode, result.stdout, result.stderr)
        return result

    reset(); run(); assert "--max-delete 10" in calls() and count("dialogs")==0
    assert "--check-access" in calls() and "--check-filename RCLONE_TEST" in calls()
    assert "--backup-dir1" in calls() and "--backup-dir2" in calls() and "--workdir" in calls()
    assert "--resync" not in calls() and "--force" not in calls()
    print("PASS normal")
    reset(); run("cloud-force", "mass"); assert "--force" in calls() and count("dialogs")==0
    print("PASS force without dialog")
    reset(); run("cloud-preview", "mass"); assert "--dry-run" in calls() and count("dialogs")==0
    print("PASS preview")
    reset(); run("auto", "mass", "no", False); assert count("dialogs")==1 and (state/"deferred").exists()
    assert not any(" --max-delete 100 " in c and " --dry-run" not in c for c in calls().splitlines())
    run("auto", "mass", "yes", False); assert count("dialogs")==1
    run("cloud-review", "mass"); assert count("dialogs")==2 and not (state/"deferred").exists()
    assert any(" --max-delete 100 " in c and " --dry-run" not in c for c in calls().splitlines())
    print("PASS No, suppression, review and Yes")
    reset(); run("auto", "mass", "changed", False)
    assert not any(" --max-delete 100 " in c and " --dry-run" not in c for c in calls().splitlines())
    print("PASS changed fingerprint cancels approval")
    reset(); run("auto", "network", ok=False); assert count("dialogs")==0 and count("notices")==0
    run("auto", "normal"); print("PASS offline and retry")
    reset(); run("auto", "critical", ok=False); assert count("dialogs")==0 and count("notices")==1
    run("auto", "critical", ok=False); assert count("notices")==1
    assert "--force" not in calls() and "--resync" not in calls()
    print("PASS critical error never auto-forced; notice deduplicated")
    reset()
    with (base/"sync.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        run("auto"); assert count("calls")==0
    print("PASS busy automatic run skips")
    reset(); run("auto","mass","no",False); run("auto","normal"); assert not (state/"deferred").exists()
    print("PASS normal success clears deferral")

    def forced():
        return any(" --max-delete 100 " in c and " --dry-run" not in c for c in calls().splitlines())

    reset(); run("auto", "mass", "save_no", False)
    report = temp/"vorschau.txt"
    assert report.exists() and "PREVIEW (dry run)" in report.read_text()
    assert "File was deleted - a.txt" in report.read_text()
    assert (state/"last-preview.log").read_bytes() in report.read_bytes()
    assert count("dialogs")==2 and count("files")==1 and not forced()
    assert (state/"deferred").exists()
    assert (report.stat().st_mode & 0o077)==0
    print("PASS export complete preview, then No, no sync")

    reset(); run("auto", "mass", "save_yes")
    assert (temp/"vorschau.txt").exists() and forced() and count("dialogs")==2
    assert not (state/"deferred").exists()
    print("PASS export, then explicit Yes")

    reset(); run("auto", "mass", "save_cancel", False)
    assert not (temp/"vorschau.txt").exists() and not forced() and count("dialogs")==2
    print("PASS cancel save, return to dialog, no sync")

    reset(); (temp/"vorschau.txt").write_text("do not overwrite")
    run("auto", "mass", "save_no", False)
    assert (temp/"vorschau.txt").read_text()=="do not overwrite" and not forced()
    print("PASS existing file never overwritten")

    reset(); (home/"cloud").mkdir(exist_ok=True)
    in_cloud=home/"cloud"/"preview.txt"
    run("auto", "mass", "save_no", False, dest=in_cloud)
    assert not in_cloud.exists() and not forced()
    print("PASS refuses export into sync tree")

    reset(); run("auto", "mass", "save_changed", False)
    assert (temp/"vorschau.txt").exists() and not forced()
    print("PASS changes during export invalidate later approval")

    reset(initialized=False); run("auto", "normal", ok=False)
    assert count("calls")==0
    run("cloud-force", "normal", ok=False)
    assert count("calls")==0
    print("PASS normal and force require deliberate initialization")

    reset(initialized=False); run("cloud-sync-init", "init", ok=False, args=("--apply",))
    assert count("calls")==0
    run("cloud-sync-init", "init", args=("--dry-run",))
    assert (state/"init-preview-ok").exists() and not (state/"initialized").exists()
    run("cloud-sync-init", "init", args=("--apply",))
    assert (state/"initialized").exists()
    prior=count("calls")
    run("cloud-sync-init", "init", ok=False, args=("--apply",))
    assert count("calls")==prior
    print("PASS empty-pair preview and explicit initialization; no reinitialization")

    reset(initialized=False); run("cloud-sync-init", "init_populated", ok=False, args=("--dry-run",))
    assert not any(c.startswith("bisync ") for c in calls().splitlines())
    print("PASS initialization rejects populated pair")

    reset(); run("auto", "old", ok=False)
    assert count("calls")==0
    print("PASS incompatible rclone refuses all synchronization")

    for key, value in (("local_backup", "~/cloud/backup"), ("remote_backup", "mock:Cloud/backup"),
                       ("remote_backup", "other:Backup"), ("remote", "mock:"), ("local", "~"),
                       ("remote", "mock:a/../Cloud"), ("local", "relative/path")):
        reset()
        bad=dict(valid_config, **{key:value})
        config_path.write_text(json.dumps(bad))
        run("auto", "normal", ok=False)
        assert count("calls")==0
    for malformed in ("{not json", json.dumps(dict(valid_config, unexpected="x")), json.dumps(dict(valid_config, local=42))):
        reset()
        config_path.write_text(malformed)
        run("auto", "normal", ok=False)
        assert count("calls")==0
    print("PASS unsafe config layouts rejected before rclone")

    reset()
    external=home/"another-backup"
    config_path.write_text(json.dumps(dict(valid_config, local_backup=str(external))))
    run("auto", "normal", ok=False)
    assert count("calls")==0
    print("PASS configuration change cannot reuse initialized profile")

    reset(); run("auto", "normal", ok=False, extra_env={"RCLONE_DRY_RUN":"true"})
    assert count("calls")==0
    print("PASS operation-altering environment rejected")

    for failure in ("listing_error", "preview_error"):
        reset(); run("auto", failure, ok=False)
        assert count("dialogs")==0 and not forced()
    print("PASS listing or preview failure cannot open approval")

    for answer in ("timeout", "unexpected"):
        reset(); run("auto", "mass", answer, False)
        assert not forced() and (state/"deferred").exists()
    print("PASS timeout or unrecognized response cannot approve")

    reset(); run("auto", "mass", ok=False, extra_env={"DISPLAY":"", "WAYLAND_DISPLAY":""})
    assert count("dialogs")==0 and not forced()
    print("PASS missing desktop cannot approve")

    reset()
    aliased=home/"aliased-cloud"
    aliased.symlink_to(home/"cloud", target_is_directory=True)
    run("auto", "mass", "save_no", False, dest=aliased/"alias.txt")
    assert not (home/"cloud"/"alias.txt").exists()
    print("PASS export rejects symlinked destination inside sync tree")
