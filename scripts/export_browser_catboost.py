"""Reproduce the learned-only optional browser CatBoost payload from pinned native artifacts.

No data collection, training, SHAP, or training-vector export. Run from repo root in
a version-matched Python environment: python -m scripts.export_browser_catboost.
Default checks the existing bundle rather than modifying the web app.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import runpy
import tempfile
from pathlib import Path

import catboost
import numpy as np
import pandas as pd
import sklearn
from catboost import Pool

from src.features.engineering import ENGINEERED_CATEGORICAL_FEATURES, ENGINEERED_NUMERIC_FEATURES
from src.inference.model_loader import load_verified_artifact_bundle

ROOT = Path(__file__).resolve().parents[1]
MODEL_SHA = "9f5a2fed042d04acef986aace1dc3cb5796ce671543f99b66c0bb5043b72e2c7"
INTERVAL_SHA = "59b957d01014d12675ad46eac5e5bb9290dd1235970ceec9903af44b86d66f5c"
SOURCE = "5210954d42c1762fb54908ce5290a0fc42bdc2fd"


def export_point(bundle):
    native = bundle.model
    districts = sorted(bundle.metadata["supported_districts"])
    btypes = sorted(bundle.metadata["supported_building_types"])
    conditions = sorted(bundle.metadata["supported_conditions"])
    # Synthetic category-complete pool supplies export hash names only; not fitted.
    rows = [
        dict(area=65.0, rooms=2, floor=4, total_floors=9, latitude=41.311081,
             longitude=69.279737, district=d, building_type=bt,
             property_type="Apartment", condition=c)
        for d, bt, c in itertools.product(districts, btypes, conditions)
    ]
    assert len(rows) == 180
    x = pd.DataFrame(rows, columns=bundle.metadata["feature_order"])
    eng = native._prepare_df(native.fe_.transform(x))
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "official_catboost.py"
        native.model_.save_model(str(path), format="python",
                                 pool=Pool(eng, cat_features=list(ENGINEERED_CATEGORICAL_FEATURES)))
        generated = runpy.run_path(str(path))
    cm = generated["catboost_model"]
    assert cm.dimension == 1 and cm.tree_count == 697 and not cm.one_hot_cat_feature_index
    keys = ("float_features_index float_feature_count cat_feature_count binary_feature_count "
            "tree_count float_feature_borders tree_depth tree_split_border tree_split_feature_index "
            "tree_split_xor_mask ctr_feature_borders leaf_values scale biases dimension").split()
    out = {k: getattr(cm, k) for k in keys}
    out.update(hashes=generated["cat_features_hashes"],
               med_area={k: float(v) for k, v in native.fe_.district_median_area_.items()},
               smear=float(native.smearing_factor_), ctr_count=cm.model_ctrs.used_model_ctrs_count)
    ctrs, tables = [], {}
    for group in cm.model_ctrs.compressed_model_ctrs:
        defs = []
        for ctr in group.model_ctrs:
            assert ctr.base_ctr_type in ("Borders", "Counter")
            definition = dict(vars(ctr))
            key = str(ctr.base_hash)
            definition["base_hash"] = key
            defs.append(definition)
            if key not in tables:
                table = cm.model_ctrs.ctr_data.learn_ctrs[ctr.base_hash]
                tables[key] = dict(idx={str(k): v for k,v in table.index_hash_viewer.items()},
                                   classes=table.target_classes_count, denom=table.counter_denominator,
                                   total=table.ctr_total)
        ctrs.append(dict(cats=group.projection.transposed_cat_feature_indexes,
                         bins=[dict(vars(v)) for v in group.projection.binarized_indexes], defs=defs))
    out.update(ctrs=ctrs,tables=tables,districts=districts,building_types=btypes,conditions=conditions)
    assert len(out["hashes"]) == 71 and len(tables) == 124 and out["ctr_count"] == 157
    return out


def export_spread(uncertainty, point):
    # Only spread model structures: never serialize kNN or support vectors.
    pipeline = uncertainty.spread_pipeline_
    fe, cast, reg = (pipeline.named_steps[k] for k in ("fe","cast","reg"))
    pre = reg._preprocessor
    cat = list(ENGINEERED_CATEGORICAL_FEATURES)
    num = list(ENGINEERED_NUMERIC_FEATURES)
    assert list(pre.feature_names_in_) == num + cat
    assert np.flatnonzero(reg.is_categorical_).tolist() == list(range(21,27))
    assert pre.output_indices_["encoder"] == slice(0,6,None)
    assert pre.output_indices_["numerical"] == slice(6,27,None)
    enc = pre.named_transformers_["encoder"]
    maps = [{str(v): i for i,v in enumerate(vals)
             if not pd.isna(v) and str(v) in cast.categories_[name]}
            for name,vals in zip(cat,enc.categories_)]
    known, fidx = reg._bin_mapper.make_known_categories_bitsets()
    assert len(reg._predictors)==120 and all(len(i)==1 for i in reg._predictors)
    trees = []
    for (t,) in reg._predictors:
        nodes=[]
        for n in t.nodes:
            if n["is_leaf"]:
                nodes.append([float(n["value"])])
            else:
                threshold=float(n["num_threshold"])
                if not math.isfinite(threshold):
                    assert threshold==float("inf") and not n["is_categorical"]
                    threshold=float(np.finfo(float).max)
                nodes.append([int(n["feature_idx"]),threshold,bool(n["missing_go_to_left"]),
                              int(n["left"]),int(n["right"]),bool(n["is_categorical"]),int(n["bitset_idx"])])
        trees.append(dict(nodes=nodes,raw_bits=t.raw_left_cat_bitsets.tolist()))
    assert set(uncertainty.quantiles_)=={"80","90"} and uncertainty.min_scale==.06
    return dict(med_area={d:float(fe.district_median_area_[d]) for d in point["districts"]},
                cat_maps=maps,baseline=float(reg._baseline_prediction.item()),
                min_scale=float(uncertainty.min_scale),
                quantiles={k:float(v) for k,v in uncertainty.quantiles_.items()},
                known_bits=known.tolist(),feature_to_known=fidx.tolist(),trees=trees)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,help="Write standalone learned-only payload; never overwrites the shipped bundle.")
    args=parser.parse_args()
    assert (catboost.__version__,sklearn.__version__)==("1.2.10","1.9.1")
    bundle=load_verified_artifact_bundle()
    assert bundle.metadata["model_version"]=="1.1.0"
    assert bundle.metadata["artifacts"]["model_sha256"]==MODEL_SHA
    assert bundle.metadata["artifacts"]["uncertainty_sha256"]==INTERVAL_SHA
    point=export_point(bundle); spread=export_spread(bundle.uncertainty,point)
    payload=dict(schema_version=1,model_version="1.1.0",source_commit=SOURCE,
                 native_model_sha256=MODEL_SHA,native_interval_sha256=INTERVAL_SHA,
                 point=point,spread=spread)
    text=json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    installed=json.loads((ROOT/"webapp"/"tashkent_bundle.json").read_text())["browser_catboost"]
    assert installed==payload, "Regenerated parameters differ; review before replacing"
    if args.output:
        assert args.output.resolve() != (ROOT/"webapp"/"tashkent_bundle.json").resolve()
        args.output.write_text(text)
    print("Verified learned-only native CatBoost and calibrated spread payload:", hashlib.sha256(text.encode()).hexdigest())

if __name__=="__main__":
    main()
