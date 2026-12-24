#!/bin/sh
set -eu
cd "$(dirname "$0")"
. ./vscode-package.sh
if [ -e code.deb ] || [ -L code.deb ]; then
    printf '[ERROR] code.deb already exists; verify or move it before fetching\n' >&2
    exit 1
fi
# Only this invocation owns this temporary file. Never expose a partial or
# unverified download as code.deb, and clean up on failures or interruption.
download=$(mktemp ./code.deb.download.XXXXXX)
trap 'rm -f "$download"' 0
trap 'exit 1' 1 2 15

attempt=1
max_attempts=5
while :; do
    printf '[DOWNLOAD] VS Code %s, attempt %s/%s\n' "$arch" "$attempt" "$max_attempts" >&2
    # An outer retry also covers partial transfers (curl 18) and timeouts (28).
    # curl validates a resumed response's range before writing more bytes.
    if curl -fLsS --connect-timeout 20 --max-time 240 -C - -o "$download" \
        "https://update.code.visualstudio.com/1.144.0/$vscode_platform/stable"; then
        break
    else
        status=$?
    fi
    if [ "$attempt" -ge "$max_attempts" ]; then
        printf '[ERROR] VS Code download failed after %s attempts (curl %s)\n' "$max_attempts" "$status" >&2
        exit 1
    fi
    case "$status" in
        33|36)
            # A server that rejects resume must be retried from byte zero.
            # Truncate only our temporary file, never an existing code.deb.
            : > "$download"
            ;;
    esac
    attempt=$((attempt + 1))
    sleep 2
done

actual=$(sha256sum "$download" | cut -d ' ' -f 1)
if [ "$actual" != "$expected" ]; then
    printf '[ERROR] VS Code package SHA-256 mismatch\n' >&2
    exit 1
fi
mv "$download" code.deb
printf '[COMPLETED] VS Code %s package verified\n' "$arch"
