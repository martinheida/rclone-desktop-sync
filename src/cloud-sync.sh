#!/bin/bash
set -euo pipefail
umask 077

# rclone-desktop-sync, public preview 0.1.1; derived from private v2.2.
HERE=$(dirname -- "$(readlink -f -- "$0")")
BASE="$HOME/.local/state/rclone-desktop-sync"
case "$(basename "$0")" in
    cloud-sync-init) mode=init ;;
    cloud-force) mode=force ;;
    cloud-preview) mode=preview ;;
    cloud-review) mode=review ;;
    cloud-sync) mode=sync ;;
    cloud-status) mode=status ;;
    cloud-log) mode=log ;;
    cloud-pause) mode=pause ;;
    cloud-resume) mode=resume ;;
    cloud-backup) mode=backup ;;
    cloud-sync.sh)
        case "${1:-}" in
            "") mode=auto ;;
            --force) mode=force; shift
                if [[ "${1:-}" == --dry-run ]]; then mode=preview; shift; fi ;;
            --dry-run) mode=preview; shift ;;
            --review) mode=review; shift ;;
            *) echo "Unknown mode: $1" >&2; exit 2 ;;
        esac ;;
    *) echo "Unknown invocation" >&2; exit 2 ;;
esac
if [[ "$mode" == init ]]; then
    case "${1:-}" in
        --dry-run) init_action=preview; shift ;;
        --apply) init_action=apply; shift ;;
        *) echo "Usage: cloud-sync-init --dry-run | --apply (empty pair only)" >&2; exit 2 ;;
    esac
fi
if (( $# )); then echo "No additional arguments allowed." >&2; exit 2; fi
# Pausing must be possible even with missing or invalid configuration.
if [[ "$mode" == pause ]]; then exec systemctl --user stop cloud-sync.timer; fi
config_values=$(python3 "$HERE/config.py") || exit 2
mapfile -t CONFIG <<< "$config_values"
[[ ${#CONFIG[@]} == 5 ]] || { echo "Invalid configuration output." >&2; exit 2; }
LOCAL="${CONFIG[0]}"; REMOTE="${CONFIG[1]}"
LOCAL_BACKUP="${CONFIG[2]}"; REMOTE_BACKUP="${CONFIG[3]}"
STATE="$BASE/profiles/${CONFIG[4]}"
WORKDIR="$STATE/bisync"
mkdir -p -- "$STATE"
RUN_LOG="$STATE/last-run.log"
PREVIEW_LOG="$STATE/last-preview.log"
BLOCKED_LOG="$STATE/blocked.log"
PENDING="$STATE/deferred"
ERROR_NOTICE="$STATE/error-notified"
INITIALIZED="$STATE/initialized"
INIT_PREVIEW="$STATE/init-preview-ok"
INIT_ATTEMPT="$STATE/init-attempted"

case "$mode" in
    status)
        systemctl --user status cloud-sync.timer cloud-sync.service --no-pager || true
        systemctl --user list-timers cloud-sync.timer --no-pager
        printf 'Local: %s\nRemote: %s\nProfile state: %s\n' "$LOCAL" "$REMOTE" "$STATE"
        [[ -f "$INITIALIZED" ]] || echo "Not initialized. Follow the empty-pair setup guide."
        if [[ -f "$PENDING" ]]; then
            echo "Mass deletions deferred. Use cloud-review or cloud-preview."
        fi
        if [[ -f "$ERROR_NOTICE" ]]; then echo "Sync failure reported; inspect cloud-log."; fi
        exit 0 ;;
    log)
        for f in "$RUN_LOG" "$BLOCKED_LOG" "$PREVIEW_LOG"; do
            if [[ -f "$f" ]]; then
                printf '\n=== %s ===\n' "$f"
                tail -n 100 "$f"
            fi
        done
        exit 0 ;;
    pause) exec systemctl --user stop cloud-sync.timer ;;
    resume)
        [[ -f "$INITIALIZED" ]] || { echo "Profile not initialized." >&2; exit 2; }
        exec systemctl --user start cloud-sync.timer ;;
    backup) mkdir -p "$LOCAL_BACKUP"; exec xdg-open "$LOCAL_BACKUP" ;;
esac

# Shared lock for every actual run, including preview and dialog.
# Timer skips a busy lock; an explicit terminal command waits.
mkdir -p -- "$BASE"
exec 9>"$BASE/sync.lock"
if [[ "$mode" == auto ]]; then
    if ! flock -n 9; then echo "Cloud sync already running; skipping timer invocation."; exit 0; fi
else
    echo "Waiting for any active sync ..."
    flock 9
fi

# Refuse known operation-changing environment overrides rather than silently
# ignoring a user's dry-run or changing the meaning of the saved listings.
# Connection environment variables (e.g. RCLONE_CONFIG_PASS) remain available.
for opt in RCLONE_RESYNC RCLONE_RESYNC_MODE RCLONE_FORCE RCLONE_DRY_RUN RCLONE_IGNORE_ERRORS \
    RCLONE_MAX_DELETE RCLONE_MAX_DELETE_SIZE RCLONE_BACKUP_DIR RCLONE_BACKUP_DIR1 RCLONE_BACKUP_DIR2 \
    RCLONE_WORKDIR RCLONE_CHECK_ACCESS RCLONE_CHECK_FILENAME RCLONE_FILTER RCLONE_FILTER_FROM \
    RCLONE_FILTERS_FILE RCLONE_INCLUDE RCLONE_INCLUDE_FROM RCLONE_EXCLUDE RCLONE_EXCLUDE_FROM \
    RCLONE_DELETE_EXCLUDED RCLONE_COMPARE RCLONE_SIZE_ONLY RCLONE_CHECKSUM RCLONE_COPY_LINKS \
    RCLONE_LINKS RCLONE_TRACK_RENAMES RCLONE_REMOVE_EMPTY_DIRS RCLONE_CREATE_EMPTY_SRC_DIRS \
    RCLONE_CONFLICT_RESOLVE RCLONE_CONFLICT_LOSER; do
    if [[ -v "$opt" ]]; then
        echo "Unsupported operation environment override: $opt. Unset it and use the documented controller commands." >&2
        exit 2
    fi
done
python3 "$HERE/config.py" --check-rclone || exit 2
[[ -d "$LOCAL" ]] || { echo "Missing local sync directory: $LOCAL" >&2; exit 2; }
mkdir -p -- "$WORKDIR"

run_sync() {
    local logfile="$1" limit="$2" stamp
    shift 2
    stamp=$(date +%Y-%m-%d_%H-%M-%S_%N)
    # Only the explicit empty-pair initializer can pass --resync.
    LC_ALL=C rclone bisync --color NEVER "$LOCAL" "$REMOTE" \
        --workdir "$WORKDIR" --check-access --check-filename RCLONE_TEST --max-delete "$limit" \
        --backup-dir1 "$LOCAL_BACKUP/$stamp" \
        --backup-dir2 "$REMOTE_BACKUP/$stamp" \
        --verbose "$@" 2>&1 | tee "$logfile"
}

# The first-run path is intentionally limited to a NEW pair. Do not initialize
# an existing populated pair or reuse damaged listings. Check both sides now.
empty_pair() {
    local path
    for path in "$LOCAL" "$REMOTE"; do
        if ! rclone lsjson "$path" -R --files-only --no-mimetype |
            python3 -c 'import json,sys
a=json.load(sys.stdin)
if len(a)!=1 or a[0].get("Path")!="RCLONE_TEST" or a[0].get("Size")!=0:
    sys.exit("Initialization refused: each tree must contain only an empty RCLONE_TEST file.")'; then
            return 1
        fi
    done
}
if [[ "$mode" == init ]]; then
    if [[ -e "$INITIALIZED" || -e "$INIT_ATTEMPT" ]]; then
        echo "Initialization already performed or attempted; inspect state, do not resync blindly." >&2
        exit 2
    fi
    if [[ "$init_action" == preview ]]; then
        rm -f -- "$INIT_PREVIEW"
        empty_pair || exit 2
        if run_sync "$PREVIEW_LOG" 10 --resync --dry-run; then
            touch "$INIT_PREVIEW"
            echo "Preview complete. Inspect cloud-log, then run cloud-sync-init --apply."
            exit 0
        fi
        exit 1
    fi
    [[ -f "$INIT_PREVIEW" ]] || { echo "Run cloud-sync-init --dry-run first." >&2; exit 2; }
    empty_pair || exit 2
    touch "$INIT_ATTEMPT"
    rm -f -- "$INIT_PREVIEW"
    if run_sync "$RUN_LOG" 10 --resync; then
        touch "$INITIALIZED"
        echo "Empty pair initialized. Test normal synchronization before enabling the timer."
        exit 0
    fi
    echo "Initialization failed. Inspect logs and state; no automatic retry." >&2
    exit 1
fi
[[ -f "$INITIALIZED" ]] || { echo "Profile not initialized. See the installation guide." >&2; exit 2; }

success() {
    rm -f -- "$PENDING" "$ERROR_NOTICE" "$BLOCKED_LOG"
}

notify_failure() {
    local logfile="$1"
    # Offline errors are expected on a notebook. Still return an error and log.
    if grep -Eiq 'network is unreachable|no route to host|temporary failure in name resolution|network is down' "$logfile"; then
        echo "Network appears unavailable; the next timer invocation will retry."
        return 0
    fi
    if [[ ! -f "$ERROR_NOTICE" ]]; then
        if notify-send -u normal 'Cloud synchronization failed' \
            'Inspect cloud-log or the systemd journal. No automatic resync.'; then
            touch "$ERROR_NOTICE"
        fi
    fi
    return 0
}

# Canonical metadata fingerprint of both live trees; only used around
# graphical approval. Avoids using a stale preview if files change meanwhile.
# This is not a filesystem snapshot nor a content hash.
snapshot() {
    local path
    for path in "$LOCAL" "$REMOTE"; do
        rclone lsjson "$path" -R --files-only --no-mimetype |
            python3 -c 'import json,sys,hashlib
a=json.load(sys.stdin)
a=sorted((x["Path"],x["Size"],x.get("ModTime","")) for x in a)
print(hashlib.sha256(json.dumps(a,ensure_ascii=True,separators=(",",":")).encode()).hexdigest())' || return 1
    done
}

# Explicit force is intentionally the same as the previously tested flag.
# Automatic dialog uses max-delete=100 instead, keeping the separate
# "all files changed" guard enabled.
case "$mode" in
    preview)
        run_sync "$PREVIEW_LOG" 10 --force --dry-run
        exit $? ;;
    force)
        if run_sync "$RUN_LOG" 10 --force; then
            success; exit 0
        else
            rc=$?
            notify_failure "$RUN_LOG"
            exit "$rc"
        fi ;;
esac

if run_sync "$RUN_LOG" 10; then
    success
    exit 0
else
    rc=$?
fi

# Fail closed: only a specific known mass-delete abort may offer approval.
if ! grep -Eiq 'Safety abort:.*too many deletes|Failed to bisync: too many deletes' "$RUN_LOG" ||
    grep -Eiq 'must run --resync|cannot find prior|critical error|all files were changed|check.access.*(failed|error)' "$RUN_LOG"; then
    notify_failure "$RUN_LOG"
    exit "$rc"
fi
cp -- "$RUN_LOG" "$BLOCKED_LOG"

# After No/timeout, keep normal automatic retries, but no repeated popup.
# cloud-review explicitly reopens review; a successful normal sync clears it.
if [[ -f "$PENDING" && "$mode" != review ]]; then
    echo "Mass deletions deferred; use cloud-review or cloud-force."
    exit "$rc"
fi
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
    echo "No graphical desktop available. Run cloud-review in a desktop terminal."
    notify_failure "$RUN_LOG"
    exit "$rc"
fi
if ! before=$(snapshot); then
    echo "Could not safely generate file listings for preview."
    notify_failure "$RUN_LOG"
    exit "$rc"
fi
if ! run_sync "$PREVIEW_LOG" 100 --dry-run; then
    echo "Preview failed. Approval unavailable."
    notify_failure "$PREVIEW_LOG"
    exit "$rc"
fi
# Show both directions, with the original abort counts.
counts=$(grep -Ei 'Path[12]:.*changes:' "$PREVIEW_LOG" || true)
examples=$(grep -E 'File was deleted' "$PREVIEW_LOG" | head -n 10 || true)
# Record deferral BEFORE showing the question, so a killed/closed dialog
# cannot cause repeated prompts or accidentally approve.
touch "$PENDING"
# Save a permanent plain-text copy of the exact preview, without approval.
# Reject sync-tree destinations so the export itself cannot change the approved
# file set; never overwrite existing files (even if Zenity permits choosing one).
save_preview() {
    local dir target
    dir=$(xdg-user-dir DOWNLOAD 2>/dev/null || true)
    [[ -d "$dir" ]] || dir="$HOME"
    target=$(zenity --file-selection --save --timeout=120 \
        --title='Save synchronization preview' \
        --filename="$dir/Cloud-sync-preview-$(date +%Y-%m-%d_%H-%M-%S_%N).txt") || return 1
    [[ -n "$target" ]] || return 1
    python3 - "$PREVIEW_LOG" "$target" "$LOCAL" "$REMOTE" <<'PYEXPORT'
import datetime, pathlib, shutil, sys
source, target, local, remote = sys.argv[1:]
dest = pathlib.Path(target)
try:
    if dest.resolve().is_relative_to(pathlib.Path(local).resolve()):
        raise ValueError("Save location must be outside the synchronized directory.")
    header = (
        "Cloud synchronization – PREVIEW (dry run)\n"
        "This is a proposed change list, not a record of an executed synchronization.\n"
        f"Exported: {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}\n"
        f"Path1 (local): {local}\nPath2 (remote): {remote}\n\n"
        "Full rclone preview log:\n"
        "-----------------------------------\n"
    )
    # Exclusive creation: a user-selected existing file is never overwritten.
    with pathlib.Path(source).open("rb") as src, dest.open("xb") as out:
        out.write(header.encode("utf-8"))
        shutil.copyfileobj(src, out)
except (OSError, ValueError, RuntimeError) as err:
    print(f"Could not save preview: {err}", file=sys.stderr)
    sys.exit(1)
print(dest)
PYEXPORT
}

save_label='Save change list...'
save_note=''
while true; do
    reply_rc=0
    reply=$(zenity --question --title='Cloud sync: mass deletions' \
        --no-markup --default-cancel --timeout=120 --width=680 \
        --ok-label='Yes, synchronize' --cancel-label='No, later' \
        --extra-button="$save_label" \
        --text="The deletion threshold (10%) was exceeded. Preview succeeded. No changes have been synchronized yet.

$counts

Examples:
$examples

Counterpart copies will be backed up during synchronization.
Full preview: $PREVIEW_LOG
$save_note

Approve these changes once?") || reply_rc=$?

    # The extra button may return a nonzero exit code and its label on stdout.
    # This branch can never approve a Sync, regardless of the exit code.
    if [[ "$reply" == "$save_label" ]]; then
        if saved=$(save_preview); then
            save_note="Change list saved: $saved"
            echo "$save_note"
        else
            save_note='Export canceled or failed. Choose a new filename outside the sync directory.'
            echo "$save_note"
        fi
        continue
    fi
    # Only the actual Yes button (zero exit status, no stdout) can approve.
    if (( reply_rc == 0 )) && [[ -z "$reply" ]]; then
        break
    fi
    echo "Not approved. No forced sync. Reopen with cloud-review."
    exit "$rc"
done

if ! after=$(snapshot) || [[ "$before" != "$after" ]]; then
    echo "File listings changed or could not be verified. Approval discarded."
    notify-send 'Cloud sync: approval discarded' 'File listings changed. Run cloud-review again.' || true
    exit "$rc"
fi
if run_sync "$RUN_LOG" 100; then
    success
    notify-send 'Cloud synchronization' 'Approved changes synchronized successfully.' || true
    exit 0
else
    rc=$?
    notify_failure "$RUN_LOG"
    exit "$rc"
fi
