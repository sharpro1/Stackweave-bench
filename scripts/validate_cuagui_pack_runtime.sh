#!/bin/sh
# Runtime validation of an exported cuagui pack on a Docker host with Harbor 0.24 (run as root, under setsid):
#
#   sh validate_cuagui_pack_runtime.sh PACK_DIR OUT_DIR
#
# 1. builds every task image from its own environment/ only, with --no-cache --pull (no local base image, no
#    build cache), all tasks in parallel;
# 2. runs Harbor's oracle (reference solution) on every task, in parallel, then nop (no change);
# 3. records the task tree digests before and after, and the base image digests used.
# Results go to OUT_DIR (builds/, jobs/, pipeline.log); collect_cuagui_pack_evidence.py turns them into evidence/.
set -u
PACK=$(cd "$1" && pwd)
OUT=$2
TASKS="cuagui-openfront-001 cuagui-encroissant-001 cuagui-spliit-001"
export PATH="$HOME/.local/bin:$PATH" PYTHON_DOTENV_DISABLED=1
unset ANTHROPIC_AUTH_TOKEN ANTHROPIC_API_KEY ANTHROPIC_BASE_URL
mkdir -p "$OUT/builds" "$OUT/jobs"
log() { echo "$(date -u +%FT%TZ) $*" >> "$OUT/pipeline.log"; }
digests() {
    python3 -c "
import json, sys
sys.path.insert(0, '$PACK/tools')
from validate_cuagui_pack import tree_digest
from pathlib import Path
print(json.dumps({t: tree_digest(Path('$PACK/tasks') / t) for t in '$TASKS'.split()}, indent=1))"
}
digests > "$OUT/digests-before.json"
log "start; pack $PACK"

for t in $TASKS; do
    (
        start=$(date +%s)
        docker build --no-cache --pull -t "cuagui-pack-check/$t:latest" "$PACK/tasks/$t/environment" \
            > "$OUT/builds/$t.log" 2>&1
        rc=$?
        end=$(date +%s)
        size=$(docker image inspect --format '{{.Size}}' "cuagui-pack-check/$t:latest" 2>/dev/null || echo 0)
        printf '{"task": "%s", "exit": %s, "seconds": %s, "image_bytes": %s, "no_cache": true}\n' \
            "$t" "$rc" "$((end - start))" "${size:-0}" > "$OUT/builds/$t.json"
        log "build $t exit=$rc $((end - start))s"
    ) &
done
wait
# BuildKit resolves the base images itself (they are not in the local image store): read the digests from the
# build logs.
grep -hoE "(docker\.io/library/)?(debian|node|rust):[A-Za-z0-9._-]+@sha256:[0-9a-f]{64}" "$OUT"/builds/*.log \
    | sed 's#docker.io/library/##' | sort -u > "$OUT/base-image-digests.txt"

run_all() {
    agent=$1
    for t in $TASKS; do
        (
            if [ "$(python3 -c "import json; print(json.load(open('$OUT/builds/$t.json'))['exit'])")" != 0 ]; then
                log "skip $t $agent: build failed"; exit 0
            fi
            start=$(date +%s)
            harbor run -p "$PACK/tasks/$t" -a "$agent" -n 1 -k 1 -o "$OUT/jobs/$t-$agent" --job-name run1 -y \
                > "$OUT/jobs/$t-$agent.log" 2>&1
            log "harbor $t $agent exit=$? $(( $(date +%s) - start ))s"
        ) &
        sleep 30
    done
    wait
}
run_all oracle
run_all nop
digests > "$OUT/digests-after.json"
log "done"
echo PIPELINE-DONE >> "$OUT/pipeline.log"
