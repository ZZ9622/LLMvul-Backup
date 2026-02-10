import os, json, pandas as pd, numpy as np, matplotlib.pyplot as plt

PATH_JSON = "/home/chun7871/lu2025-17-14/chun7871/analysis/analysis_20250826_002138.json"
OUTDIR = "/home/chun7871/lu2025-17-14/chun7871/out_ct"

os.makedirs(OUTDIR, exist_ok=True)

def load_json(path):
    with open(path, "r") as f:
        return json.load(f)

def safe_get_probs(entry):
    for key in ["probs", "probabilities", "topk_probs"]:
        probs = entry.get(key)
        if isinstance(probs, list) and all(isinstance(x, (int, float)) for x in probs):
            return probs
    return []

def build_prediction_df(prediction_analysis):
    rows = []
    if isinstance(prediction_analysis, list):
        for pos, pa in enumerate(prediction_analysis):
            probs = safe_get_probs(pa)
            if probs:
                probs_sorted = sorted(probs, reverse=True)
                p1 = float(probs_sorted[0])
                p2 = float(probs_sorted[1]) if len(probs_sorted) > 1 else None
            else:
                p1, p2 = None, None
            rows.append({
                "position": pos,
                "top1_prob": p1,
                "margin": (p1 - p2) if (p1 is not None and p2 is not None) else None,
                "entropy": pa.get("entropy")
            })
    return pd.DataFrame(rows)

def parse_feature_string(s):
    try:
        left = s.split("tensor([", 1)[1]
        inside = left.split("]", 1)[0]
        parts = [p.strip() for p in inside.split(",")]
        ints = []
        for p in parts:
            num = ""
            for ch in p:
                if ch == "-" or ch.isdigit():
                    num += ch
            if num not in ("", "-"):
                ints.append(int(num))
        if len(ints) >= 3:
            return ints[0], ints[1], ints[2]
    except Exception:
        pass
    return None, None, None

def build_feature_df(feature_analysis):
    rows = []
    if isinstance(feature_analysis, dict):
        feats = feature_analysis.get("features", [])
        if isinstance(feats, list):
            for fe in feats:
                if isinstance(fe, dict):
                    s = fe.get("feature_string", "")
                elif isinstance(fe, str):
                    s = fe
                else:
                    s = ""
                pos, layer, fid = parse_feature_string(s)
                if pos is not None and layer is not None and fid is not None:
                    rows.append({"pos": pos, "layer": layer, "feature": fid})
    df_feat = pd.DataFrame(rows)
    if not df_feat.empty:
        df_feat_summary = df_feat.groupby(["pos", "layer"]).size().reset_index(name="n_features")
    else:
        df_feat_summary = pd.DataFrame(columns=["pos", "layer", "n_features"])
    return df_feat, df_feat_summary

def plot_entropy(df_pred, outdir):
    if df_pred.empty or "entropy" not in df_pred or df_pred["entropy"].isna().all():
        return ""
    plt.figure()
    plt.plot(df_pred["position"], df_pred["entropy"])
    plt.xlabel("Position")
    plt.ylabel("Entropy")
    plt.title("Token-level entropy")
    outpath = os.path.join(outdir, "entropy_vs_position.png")
    plt.savefig(outpath, bbox_inches="tight", dpi=150)
    plt.close()
    return outpath

def plot_probs(df_pred, outdir):
    if df_pred.empty or df_pred["top1_prob"].isna().all():
        return ""
    plt.figure()
    plt.plot(df_pred["position"], df_pred["top1_prob"], label="top1_prob")
    if "margin" in df_pred and not df_pred["margin"].isna().all():
        plt.plot(df_pred["position"], df_pred["margin"], label="margin (p1-p2)")
        plt.legend()
    plt.xlabel("Position")
    plt.ylabel("Probability / Margin")
    plt.title("Top1 probability and margin")
    outpath = os.path.join(outdir, "prob_margin_vs_position.png")
    plt.savefig(outpath, bbox_inches="tight", dpi=150)
    plt.close()
    return outpath

def plot_feature_heatmap(df_feat_summary, outdir):
    if df_feat_summary.empty:
        return ""
    pivot = df_feat_summary.pivot_table(index="layer", columns="pos", values="n_features", fill_value=0, aggfunc="sum")
    arr = pivot.values
    plt.figure()
    plt.imshow(arr, aspect="auto", origin="lower")
    plt.colorbar()
    plt.xlabel("Position")
    plt.ylabel("Layer")
    plt.title("Feature trigger density (counts)")
    outpath = os.path.join(outdir, "feature_trigger_heatmap.png")
    plt.savefig(outpath, bbox_inches="tight", dpi=150)
    plt.close()
    return outpath

# -------- run --------
data = load_json(PATH_JSON)
df_pred = build_prediction_df(data.get("prediction_analysis", []))
df_feat, df_feat_summary = build_feature_df(data.get("feature_analysis", {}))

pred_csv = os.path.join(OUTDIR, "prediction_certainty.csv")
feat_csv = os.path.join(OUTDIR, "feature_triggers_long.csv")
feat_sum_csv = os.path.join(OUTDIR, "feature_triggers_summary.csv")
df_pred.to_csv(pred_csv, index=False)
df_feat.to_csv(feat_csv, index=False)
df_feat_summary.to_csv(feat_sum_csv, index=False)

plot_entropy(df_pred, OUTDIR)
plot_probs(df_pred, OUTDIR)
plot_feature_heatmap(df_feat_summary, OUTDIR)

print("Saved to:", OUTDIR)