
from pathlib import Path
import json
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    roc_auc_score,
)

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_FILE = PROJECT_ROOT / "DATA" / "prepared_student_data.csv"
MODEL_FILE = PROJECT_ROOT / "MODELS" / "dropout_model.joblib"
OUTPUT_FILE = PROJECT_ROOT / "MODELS" / "threshold_analysis.json"

RANDOM_STATE = 42
TEST_SIZE = 0.20
VALIDATION_SIZE = 0.20

# Thresholds to compare.
THRESHOLDS = [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60]


def evaluate_threshold(y_true, probabilities, threshold):
    predictions = (probabilities >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true, predictions, labels=[0, 1]
    ).ravel()

    return {
        "threshold": threshold,
        "accuracy": float(accuracy_score(y_true, predictions)),
        "dropout_precision": float(
            precision_score(y_true, predictions, zero_division=0)
        ),
        "dropout_recall": float(
            recall_score(y_true, predictions, zero_division=0)
        ),
        "dropout_f1": float(
            f1_score(y_true, predictions, zero_division=0)
        ),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
    }


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    if not MODEL_FILE.exists():
        raise FileNotFoundError(f"Model not found: {MODEL_FILE}")

    df = pd.read_csv(DATA_FILE)
    X = df.drop(columns=["Target", "Dropout_binary"])
    y = df["Dropout_binary"].astype(int)

    # Reproduce the same initial split used in model comparison.
    X_development, X_test, y_development, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    # Split the development portion into training and validation.
    X_train, X_validation, y_train, y_validation = train_test_split(
        X_development,
        y_development,
        test_size=VALIDATION_SIZE,
        random_state=RANDOM_STATE,
        stratify=y_development,
    )

    # Train a fresh model using only the training subset.
    # Keep the existing feature preprocessing and model settings.
    existing_model = joblib.load(MODEL_FILE)

    # Clone the pipeline to avoid altering the saved baseline.
    from sklearn.base import clone
    model = clone(existing_model)

    print("Training model on training subset...")
    model.fit(X_train, y_train)

    validation_probabilities = model.predict_proba(
        X_validation
    )[:, 1]

    validation_auc = roc_auc_score(
        y_validation, validation_probabilities
    )

    results = [
        evaluate_threshold(
            y_validation,
            validation_probabilities,
            threshold,
        )
        for threshold in THRESHOLDS
    ]

    # Select the threshold with the highest validation F1-score.
    # If tied, prefer higher recall.
    best = max(
        results,
        key=lambda item: (
            item["dropout_f1"],
            item["dropout_recall"],
        ),
    )

    print("\nVALIDATION SET")
    print("-" * 75)
    print("Training records:", len(X_train))
    print("Validation records:", len(X_validation))
    print("Reserved final test records:", len(X_test))
    print(f"Validation ROC-AUC: {validation_auc:.4f}")

    print("\nTHRESHOLD RESULTS")
    print("-" * 100)
    print(
        f"{'Threshold':>9} {'Accuracy':>10} {'Precision':>11} "
        f"{'Recall':>9} {'F1':>9} {'FP':>7} {'FN':>7}"
    )

    for item in results:
        print(
            f"{item['threshold']:>9.2f} "
            f"{item['accuracy']:>10.4f} "
            f"{item['dropout_precision']:>11.4f} "
            f"{item['dropout_recall']:>9.4f} "
            f"{item['dropout_f1']:>9.4f} "
            f"{item['false_positives']:>7} "
            f"{item['false_negatives']:>7}"
        )

    print("\nSELECTED VALIDATION THRESHOLD")
    print("-" * 40)
    print("Threshold:", best["threshold"])
    print(f"Dropout precision: {best['dropout_precision']:.4f}")
    print(f"Dropout recall:    {best['dropout_recall']:.4f}")
    print(f"Dropout F1-score:  {best['dropout_f1']:.4f}")
    print("False alerts:", best["false_positives"])
    print("Missed dropouts:", best["false_negatives"])

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    output = {
        "selection_rule": "Highest validation F1-score; ties prefer higher recall",
        "validation_roc_auc": float(validation_auc),
        "thresholds_evaluated": results,
        "selected_threshold": best["threshold"],
        "selected_validation_metrics": best,
        "final_test_used_for_selection": False,
        "note": (
            "The reserved final test set was not used to choose "
            "the threshold. Evaluate the chosen threshold on it only "
            "after the threshold has been finalized."
        ),
    }

    OUTPUT_FILE.write_text(
        json.dumps(output, indent=2),
        encoding="utf-8",
    )

    print("\nSaved analysis to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
