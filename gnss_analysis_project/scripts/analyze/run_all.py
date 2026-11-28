#!/usr/bin/env python3
"""
전체 분석 파이프라인 실행

Usage:
    python run_all.py
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPTS_DIR.parent.parent


def run_step(script_path: Path, args: list = None):
    """단일 스크립트 실행"""
    cmd = [sys.executable, str(script_path)] + (args or [])

    print(f"\n{'='*60}")
    print(f"Running: {script_path.relative_to(PROJECT_ROOT)}")
    print('='*60)

    result = subprocess.run(cmd)
    return result.returncode == 0


def main():
    print("=" * 60)
    print("GNSS Analysis - Full Pipeline")
    print("=" * 60)

    # Phase 2: 기존 지표
    phase2_scripts = [
        SCRIPTS_DIR / "ttff_analysis.py",
        SCRIPTS_DIR / "fix_duration_analysis.py",
        SCRIPTS_DIR / "refix_analysis.py",
    ]

    # Phase 3: 정적 테스트
    phase3_scripts = [
        SCRIPTS_DIR / "static" / "position_std.py",
        SCRIPTS_DIR / "static" / "rms_error.py",
        SCRIPTS_DIR / "static" / "convergence_time.py",
        SCRIPTS_DIR / "static" / "drift_analysis.py",
    ]

    # Phase 4: 동적 테스트
    phase4_scripts = [
        SCRIPTS_DIR / "dynamic" / "const_acc_analysis.py",
        SCRIPTS_DIR / "dynamic" / "const_vel_analysis.py",
        SCRIPTS_DIR / "dynamic" / "angular_rate_analysis.py",
    ]

    # Phase 5: 비교 및 리포트
    phase5_scripts = [
        SCRIPTS_DIR / "comparison.py",
        SCRIPTS_DIR / "generate_report.py",
    ]

    all_phases = [
        ("Phase 2: 기존 지표", phase2_scripts),
        ("Phase 3: 정적 테스트", phase3_scripts),
        ("Phase 4: 동적 테스트", phase4_scripts),
        ("Phase 5: 비교 및 리포트", phase5_scripts),
    ]

    for phase_name, scripts in all_phases:
        print(f"\n{'#'*60}")
        print(f"# {phase_name}")
        print('#'*60)

        for script in scripts:
            if script.exists():
                if not run_step(script, ["--all"]):
                    print(f"Warning: {script.name} failed")
            else:
                print(f"TODO: Implement {script.relative_to(PROJECT_ROOT)}")

    print("\n" + "=" * 60)
    print("Analysis pipeline completed!")
    print("Check outputs/ directory for results")
    print("=" * 60)


if __name__ == "__main__":
    main()
