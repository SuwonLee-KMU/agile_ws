#!/usr/bin/env python3
"""
ROS2 Bag → CSV 변환 스크립트

Usage:
    python bag_to_csv.py --input <bag_dir> --output <output_dir>
    python bag_to_csv.py --all  # 모든 bag 처리
"""

import argparse
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any

import numpy as np
import pandas as pd

# rosbags import (ROS 없이 bag 파싱)
try:
    from rosbags.rosbag2 import Reader
    from rosbags.typesys import Stores, get_typestore
    HAVE_ROSBAGS = True
except ImportError:
    HAVE_ROSBAGS = False
    print("Warning: rosbags not installed. Run: pip install rosbags")


# 프로젝트 루트 경로
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
RAW_BAGS_DIR = PROJECT_ROOT / "data" / "raw_bags"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed_csv"


def quat_to_yaw(w: float, x: float, y: float, z: float) -> float:
    """Quaternion → Yaw (rad) 변환 (Z축 회전만 추출)"""
    import math
    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    return math.atan2(siny_cosp, cosy_cosp)


def extract_gnss_f9p(reader, typestore, output_dir: Path) -> Optional[pd.DataFrame]:
    """
    F9P Helical GNSS 데이터 추출
    토픽: /gps_rtk_f9p_helical/gps/fix (sensor_msgs/msg/NavSatFix)
    """
    topic = "/gps_rtk_f9p_helical/gps/fix"
    rows = []

    # TODO: 구현
    # 1. reader에서 topic 메시지 읽기
    # 2. NavSatFix 메시지 파싱
    # 3. fix_flag 결정 (rtk_status 토픽과 병합 필요)

    if not rows:
        return None

    df = pd.DataFrame(rows)
    output_path = output_dir / "gnss_f9p.csv"
    df.to_csv(output_path, index=False)
    print(f"  Saved: {output_path}")
    return df


def extract_gnss_pixhawk(reader, typestore, output_dir: Path) -> Optional[pd.DataFrame]:
    """
    Pixhawk GNSS 데이터 추출
    토픽: /pixhawk/global_position/raw/fix (sensor_msgs/msg/NavSatFix)
          /pixhawk/gpsstatus/gps1/raw (mavros_msgs/msg/GPSRAW) - fix_type 포함
    """
    # TODO: 구현
    pass


def extract_wheel_odom(reader, typestore, output_dir: Path) -> Optional[pd.DataFrame]:
    """
    Wheel Odometry 추출
    토픽: /wheel/odom (nav_msgs/msg/Odometry)
    """
    # TODO: 구현
    pass


def extract_cmd_vel(reader, typestore, output_dir: Path) -> Optional[pd.DataFrame]:
    """
    명령 속도 추출
    토픽: /cmd_vel (geometry_msgs/msg/Twist)
    """
    # TODO: 구현
    pass


def extract_imu(reader, typestore, output_dir: Path) -> Optional[pd.DataFrame]:
    """
    IMU 데이터 추출
    토픽: /imu (sensor_msgs/msg/Imu)
    """
    # TODO: 구현
    pass


def process_bag(bag_path: Path, output_dir: Path) -> Dict[str, Any]:
    """단일 bag 처리"""
    if not HAVE_ROSBAGS:
        raise RuntimeError("rosbags package not installed")

    print(f"Processing: {bag_path.name}")
    output_dir.mkdir(parents=True, exist_ok=True)

    typestore = get_typestore(Stores.ROS2_HUMBLE)

    results = {}
    with Reader(bag_path) as reader:
        # 각 토픽 추출
        results['gnss_f9p'] = extract_gnss_f9p(reader, typestore, output_dir)
        results['gnss_pixhawk'] = extract_gnss_pixhawk(reader, typestore, output_dir)
        results['wheel_odom'] = extract_wheel_odom(reader, typestore, output_dir)
        results['cmd_vel'] = extract_cmd_vel(reader, typestore, output_dir)
        results['imu'] = extract_imu(reader, typestore, output_dir)

    # 추출 정보 저장
    info = {
        'bag_name': bag_path.name,
        'topics_extracted': [k for k, v in results.items() if v is not None],
        'topics_missing': [k for k, v in results.items() if v is None],
    }
    with open(output_dir / "extraction_info.json", 'w') as f:
        json.dump(info, f, indent=2)

    return results


def process_all_bags():
    """모든 bag 처리"""
    bag_dirs = [d for d in RAW_BAGS_DIR.iterdir()
                if d.is_dir() and d.name.endswith('.bag')]

    print(f"Found {len(bag_dirs)} bags to process")

    for bag_dir in sorted(bag_dirs):
        output_dir = PROCESSED_DIR / bag_dir.stem
        try:
            process_bag(bag_dir, output_dir)
        except Exception as e:
            print(f"  Error: {e}")


def main():
    parser = argparse.ArgumentParser(description="ROS2 Bag → CSV 변환")
    parser.add_argument("--input", "-i", type=Path, help="Input bag directory")
    parser.add_argument("--output", "-o", type=Path, help="Output directory")
    parser.add_argument("--all", action="store_true", help="Process all bags")
    args = parser.parse_args()

    if args.all:
        process_all_bags()
    elif args.input:
        output_dir = args.output or (PROCESSED_DIR / args.input.stem)
        process_bag(args.input, output_dir)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
