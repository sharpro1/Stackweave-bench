# Sourced by fetch-vscode.sh and build.sh. Selects the pinned VS Code 1.144.0
# package for TARGET_ARCH, defaulting to the Docker daemon architecture.
if [ -z "${TARGET_ARCH:-}" ]; then
    TARGET_ARCH=$(docker version --format '{{.Server.Arch}}' 2>/dev/null) || TARGET_ARCH=$(uname -m)
fi
case $TARGET_ARCH in
    amd64|x86_64)
        arch=amd64 vscode_platform=linux-deb-x64
        expected=b8fbff92d8d95908990eed0acf004c980f29003725469e794ddbd017ea511a20 ;;
    arm64|aarch64)
        arch=arm64 vscode_platform=linux-deb-arm64
        expected=044e1cfd2ba1a93ff05b1d58f4b720896142c939f862c9a9204c2efe6c87b3af ;;
    *)
        printf '[ERROR] Unsupported architecture: %s\n' "$TARGET_ARCH" >&2
        exit 1 ;;
esac
