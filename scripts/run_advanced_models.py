"""Execute Phase 8 advanced models and build executed notebooks 02 and 04."""

from __future__ import annotations

import json

import nbformat
from nbclient import NotebookClient

from src.config import PROJECT_ROOT
from src.models.advanced import train_and_compare_advanced_models


def _exec_nb(nb: nbformat.NotebookNode, path_rel: str) -> None:
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb_path = PROJECT_ROOT / path_rel
    NotebookClient(
        nb,
        timeout=180,
        kernel_name="python3",
        resources={"metadata": {"path": str(PROJECT_ROOT)}},
    ).execute()
    nbformat.write(nb, nb_path)


def main() -> None:
    summary = train_and_compare_advanced_models()

    # Build & execute 02_feature_engineering.ipynb
    nb_fe = nbformat.v4.new_notebook()
    nb_fe.cells = [
        nbformat.v4.new_markdown_cell(
            "# 02 — Leakage-Free Feature Engineering\n\n"
            "Demonstrates `TashkentFeatureEngineer` fit exclusively on `train.parquet`, generating 27 spatial, "
            "structural, floor-position, missingness-indicator, and categorical interaction features."
        ),
        nbformat.v4.new_code_cell(
            "import pandas as pd\n"
            "from src.config import PROCESSED_DATA_DIR\n"
            "from src.data.dataset_builder import MODEL_FEATURES\n"
            "from src.features.engineering import TashkentFeatureEngineer\n\n"
            "train_df = pd.read_parquet(PROCESSED_DATA_DIR / 'train.parquet')\n"
            "val_df = pd.read_parquet(PROCESSED_DATA_DIR / 'val.parquet')\n"
            "fe = TashkentFeatureEngineer(include_interactions=True)\n"
            "X_tr_eng = fe.fit_transform(train_df[list(MODEL_FEATURES)])\n"
            "X_va_eng = fe.transform(val_df[list(MODEL_FEATURES)])\n"
            "print('Engineered shape (train / val):', X_tr_eng.shape, X_va_eng.shape)\n"
            "print('Engineered columns:', list(X_tr_eng.columns))\n"
            "X_tr_eng.head(6)"
        ),
    ]
    _exec_nb(nb_fe, "notebooks/02_feature_engineering.ipynb")

    # Build & execute 04_advanced_models.ipynb
    nb_adv = nbformat.v4.new_notebook()
    nb_adv.cells = [
        nbformat.v4.new_markdown_cell(
            "# 04 — Advanced Nonlinear Model Training & Comparison\n\n"
            "Compares `Random Forest`, `HistGradientBoosting`, `XGBoost`, and `CatBoost` (native categoricals + inner early stopping) "
            "using 5-fold `StratifiedGroupKFold` OOF and `val.parquet`."
        ),
        nbformat.v4.new_code_cell(
            "import json\nimport pandas as pd\nfrom IPython.display import Image, display\n"
            "from src.config import DATA_REPORTS_DIR, FIGURES_DIR\n\n"
            "adv = json.loads((DATA_REPORTS_DIR / 'advanced_models_results.json').read_text())\n"
            "rows = [{\n"
            "    'model': r['model_name'],\n"
            "    'cv_mae_usd': r['cv_metrics']['mae_usd'],\n"
            "    'cv_r2': r['cv_metrics']['r2'],\n"
            "    'val_mae_usd': r['val_metrics']['mae_usd'],\n"
            "    'val_rmse_usd': r['val_metrics']['rmse_usd'],\n"
            "    'val_r2': r['val_metrics']['r2'],\n"
            "    'val_mape_pct': r['val_metrics']['mape_pct'],\n"
            "    'val_within_15pct': r['val_metrics']['within_15pct'],\n"
            "    'fit_sec': r['fit_duration_sec'],\n"
            "} for r in adv['results']]\n"
            "pd.DataFrame(rows)"
        ),
        nbformat.v4.new_code_cell(
            "display(Image(filename=str(FIGURES_DIR / 'advanced' / '01_model_comparison_mae_r2.png'), width=900))"
        ),
    ]
    _exec_nb(nb_adv, "notebooks/04_advanced_models.ipynb")

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
