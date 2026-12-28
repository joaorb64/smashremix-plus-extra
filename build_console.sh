#!/usr/bin/env bash
# Builds the version for real N64 consoles (under 64 MiB). build.sh builds the one for emulators.
set -e

"$(dirname "${BASH_SOURCE[0]}")/build.sh" --profile console "$@"
