
from pathlib import Path
import json
import joblib
import pandas as pd

from sklearn.base import clone
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_FILE = PROJECT_ROOT / "DATA" / "prepared_student_data.csv"
MODEL_FILE = PROJECT_ROOT / "MODELS" / "dropout_model.joblib"
THRESHOLD_FILE = PROJECT_ROOT / "MODELS" / "threshold_analysis.json"

OUTPUT_MODEL = PROJECT_ROOT / "MODELS" / "deployment_model.joblib"
OUTPUT_CONFIG = PROJECT_ROOT / "MODELS" / "deployment_config.json"

RANDOM_STATE = 42
TEST_SIZE = 0.20
VALIDATION_SIZE = 0.20


def main():
    df = pd.read_csv(DATA_FILE)

    X = df.drop(columns=["Target", "Dropout_binary"])
    y = df["Dropout_binary"].astype(int)

    # Recreate the same reserved test split.
    X_development, _, y_development, _ = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    # Separate training and validation records.
    X_train, X_validation, y_train, y_validation = train_test_split(
        X_development,
        y_development,
        test_size=VALIDATION_SIZE,
        random_state=RANDOM_STATE,
        stratify=y_development,
    )

    # Combine development data after threshold selection.
    X_final = pd.concat([X_train, X_validation])
    y_final = pd.concat([y_train, y_validation])

    threshold_info = json.loads(
        THRESHOLD_FILE.read_text(encoding="utf-8")
    )
    threshold = float(threshold_info["selected_threshold"])

    # Refit the selected model on all development records.
    baseline = joblib.load(MODEL_FILE)
    final_model = clone(baseline)
    final_model.fit(X_final, y_final)

    # Save the model separately from the original evaluation model.
    joblib.dump(final_model, OUTPUT_MODEL)

    config = {
        "model_name": "Logistic Regression",
        "target_name": "Dropout_binary",
        "positive_class": 1,
        "negative_class": 0,
        "classification_threshold": threshold,
        "feature_columns": list(X.columns),
        "categorical_features": list(
            final_model.named_steps["preprocessor"]
            .transformers_[0][2]
        ),
        "numerical_features": list(
            final_model.named_steps["preprocessor"]
            .transformers_[1][2]
        ),
        "training_records": int(len(X_final)),
        "reserved_test_records": 885,
        "dataset": "UCI Predict Students' Dropout and Academic Success",
        "warning": (
            "A dropout risk prediction is a decision-support signal, "
            "not a certainty. Validate performance before real-world use."
        ),
    }

    OUTPUT_CONFIG.write_text(
        json.dumps(config, indent=2),
        encoding="utf-8",
    )

    # Verify that the saved artifact can be loaded and used.
    loaded_model = joblib.load(OUTPUT_MODEL)
    sample = X.head(3)
    sample_probabilities = loaded_model.predict_proba(sample)[:, 1]

    print("DEPLOYMENT MODEL CREATED SUCCESSFULLY")
    print("-" * 45)
    print("Development records used:", len(X_final))
    print("Reserved test records kept separate:", 885)
    print("Classification threshold:", threshold)
    print("Features expected:", len(X.columns))
    print("Model saved to:", OUTPUT_MODEL)
    print("Configuration saved to:", OUTPUT_CONFIG)
    print("Sample dropout probabilities:")
    print(sample_probabilities.round(4))


if __name__ == "__main__":
    main()
