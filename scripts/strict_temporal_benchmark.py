"""CPU diagnostic: select a candidate by validation only; no model publication."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.data.dataset_builder import NUMERIC_FEATURES, CATEGORICAL_FEATURES
from src.data.splitter import create_temporal_split


def main():
    root = Path(__file__).resolve().parents[1] / "data" / "processed"
    frames = [pd.read_parquet(root / f"temporal_{name}.parquet") for name in ("train","val","test")]
    tr, va, te = create_temporal_split(pd.concat(frames, ignore_index=True))
    nums, cats = list(NUMERIC_FEATURES), list(CATEGORICAL_FEATURES)
    features = nums + cats

    def preprocess():
        return ColumnTransformer([
            ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), nums),
            ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                OneHotEncoder(handle_unknown="ignore", sparse_output=False)), cats),
        ])

    candidates = {
        "ridge10": Ridge(alpha=10),
        "RF": RandomForestRegressor(n_estimators=200, min_samples_leaf=5, random_state=42, n_jobs=1),
        "HGB": HistGradientBoostingRegressor(max_iter=120, max_leaf_nodes=15, min_samples_leaf=12, random_state=42),
    }
    scores = []
    for name, estimator in candidates.items():
        model = make_pipeline(preprocess(), estimator)
        model.fit(tr[features], np.log(tr.price_usd))
        prediction = np.exp(model.predict(va[features]))
        score = mean_absolute_error(va.price_usd, prediction)
        scores.append((score, name, model))
        print(name, "validation MAE USD", round(score, 2))
    _, selected, model = min(scores, key=lambda row: row[0])
    pred = np.exp(model.predict(te[features]))
    median = tr.price_usd.median()
    print("selected by validation:", selected, "test rows:", len(te))
    print("test MAE USD:", round(mean_absolute_error(te.price_usd, pred), 2))
    print("test median baseline MAE USD:", round(mean_absolute_error(te.price_usd, np.repeat(median, len(te))), 2))
    print("test MdAPE:", round(np.median(abs(te.price_usd - pred) / te.price_usd) * 100, 2), "%")
    # This is historical diagnostic data already evaluated by previous experiments,
    # not a fresh untouched benchmark. Do not publish or replace production weights.


if __name__ == "__main__":
    main()
