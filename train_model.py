
from pathlib import Path
import json
import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# --------------------------------------------------
# 1. Project paths and reproducibility
# --------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATA_FILE = PROJECT_ROOT / "DATA" / "prepared_student_data.csv"
MODEL_DIR = PROJECT_ROOT / "MODELS"
MODEL_FILE = MODEL_DIR / "dropout_model.joblib"
METRICS_FILE = MODEL_DIR / "evaluation_metrics.json"

RANDOM_STATE = 42
TEST_SIZE = 0.20


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Prepared dataset not found: {DATA_FILE}"
        )

    df = pd.read_csv(DATA_FILE)

    # Exclude both target columns from model inputs.
    # The original Target would leak the answer.
    X = df.drop(columns=["Target", "Dropout_binary"])
    y = df["Dropout_binary"].astype(int)

    # Categorical codes represent categories, not continuous amounts.
    categorical_columns = [
        "Marital status",
        "Application mode",
        "Application order",
        "Course",
        "Daytime/evening attendance",
        "Previous qualification",
        "Nacionality",
        "Mother's qualification",
        "Father's qualification",
        "Mother's occupation",
        "Father's occupation",
        "Displaced",
        "Educational special needs",
        "Debtor",
        "Tuition fees up to date",
        "Gender",
        "Scholarship holder",
        "International",
    ]

    numerical_columns = [
        column for column in X.columns
        if column not in categorical_columns
    ]

    # Check that all columns are accounted for.
    if set(categorical_columns + numerical_columns) != set(X.columns):
        raise ValueError("Feature classification does not match dataset.")

    # Preprocessing for categorical and numerical features.
    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    numerical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    preprocessor = ColumnTransformer([
        ("categorical", categorical_pipeline, categorical_columns),
        ("numerical", numerical_pipeline, numerical_columns),
    ])

    # Baseline model.
    model = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=RANDOM_STATE,
        )),
    ])

    # Keep the class proportions similar in both subsets.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    print("DATA SPLIT")
    print("-" * 40)
    print("Total records:", len(df))
    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))
    print("Categorical features:", len(categorical_columns))
    print("Numerical features:", len(numerical_columns))

    # Fit only on training data.
    print("\nTraining Logistic Regression...")
    model.fit(X_train, y_train)

    # Evaluate on the held-out test data.
    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, predictions)
    roc_auc = roc_auc_score(y_test, probabilities)
    matrix = confusion_matrix(
        y_test, predictions, labels=[0, 1]
    )
    report = classification_report(
        y_test,
        predictions,
        labels=[0, 1],
        target_names=["Not recorded as dropout", "Dropout"],
        output_dict=True,
        zero_division=0,
    )

    print("\nEVALUATION RESULTS")
    print("-" * 40)
    print(f"Accuracy: {accuracy:.4f}")
    print(f"ROC-AUC:  {roc_auc:.4f}")
    print("\nClassification report:")
    print(classification_report(
        y_test,
        predictions,
        labels=[0, 1],
        target_names=["Not recorded as dropout", "Dropout"],
        zero_division=0,
    ))
    print("Confusion matrix (rows=actual, columns=predicted):")
    print(matrix)

    # Save model and evaluation results.
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_FILE)

    metrics = {
        "model": "Logistic Regression",
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "records": int(len(df)),
        "training_records": int(len(X_train)),
        "testing_records": int(len(X_test)),
        "accuracy": float(accuracy),
        "roc_auc": float(roc_auc),
        "confusion_matrix_labels": [
            "Not recorded as dropout",
            "Dropout",
        ],
        "confusion_matrix": matrix.tolist(),
        "classification_report": report,
        "feature_columns": X.columns.tolist(),
    }

    METRICS_FILE.write_text(
        json.dumps(metrics, indent=2),
        encoding="utf-8",
    )

    print("\nSAVED FILES")
    print("-" * 40)
    print("Model:", MODEL_FILE)
    print("Metrics:", METRICS_FILE)


if __name__ == "__main__":
    main()
