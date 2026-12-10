"""Quick dataset inspection for CreditSentinel.
Usage: python ml/inspect_dataset.py data/transactions.csv --target Class
"""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", help="Path to CSV dataset")
    parser.add_argument("--target", default="Class", help="Label column name")
    args = parser.parse_args()

    path = Path(args.csv_path)
    if not path.exists():
        raise SystemExit(f"File not found: {path}")

    df = pd.read_csv(path)
    print("\n=== DATASET OVERVIEW ===")
    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns):,}")
    print("\nColumns:")
    print(df.columns.tolist())
    print("\nFirst five rows:")
    print(df.head().to_string())
    print("\nMissing values (top 20):")
    print(df.isna().sum().sort_values(ascending=False).head(20).to_string())

    if args.target not in df.columns:
        print(f"\nTarget '{args.target}' not found. Set --target to one of the listed columns.")
        return

    print(f"\nLabel counts for '{args.target}':")
    counts = df[args.target].value_counts(dropna=False)
    print(counts.to_string())
    print("\nLabel percentages:")
    print((df[args.target].value_counts(normalize=True, dropna=False) * 100).round(4).to_string())

    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)
    ax = counts.plot(kind="bar", rot=0, title=f"Label distribution: {args.target}")
    ax.set_xlabel(args.target)
    ax.set_ylabel("Number of transactions")
    plt.tight_layout()
    chart_path = out_dir / "label_distribution.png"
    plt.savefig(chart_path, dpi=160)
    print(f"\nSaved chart to: {chart_path.resolve()}")

if __name__ == "__main__":
    main()
