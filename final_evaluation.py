
from pathlib import Path
import json
import joblib
import pandas as pd

from sklearn.base import clone
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report,
)

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_FILE = PROJECT_ROOT / "DATA" / "prepared_student_data.csv"
MODEL_FILE = PROJECT_ROOT / "MODELS" / "dropout_model.joblib"
THRESHOLD_FILE = PROJECT_ROOT / "MODELS" / "threshold_analysis.json"
OUTPUT_FILE = PROJECT_ROOT / "MODELS" / "final_evaluation.json"

RANDOM_STATE = 42
TEST_SIZE = 0.20
VALIDATION_SIZE = 0.20


def main():
    df = pd.read_csv(DATA_FILE)
    X = df.drop(columns=["Target", "Dropout_binary"])
    y = df["Dropout_binary"].astype(int)

    # Recreate the original reserved test set.
    X_development, X_test, y_development, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    # Recreate the training subset used during threshold analysis.
    X_train, _, y_train, _ = train_test_split(
        X_development,
        y_development,
        test_size=VALIDATION_SIZE,
        random_state=RANDOM_STATE,
        stratify=y_development,
    )

    # Read the threshold chosen using validation data only.
    threshold_info = json.loads(
        THRESHOLD_FILE.read_text(encoding="utf-8")
    )
    threshold = float(threshold_info["selected_threshold"])

    # Train a fresh copy using the training subset only.
    baseline = joblib.load(MODEL_FILE)
    model = clone(baseline)
    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_test, predictions, labels=[0, 1]
    ).ravel()

    results = {
        "model": "Logistic Regression",
        "threshold": threshold,
        "test_records": int(len(X_test)),
        "accuracy": float(accuracy_score(y_test, predictions)),
        "dropout_precision": float(
            precision_score(y_test, predictions, zero_division=0)
        ),
        "dropout_recall": float(
            recall_score(y_test, predictions, zero_division=0)
        ),
        "dropout_f1": float(
            f1_score(y_test, predictions, zero_division=0)
        ),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
        "classification_report": classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=["Not recorded as dropout", "Dropout"],
            output_dict=True,
            zero_division=0,
        ),
        "note": (
            "The threshold was selected on validation data. "
            "These results evaluate that threshold on the reserved "
            "test set. The model was fitted on the training subset."
        ),
    }

    OUTPUT_FILE.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print("FINAL HELD-OUT TEST EVALUATION")
    print("-" * 45)
    print("Threshold:", threshold)
    print("Test records:", len(X_test))
    print(f"Accuracy:         {results['accuracy']:.4f}")
    print(f"Dropout precision:{results['dropout_precision']:.4f}")
    print(f"Dropout recall:   {results['dropout_recall']:.4f}")
    print(f"Dropout F1-score: {results['dropout_f1']:.4f}")
    print(f"ROC-AUC:          {results['roc_auc']:.4f}")
    print("\nConfusion matrix (rows=actual, columns=predicted):")
    print(results["confusion_matrix"])
    print("\nClassification report:")
    print(classification_report(
        y_test,
        predictions,
        labels=[0, 1],
        target_names=["Not recorded as dropout", "Dropout"],
        zero_division=0,
    ))
    print("\nSaved results to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
