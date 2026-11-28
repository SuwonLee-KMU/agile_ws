#!/usr/bin/env python3
"""
Ohcoach Cell FTG → CSV 변환 스크립트

Usage:
    python ftg_to_csv.py --input <ftg_file> --output <output_dir>
    python ftg_to_csv.py --all

Requirements:
    - ohcoach-cell-tools 패키지가 Python path에 있어야 함
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
RAW_BAGS_DIR = PROJECT_ROOT / "data" / "raw_bags"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed_csv" / "ohcoach"

# ohcoach-cell-tools 경로 추가 (필요시 수정)
OHCOACH_TOOLS_PATH = PROJECT_ROOT.parent / "ohcoach-cell-tools"
if OHCOACH_TOOLS_PATH.exists():
    sys.path.insert(0, str(OHCOACH_TOOLS_PATH))

# ohcoach-cell-tools 임포트 시도
try:
    from ohcoach_cell_tools.ftg_parser import FtgParser
    from ohcoach_cell_tools.constants import GPS_EXPORT_COLUMNS
    HAVE_OHCOACH_TOOLS = True
except ImportError:
    HAVE_OHCOACH_TOOLS = False
    print("Warning: ohcoach-cell-tools not found.")
    print(f"  Searched in: {OHCOACH_TOOLS_PATH}")
    print("  Please install or set correct path.")


def parse_ftg(ftg_path: Path, output_dir: Path) -> Optional[pd.DataFrame]:
    """
    FTG 파일 파싱 및 CSV 저장

    Args:
        ftg_path: 입력 FTG 파일 경로
        output_dir: 출력 디렉토리

    Returns:
        GPS 데이터 DataFrame (없으면 None)
    """
    if not HAVE_OHCOACH_TOOLS:
        print(f"  Skipping {ftg_path.name}: ohcoach-cell-tools not available")
        return None

    print(f"Processing: {ftg_path.name}")
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # FTG 파싱
        parser = FtgParser(str(ftg_path))
        parser.parse()

        # GPS 데이터 추출
        gps_df = parser.to_dataframe(
            columns=GPS_EXPORT_COLUMNS,
            msg_type='gps'
        )

        if gps_df.empty:
            print(f"  Warning: No GPS data found")
            return None

        print(f"  Found {len(gps_df)} GPS records")

        # 타임스탬프 변환 (datetime → epoch seconds)
        if 'datetime' in gps_df.columns:
            gps_df['ts_sec'] = gps_df['datetime'].apply(
                lambda x: x.timestamp() if pd.notna(x) else None
            )
            # datetime을 문자열로 변환 (CSV 저장용)
            gps_df['datetime_str'] = gps_df['datetime'].astype(str)

        # pos_mode → fix_flag 매핑
        pos_mode_to_fix = {
            'N': 'N',   # No fix
            'A': '3D',  # Autonomous (3D fix)
            'D': 'D',   # Differential GPS
        }
        if 'pos_mode' in gps_df.columns:
            gps_df['fix_flag'] = gps_df['pos_mode'].map(pos_mode_to_fix).fillna('N')

        # 컬럼 이름 통일 (다른 수신기와 일관성 유지)
        column_mapping = {
            'latitude': 'lat',
            'longitude': 'lon',
            'height': 'alt',
            'h_acc': 'h_accuracy',
            'v_acc': 'v_accuracy',
            'navigation_satellites': 'num_satellites'
        }
        gps_df = gps_df.rename(columns={
            k: v for k, v in column_mapping.items() if k in gps_df.columns
        })

        # 출력 컬럼 정의
        output_columns = [
            'ts_sec', 'datetime_str',
            'lat', 'lon', 'alt',
            'speed',
            'h_accuracy', 'v_accuracy',
            'num_satellites',
            'pos_mode', 'fix_flag'
        ]
        # 존재하는 컬럼만 선택
        output_columns = [c for c in output_columns if c in gps_df.columns]

        # CSV 저장
        output_path = output_dir / "gnss_ohcoach.csv"
        gps_df[output_columns].to_csv(output_path, index=False)
        print(f"  Saved: {output_path}")

        return gps_df

    except Exception as e:
        print(f"  Error parsing FTG: {e}")
        return None


def process_all_ftg():
    """모든 FTG 파일 처리"""
    ftg_files = list(RAW_BAGS_DIR.glob("*.ftg"))

    if not ftg_files:
        print(f"No FTG files found in {RAW_BAGS_DIR}")
        return

    print(f"Found {len(ftg_files)} FTG files to process")

    for ftg_path in sorted(ftg_files):
        # 날짜 추출 (CELLDATA_26_0107.ftg → 26_0107)
        date_str = ftg_path.stem.replace("CELLDATA_", "")
        output_dir = PROCESSED_DIR / date_str

        try:
            parse_ftg(ftg_path, output_dir)
        except Exception as e:
            print(f"  Error: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Ohcoach Cell FTG → CSV 변환",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python ftg_to_csv.py --all
    python ftg_to_csv.py -i data/raw_bags/CELLDATA_26_0107.ftg -o data/processed_csv/ohcoach/26_0107
        """
    )
    parser.add_argument("--input", "-i", type=Path, help="Input FTG file")
    parser.add_argument("--output", "-o", type=Path, help="Output directory")
    parser.add_argument("--all", action="store_true", help="Process all FTG files")
    args = parser.parse_args()

    if args.all:
        process_all_ftg()
    elif args.input:
        if not args.input.exists():
            print(f"Error: File not found: {args.input}")
            sys.exit(1)
        output_dir = args.output or (PROCESSED_DIR / args.input.stem.replace("CELLDATA_", ""))
        parse_ftg(args.input, output_dir)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
