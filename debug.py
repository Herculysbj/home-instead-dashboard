import pandas as pd
import glob

# Check HITC folder files
folder = "HITC Location"
for file in glob.glob(f"{folder}/*.csv"):
    print(f"\n{file}:")
    df = pd.read_csv(file)
    print(f"Columns: {list(df.columns)}")
    print(f"First row: {df.iloc[0].to_dict()}")