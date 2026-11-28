#!/usr/bin/env python3
"""
전체 전처리 파이프라인 실행

Usage:
    python run_all.py
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent


def run_step(script_name: str, args: list = None):
    """단일 스크립트 실행"""
    script_path = SCRIPTS_DIR / script_name
    cmd = [sys.executable, str(script_path)] + (args or [])

    print(f"\n{'='*60}")
    print(f"Running: {script_name}")
    print('='*60)

    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"Error in {script_name}")
        return False
    return True


def main():
    print("=" * 60)
    print("GNSS Analysis - Preprocessing Pipeline")
    print("=" * 60)

    steps = [
        ("bag_to_csv.py", ["--all"]),
        ("ftg_to_csv.py", ["--all"]),
        ("merge_and_label.py", ["--all"]),
    ]

    for script_name, args in steps:
        if not run_step(script_name, args):
            print(f"\nPipeline failed at: {script_name}")
            sys.exit(1)

    print("\n" + "=" * 60)
    print("Preprocessing completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
