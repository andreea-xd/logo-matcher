"""
Dataset exploration script for logos_snappy.parquet
"""
import pandas as pd
import os

def explore_dataset(parquet_path: str):
    """
    Explore the parquet dataset and display key statistics

    Args:
        parquet_path: Path to the parquet file
    """
    print("=" * 80)
    print("LOGO DATASET EXPLORATION")
    print("=" * 80)

    # Check if file exists
    if not os.path.exists(parquet_path):
        print(f"Error: File not found at {parquet_path}")
        return None

    # Read the parquet file
    print(f"\nReading parquet file from: {parquet_path}")
    df = pd.read_parquet(parquet_path)

    # Basic statistics
    print(f"\n{'DATASET STATISTICS':-^80}")
    print(f"Number of rows: {len(df):,}")
    print(f"Number of columns: {len(df.columns)}")
    print(f"Memory usage: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")

    # Column information
    print(f"\n{'COLUMN INFORMATION':-^80}")
    print(f"{'Column Name':<30} {'Data Type':<20} {'Non-Null Count':<15}")
    print("-" * 80)
    for col in df.columns:
        non_null = df[col].notna().sum()
        print(f"{col:<30} {str(df[col].dtype):<20} {non_null:,}")

    # Data types summary
    print(f"\n{'DATA TYPES SUMMARY':-^80}")
    print(df.dtypes.value_counts())

    # Check for missing values
    print(f"\n{'MISSING VALUES':-^80}")
    missing = df.isnull().sum()
    if missing.any():
        missing_pct = (missing / len(df) * 100).round(2)
        missing_df = pd.DataFrame({
            'Missing Count': missing[missing > 0],
            'Percentage': missing_pct[missing > 0]
        })
        print(missing_df)
    else:
        print("No missing values found!")

    # Display first 10 examples
    print(f"\n{'FIRST 10 EXAMPLES':-^80}")
    print(df.head(10).to_string())

    # Additional statistics for numeric columns
    numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
    if len(numeric_cols) > 0:
        print(f"\n{'NUMERIC COLUMNS STATISTICS':-^80}")
        print(df[numeric_cols].describe())

    # Value counts for object/string columns (first 5 unique values)
    object_cols = df.select_dtypes(include=['object', 'string']).columns
    if len(object_cols) > 0:
        print(f"\n{'SAMPLE VALUES FROM TEXT COLUMNS':-^80}")
        for col in object_cols[:3]:  # Show first 3 text columns
            print(f"\n{col}:")
            print(f"  Unique values: {df[col].nunique():,}")
            print(f"  Top 5 values:")
            value_counts = df[col].value_counts().head(5)
            for val, count in value_counts.items():
                val_str = str(val)[:50]  # Truncate long values
                print(f"    {val_str}: {count}")

    return df


def save_as_csv(df, output_path: str):
    """
    Save the dataframe as CSV backup

    Args:
        df: pandas DataFrame
        output_path: Path to save CSV file
    """
    print(f"\n{'SAVING CSV BACKUP':-^80}")
    df.to_csv(output_path, index=False)
    file_size = os.path.getsize(output_path) / 1024**2
    print(f"CSV saved to: {output_path}")
    print(f"File size: {file_size:.2f} MB")


if __name__ == "__main__":
    # File paths
    parquet_file = "logos.snappy.parquet"
    csv_output = "data/logos_snappy.csv"

    # Explore the dataset
    df = explore_dataset(parquet_file)

    if df is not None:
        # Save as CSV
        save_as_csv(df, csv_output)
        print(f"\n{'EXPLORATION COMPLETE':-^80}")
