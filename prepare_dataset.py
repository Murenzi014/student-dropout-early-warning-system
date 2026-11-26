
from pathlib import Path
import pandas as pd

# Project pathsPython: Select Interpreter
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = PROJECT_ROOT / "DATA"

INPUT_FILE = DATA_DIR / "uci_student_data.csv"
OUTPUT_FILE = DATA_DIR / "prepared_student_data.csv"

def main():
    # 1. Check that the original dataset exists
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {INPUT_FILE}"
        )

    # 2. Load the original UCI dataset
    df = pd.read_csv(INPUT_FILE, sep=";")

    # 3. Clean column names
    df.columns = df.columns.str.strip()

    # 4. Verify the target column
    if "Target" not in df.columns:
        raise ValueError("Target column is missing.")

    expected_labels = {"Dropout", "Graduate", "Enrolled"}
    actual_labels = set(df["Target"].dropna().unique())

    if actual_labels != expected_labels:
        raise ValueError(
            f"Unexpected target labels: {actual_labels}"
        )

    # 5. Exclude all second-semester features
    second_semester = [
        col for col in df.columns
        if "2nd sem" in col.lower()
    ]

    # 6. Select eligible input features
    feature_columns = [
        col for col in df.columns
        if col not in second_semester
        and col != "Target"
    ]

    if len(feature_columns) != 30:
        raise ValueError(
            f"Expected 30 features, found {len(feature_columns)}."
        )

    # 7. Create a binary target
    # 1 = Dropout; 0 = Graduate or Enrolled
    df["Dropout_binary"] = (
        df["Target"] == "Dropout"
    ).astype(int)

    # 8. Build the prepared dataset
    prepared = df[
        feature_columns + ["Target", "Dropout_binary"]
    ].copy()

    # 9. Validate the prepared data
    if prepared.isna().any().any():
        raise ValueError(
            "Missing values found in the prepared dataset."
        )

    if prepared.duplicated().any():
        print(
            "Warning: duplicate rows exist in the prepared data."
        )

    # 10. Save without modifying the original file
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    prepared.to_csv(OUTPUT_FILE, index=False)

    print("\nDATA PREPARATION COMPLETED")
    print("-" * 40)
    print("Original records:", len(df))
    print("Input features:", len(feature_columns))
    print("Excluded second-semester features:",
          len(second_semester))
    print("Prepared dataset shape:", prepared.shape)
    print("\nOriginal target distribution:")
    print(prepared["Target"].value_counts().to_string())
    print("\nBinary target distribution:")
    print(
        prepared["Dropout_binary"]
        .value_counts()
        .rename(index={0: "Not recorded as dropout",
                       1: "Dropout"})
        .to_string()
    )
    print("\nSaved to:", OUTPUT_FILE)

if __name__ == "__main__":
    main()
