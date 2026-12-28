from utils.data_loader import load_dataset, analyze_dataset

file_path = r"sales.csv"  # or r"D:\Data\sales.csv" if that copy exists

df = load_dataset(file_path)

print("Dataset Preview:")
print(df.head())

print("\nDataset Analysis:")
print(analyze_dataset(df))