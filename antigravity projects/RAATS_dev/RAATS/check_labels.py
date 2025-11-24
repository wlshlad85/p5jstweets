import pandas as pd

df = pd.read_csv('data/labels_bootstrap_v1.csv')
print("Label Distribution After Threshold Adjustment:")
print("=" * 60)
print(f"Total labels: {len(df)}\n")

counts = df['regime'].value_counts()
pcts = df['regime'].value_counts(normalize=True) * 100

for regime in counts.index:
    print(f"{regime:20s}: {counts[regime]:5d} ({pcts[regime]:5.1f}%)")

print("\n" + "=" * 60)
