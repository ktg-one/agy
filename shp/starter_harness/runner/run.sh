#!/bin/bash
#
# run.sh – simple entry point for the Straw Hat Harness using Bash.
#
# This script reads your configuration file and executes the appropriate
# runtime based on the `environment` setting. It is a placeholder to
# illustrate how you might wire the harness together.

set -euo pipefail

CONFIG_FILE="$(dirname "$0")/../config.yaml"

if [[ ! -f "$CONFIG_FILE" ]]; then
  echo "Configuration file not found at $CONFIG_FILE" >&2
  exit 1
fi

runtime=$(grep '^environment:' "$CONFIG_FILE" | awk '{print $2}')
case "$runtime" in
  python)
    python3 "$(dirname "$0")/run.py" "$CONFIG_FILE"
    ;;
  bash)
    echo "The harness is already running via bash. Extend run.sh to call your bash modules.";
    ;;
  ps1)
    echo "PowerShell runtime selected; please implement a run.ps1 script.";
    ;;
  *)
    echo "Unknown runtime '$runtime'. Please set environment: python, bash or ps1 in config.yaml." >&2
    exit 2
    ;;
esac