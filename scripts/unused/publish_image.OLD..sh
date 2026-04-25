#!/usr/bin/env bash
set -euo pipefail

# Compatibility wrapper for singular script name.
# Delegates to scripts/publish_images.sh.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$SCRIPT_DIR/publish_images.sh" "$@"
