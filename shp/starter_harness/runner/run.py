#!/usr/bin/env python3
"""
run.py – thin wrapper for the Straw Hat Prompt Harness.

This script demonstrates how you might initialise the harness using
Python. It reads the configuration file, loads prompt templates
and prints a welcome message along with quickstart information.

To extend: integrate memory recall calls, parse tasks, run agents
according to the harness rules, and persist logs.
"""

import argparse
import os
import sys
import yaml


def load_config(path: str) -> dict:
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def main(config_path: str) -> None:
    config = load_config(config_path)
    env = config.get('environment', 'python')
    goals = config.get('goals', {})
    print("=== Straw Hat Prompt Harness ===")
    print(f"Runtime environment: {env}")
    print(f"Goals: {', '.join([k for k, v in goals.items() if v])}")
    print("\nThis is a starter harness. Extend this script to:")
    print(" - Load memory context before each task if enabled.")
    print(" - Parse and dispatch atomic tasks using your agent controllers.")
    print(" - Enforce lane limits and log actions.")
    print(" - Produce caveman‑style output and next actions.")
    print("\nRefer to the quickstart guide at docs/QUICKSTART.md for setup details.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run the Straw Hat Prompt Harness.')
    parser.add_argument('config', nargs='?', default=os.path.join(os.path.dirname(__file__), '../config.yaml'),
                        help='Path to the configuration YAML file')
    args = parser.parse_args()
    if not os.path.isfile(args.config):
        print(f"Config file '{args.config}' not found.", file=sys.stderr)
        sys.exit(1)
    main(args.config)