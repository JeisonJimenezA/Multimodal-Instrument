"""
Generate Multimodal Quality Metrics Report
==========================================

This script generates a comprehensive metrics report for technical validation.

Usage:
    python generate_report.py --data_dir data/ --output metrics_report.xlsx

Optional:
    --manual_transcripts_dir manual_transcripts/

Output:
    Excel file with multiple sheets:
    - Raw_Data: All metrics for each recording
    - Summary_Statistics: Mean ± SD aggregated by metric
    - By_Participant: Metrics aggregated per participant
    - By_Recording: Metrics aggregated per recording (Q01-Q04)

Author: Jeison Jimenez
Date: February 2026
"""

import argparse
import pandas as pd
import numpy as np
from pathlib import Path
from metrics import MultimodalMetricsCalculator


def calculate_summary_statistics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate summary statistics (mean ± SD) for all metrics.
    
    Args:
        df: DataFrame with raw metrics
        
    Returns:
        DataFrame with summary statistics
    """
    # Metrics columns (exclude identifiers)
    metric_cols = [col for col in df.columns if col not in ['participant', 'recording']]
    
    summary_data = []
    
    for col in metric_cols:
        if df[col].dtype in [np.float64, np.int64]:
            mean_val = df[col].mean()
            std_val = df[col].std()
            min_val = df[col].min()
            max_val = df[col].max()
            
            summary_data.append({
                'Metric': col,
                'Mean': round(mean_val, 2) if not pd.isna(mean_val) else None,
                'SD': round(std_val, 2) if not pd.isna(std_val) else None,
                'Min': round(min_val, 2) if not pd.isna(min_val) else None,
                'Max': round(max_val, 2) if not pd.isna(max_val) else None,
                'N': df[col].notna().sum()
            })
    
    return pd.DataFrame(summary_data)


def aggregate_by_participant(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate metrics by participant (average across recordings).
    
    Args:
        df: DataFrame with raw metrics
        
    Returns:
        DataFrame with participant-level aggregates
    """
    # Identify columns to aggregate
    metric_cols = [col for col in df.columns if col not in ['participant', 'recording']]
    
    # Separate numeric and categorical columns
    numeric_cols = df[metric_cols].select_dtypes(include=['number']).columns.tolist()
    categorical_cols = df[metric_cols].select_dtypes(include=['object', 'category']).columns.tolist()
    
    # Create aggregation dictionary
    agg_dict = {}
    
    # Numeric columns: calculate mean
    for col in numeric_cols:
        agg_dict[col] = 'mean'
    
    # Categorical columns: use mode (most common value)
    for col in categorical_cols:
        agg_dict[col] = pd.Series.mode
    
    # Group and aggregate
    df_agg = df.groupby('participant').agg(agg_dict).reset_index()
    
    # Handle mode results (mode returns a Series, we want the first value)
    for col in categorical_cols:
        df_agg[col] = df_agg[col].apply(lambda x: x[0] if len(x) > 0 else None)
    
    return df_agg




def aggregate_by_recording(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate metrics by recording number (average across participants).
    
    Args:
        df: DataFrame with raw metrics
        
    Returns:
        DataFrame with recording-level aggregates
    """
    # Identify columns to aggregate
    metric_cols = [col for col in df.columns if col not in ['participant', 'recording']]
    
    # Separate numeric and categorical columns
    numeric_cols = df[metric_cols].select_dtypes(include=['number']).columns.tolist()
    categorical_cols = df[metric_cols].select_dtypes(include=['object', 'category']).columns.tolist()
    
    # Create aggregation dictionary
    agg_dict = {}
    
    # Numeric columns: calculate mean
    for col in numeric_cols:
        agg_dict[col] = 'mean'
    
    # Categorical columns: use mode (most common value)
    for col in categorical_cols:
        agg_dict[col] = pd.Series.mode
    
    # Group and aggregate
    df_agg = df.groupby('recording').agg(agg_dict).reset_index()
    
    # Handle mode results (mode returns a Series, we want the first value)
    for col in categorical_cols:
        df_agg[col] = df_agg[col].apply(lambda x: x[0] if len(x) > 0 else None)
    
    return df_agg


def generate_report(data_dir: str,
                   output_file: str,
                   manual_transcripts_dir: str = None):
    """
    Generate complete metrics report.
    
    Args:
        data_dir: Path to data directory
        output_file: Path to output Excel file
        manual_transcripts_dir: Optional path to manual transcriptions
    """
    print("\n" + "="*60)
    print("GENERATING MULTIMODAL QUALITY METRICS REPORT")
    print("="*60)
    
    # Initialize calculator
    calculator = MultimodalMetricsCalculator()
    
    # Analyze all participants
    df_raw = calculator.analyze_all_participants(
        data_dir=data_dir,
        manual_transcripts_dir=manual_transcripts_dir
    )
    
    # Calculate aggregates
    print("\n[INFO] Calculating summary statistics...")
    df_summary = calculate_summary_statistics(df_raw)
    
    print("[INFO] Aggregating by participant...")
    df_by_participant = aggregate_by_participant(df_raw)
    
    print("[INFO] Aggregating by recording...")
    df_by_recording = aggregate_by_recording(df_raw)
    
    # Save to Excel
    print(f"\n[INFO] Saving report to: {output_file}")
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df_raw.to_excel(writer, sheet_name='Raw_Data', index=False)
        df_summary.to_excel(writer, sheet_name='Summary_Statistics', index=False)
        df_by_participant.to_excel(writer, sheet_name='By_Participant', index=False)
        df_by_recording.to_excel(writer, sheet_name='By_Recording', index=False)
    
    print(f"\n✓ Report saved successfully!")
    print(f"\nFile: {output_file}")
    print(f"\nSheets:")
    print(f"  1. Raw_Data: {len(df_raw)} recordings")
    print(f"  2. Summary_Statistics: {len(df_summary)} metrics")
    print(f"  3. By_Participant: {len(df_by_participant)} participants")
    print(f"  4. By_Recording: {len(df_by_recording)} recording types")
    
    # Print summary
    print(f"\n" + "="*60)
    print("SUMMARY STATISTICS (Mean ± SD)")
    print("="*60)
    
    # Display key metrics
    key_metrics = [
        'snr_db',
        'vad_rate_pct',
        'face_detection_rate_pct',
        'mean_confidence',
        'au_coverage_pct',
        'wer_pct',
        'utterance_retention_pct',
        'temporal_deviation_ms'
    ]
    
    for metric in key_metrics:
        if metric in df_summary['Metric'].values:
            row = df_summary[df_summary['Metric'] == metric].iloc[0]
            mean_val = row['Mean']
            sd_val = row['SD']
            if not pd.isna(mean_val):
                print(f"{metric:30s}: {mean_val:6.2f} ± {sd_val:5.2f}")
    
    print("="*60 + "\n")


def main():
    """
    Main execution function.
    """
    parser = argparse.ArgumentParser(
        description='Generate multimodal quality metrics report for technical validation'
    )
    
    parser.add_argument(
        '--data_dir',
        type=str,
        required=True,
        help='Path to data directory containing participant folders (e.g., data/)'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        default='metrics_report.xlsx',
        help='Output Excel file path (default: metrics_report.xlsx)'
    )
    
    parser.add_argument(
        '--manual_transcripts_dir',
        type=str,
        default=None,
        help='Optional directory containing manual transcriptions for WER calculation'
    )
    
    args = parser.parse_args()
    
    # Validate data directory
    if not Path(args.data_dir).exists():
        print(f"[ERROR] Data directory not found: {args.data_dir}")
        return
    
    # Generate report
    generate_report(
        data_dir=args.data_dir,
        output_file=args.output,
        manual_transcripts_dir=args.manual_transcripts_dir
    )


if __name__ == "__main__":
    main()