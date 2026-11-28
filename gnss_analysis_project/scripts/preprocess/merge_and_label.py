#!/usr/bin/env python3
"""
데이터 병합 및 레이블링 스크립트

Usage:
    python merge_and_label.py --experiment <experiment_name>
    python merge_and_label.py --all
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed_csv"
METADATA_FILE = PROJECT_ROOT / "data" / "metadata" / "experiments.json"


def load_experiment_metadata() -> Dict:
    """실험 메타데이터 로드"""
    with open(METADATA_FILE) as f:
        return json.load(f)


def latlon_to_xy(lat: pd.Series, lon: pd.Series,
                 lat0: float, lon0: float) -> tuple:
    """WGS84 → 로컬 XY 변환 (Equirectangular 근사)"""
    m_per_deg_lat = 111320.0
    m_per_deg_lon = 111320.0 * np.cos(np.radians(lat0))

    x = (lon - lon0) * m_per_deg_lon
    y = (lat - lat0) * m_per_deg_lat

    return x, y


def add_local_xy(df: pd.DataFrame) -> pd.DataFrame:
    """GNSS 데이터에 로컬 XY 좌표 추가"""
    if 'lat' not in df.columns or 'lon' not in df.columns:
        return df

    lat0 = df['lat'].iloc[0]
    lon0 = df['lon'].iloc[0]

    df['x_local'], df['y_local'] = latlon_to_xy(df['lat'], df['lon'], lat0, lon0)

    return df


def add_derived_fields(df: pd.DataFrame) -> pd.DataFrame:
    """파생 필드 추가"""
    if 'vel_x' in df.columns and 'vel_y' in df.columns:
        df['speed_mps'] = np.sqrt(df['vel_x']**2 + df['vel_y']**2)
        df['heading_rad'] = np.arctan2(df['vel_y'], df['vel_x'])

    return df


def label_phases(df: pd.DataFrame, experiment_type: str) -> pd.DataFrame:
    """실험 구간 레이블링"""
    df['phase'] = 'unknown'

    if 'speed_mps' not in df.columns:
        return df

    speed = df['speed_mps']
    ang_z = df.get('ang_z', pd.Series(0, index=df.index))

    # 속도 변화율 계산
    dt = df['ts_sec'].diff().fillna(0.1)
    dv = speed.diff().fillna(0)
    accel = dv / dt

    # 레이블 할당
    df.loc[speed < 0.05, 'phase'] = 'idle'
    df.loc[(accel > 0.01) & (speed >= 0.05), 'phase'] = 'accel'
    df.loc[(accel < -0.01) & (speed >= 0.05), 'phase'] = 'decel'
    df.loc[(accel.abs() <= 0.01) & (speed >= 0.05), 'phase'] = 'cruise'
    df.loc[ang_z.abs() > 0.1, 'phase'] = 'turn'

    return df


def merge_receivers(experiment_dir: Path) -> Optional[pd.DataFrame]:
    """여러 수신기 데이터 병합"""
    dfs = []

    # F9P
    f9p_path = experiment_dir / "gnss_f9p.csv"
    if f9p_path.exists():
        df = pd.read_csv(f9p_path)
        df['receiver'] = 'f9p_helical'
        dfs.append(df)

    # Pixhawk
    pix_path = experiment_dir / "gnss_pixhawk.csv"
    if pix_path.exists():
        df = pd.read_csv(pix_path)
        df['receiver'] = 'pixhawk'
        dfs.append(df)

    if not dfs:
        return None

    merged = pd.concat(dfs, ignore_index=True)
    merged = merged.sort_values('ts_sec')

    return merged


def process_experiment(experiment_name: str, metadata: Dict) -> bool:
    """단일 실험 처리"""
    experiment_dir = PROCESSED_DIR / experiment_name

    if not experiment_dir.exists():
        print(f"  Directory not found: {experiment_dir}")
        return False

    print(f"Processing: {experiment_name}")

    # 실험 메타데이터 찾기
    exp_meta = None
    for exp in metadata.get('experiments', []):
        if exp['bag_name'].replace('.bag', '') == experiment_name:
            exp_meta = exp
            break

    experiment_type = exp_meta['experiment_type'] if exp_meta else 'unknown'

    # 수신기 데이터 병합
    merged_gnss = merge_receivers(experiment_dir)
    if merged_gnss is not None:
        merged_gnss = add_local_xy(merged_gnss)
        merged_gnss.to_csv(experiment_dir / "merged_gnss.csv", index=False)
        print(f"  Saved: merged_gnss.csv")

    # Wheel odom 처리
    odom_path = experiment_dir / "wheel_odom.csv"
    if odom_path.exists():
        odom_df = pd.read_csv(odom_path)
        odom_df = add_derived_fields(odom_df)
        odom_df = label_phases(odom_df, experiment_type)
        odom_df.to_csv(experiment_dir / "labeled_data.csv", index=False)
        print(f"  Saved: labeled_data.csv")

    return True


def process_all():
    """모든 실험 처리"""
    metadata = load_experiment_metadata()

    experiment_dirs = [d for d in PROCESSED_DIR.iterdir()
                       if d.is_dir() and not d.name.startswith('ohcoach')]

    print(f"Found {len(experiment_dirs)} experiments to process")

    for exp_dir in sorted(experiment_dirs):
        try:
            process_experiment(exp_dir.name, metadata)
        except Exception as e:
            print(f"  Error: {e}")


def main():
    parser = argparse.ArgumentParser(description="데이터 병합 및 레이블링")
    parser.add_argument("--experiment", "-e", help="Experiment name")
    parser.add_argument("--all", action="store_true", help="Process all experiments")
    args = parser.parse_args()

    if args.all:
        process_all()
    elif args.experiment:
        metadata = load_experiment_metadata()
        process_experiment(args.experiment, metadata)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
