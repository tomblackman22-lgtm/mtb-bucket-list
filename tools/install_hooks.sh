#!/bin/sh
# Installs a pre-commit hook that runs the privacy scan (with the local denylist + geofence).
cat > "$(git rev-parse --git-dir)/hooks/pre-commit" <<'HOOK'
#!/bin/sh
python tools/privacy_scan.py || { echo "Commit blocked by privacy_scan."; exit 1; }
HOOK
chmod +x "$(git rev-parse --git-dir)/hooks/pre-commit"
echo "pre-commit privacy hook installed"
