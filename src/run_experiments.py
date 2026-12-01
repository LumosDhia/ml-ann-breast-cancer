"""All experiments. Writes figures and results.json into ../results."""
import json, os, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, roc_auc_score, confusion_matrix, roc_curve)
from sklearn.tree import DecisionTreeClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, AdaBoostClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ann import ANN, DEVICE
import torch
print("Training device:", DEVICE, torch.cuda.get_device_name(0) if DEVICE.type == "cuda" else "", flush=True)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
os.makedirs(OUT, exist_ok=True)
data = load_breast_cancer()
X = data.data
y = 1 - data.target            # 1 = malignant (positive class), 0 = benign
PARTS = {"50/25/25": (.50, .25), "60/20/20": (.60, .20),
         "70/15/15": (.70, .15), "80/10/10": (.80, .10)}
R = {}


def split(seed, tr, va):
    Xtr, Xr, ytr, yr = train_test_split(X, y, train_size=tr, stratify=y, random_state=seed)
    Xva, Xte, yva, yte = train_test_split(Xr, yr, train_size=va / (1 - tr),
                                          stratify=yr, random_state=seed)
    return Xtr, ytr, Xva, yva, Xte, yte


def run_ann(seed, part="70/15/15", **kw):
    tr, va = PARTS[part]
    Xtr, ytr, Xva, yva, Xte, yte = split(seed, tr, va)
    m = ANN(seed=seed, **kw).fit(Xtr, ytr, Xva, yva)
    return m, (Xtr, ytr, Xva, yva, Xte, yte)


def acc(m, X_, y_):
    return accuracy_score(y_, m.predict(X_))


t0 = time.time()
# ---------- E1: replicate paper's neuron sweep (10..20) x 4 partitions ----------
e1 = {}
for p in PARTS:
    for h in range(10, 21):
        tr_, va_ = [], []
        for s in range(10):
            m, (Xtr, ytr, Xva, yva, *_r) = run_ann(s, p, hidden=h)
            tr_.append(acc(m, Xtr, ytr))
            va_.append(acc(m, Xva, yva))
        e1[f"{p}|{h}"] = (float(np.mean(tr_)) * 100, float(np.mean(va_)) * 100)
    print("E1", p, f"{time.time()-t0:.0f}s", flush=True)
R["neuron_sweep"] = e1
plt.figure(figsize=(7, 4))
for p in PARTS:
    plt.plot(range(10, 21), [e1[f"{p}|{h}"][1] for h in range(10, 21)], "o-", label=p)
plt.xlabel("Hidden neurons")
plt.ylabel("Validation accuracy (%)")
plt.title("Neuron sweep per partition (mean of 10 seeds)")
plt.legend(title="train/val/test")
plt.grid(alpha=.3)
plt.tight_layout()
plt.savefig(f"{OUT}/neuron_sweep.png", dpi=150)
plt.close()

# ---------- E2: proper Taguchi L9(3^4) with S/N ratio (larger is better) ----------
L9 = [[0,0,0,0],[0,1,1,1],[0,2,2,2],[1,0,1,2],[1,1,2,0],[1,2,0,1],[2,0,2,1],[2,1,0,2],[2,2,1,0]]
LEVELS = {"neurons": [10, 15, 20], "lr": [0.01, 0.1, 0.5],
          "momentum": [0.0, 0.5, 0.9], "partition": ["60/20/20", "70/15/15", "80/10/10"]}
names = list(LEVELS)
rows = []
for run in L9:
    cfg = {n: LEVELS[n][l] for n, l in zip(names, run)}
    ys = []
    for s in range(5):
        m, (_a, _b, Xva, yva, *_r) = run_ann(100 + s, cfg["partition"], hidden=cfg["neurons"],
                                            lr=cfg["lr"], momentum=cfg["momentum"], max_epochs=1500)
        ys.append(acc(m, Xva, yva))
    ys = np.array(ys)
    snr = -10 * np.log10(np.mean(1 / ys ** 2))
    rows.append(dict(cfg=cfg, mean_val_acc=float(ys.mean()) * 100, snr=float(snr)))
    print("E2", cfg, f"{ys.mean():.4f} snr={snr:.3f}", flush=True)
effects = {}
for j, n in enumerate(names):
    effects[n] = [float(np.mean([r["snr"] for r, run in zip(rows, L9) if run[j] == l])) for l in range(3)]
best = {n: LEVELS[n][int(np.argmax(effects[n]))] for n in names}
R["taguchi"] = dict(runs=rows, mean_snr_per_level=effects, levels=LEVELS, best=best)
fig, ax = plt.subplots(1, 4, figsize=(12, 3), sharey=True)
for a, n in zip(ax, names):
    a.plot(range(3), effects[n], "o-")
    a.set_xticks(range(3))
    a.set_xticklabels(LEVELS[n], fontsize=8)
    a.set_title(n)
    a.grid(alpha=.3)
ax[0].set_ylabel("Mean S/N (dB)")
plt.tight_layout()
plt.savefig(f"{OUT}/taguchi_snr.png", dpi=150)
plt.close()
print("Taguchi best:", best, flush=True)


# ---------- E3: final model, 30 runs, paper config (15 neurons, 70/15/15) ----------
def metrics(yt, pred, proba):
    return dict(acc=accuracy_score(yt, pred), precision=precision_score(yt, pred),
                recall=recall_score(yt, pred), f1=f1_score(yt, pred), auc=roc_auc_score(yt, proba))


def final_runs(cfg):
    ms, cm, first = [], np.zeros((2, 2), int), None
    for s in range(30):
        m, (Xtr, ytr, Xva, yva, Xte, yte) = run_ann(s, "70/15/15", **cfg)
        pr = m.predict_proba(Xte)
        pd_ = pr.argmax(1)
        ms.append(metrics(yte, pd_, pr[:, 1]))
        cm += confusion_matrix(yte, pd_)
        if s == 0:
            first = (m, yte, pr[:, 1])
    agg = {k: (float(np.mean([r[k] for r in ms])) * 100, float(np.std([r[k] for r in ms])) * 100) for k in ms[0]}
    return agg, cm, first, ms


PAPER = dict(hidden=15, lr=0.1, momentum=0.9)
agg, cm, (m0, yte0, p0), per_run = final_runs(PAPER)
R["final_paper_config"] = dict(config=PAPER, mean_std_percent=agg, pooled_confusion=cm.tolist(),
                               per_run_test_acc=[r["acc"] * 100 for r in per_run])
print("E3 paper cfg", agg, flush=True)
tcfg = dict(hidden=best["neurons"], lr=best["lr"], momentum=best["momentum"])
agg_t, cm_t, _, _ = final_runs(tcfg)
R["final_taguchi_config"] = dict(config=tcfg, mean_std_percent=agg_t, pooled_confusion=cm_t.tolist(),
                                 note="Taguchi-selected levels; partition fixed at 70/15/15 for comparability")
print("E3 taguchi cfg", agg_t, flush=True)

plt.figure(figsize=(4.5, 4))
plt.imshow(cm, cmap="Blues")
for i in range(2):
    for j in range(2):
        plt.text(j, i, cm[i, j], ha="center", va="center", fontsize=14,
                 color="white" if cm[i, j] > cm.max() / 2 else "black")
plt.xticks([0, 1], ["Benign", "Malignant"])
plt.yticks([0, 1], ["Benign", "Malignant"])
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.title("Confusion matrix (30 runs pooled)")
plt.tight_layout()
plt.savefig(f"{OUT}/confusion_matrix.png", dpi=150)
plt.close()
fpr, tpr, _ = roc_curve(yte0, p0)
plt.figure(figsize=(4.5, 4))
plt.plot(fpr, tpr, label=f"AUC = {roc_auc_score(yte0, p0):.4f}")
plt.plot([0, 1], [0, 1], "k--", alpha=.4)
plt.xlabel("False positive rate")
plt.ylabel("True positive rate")
plt.title("ROC curve (run 0, test set)")
plt.legend()
plt.grid(alpha=.3)
plt.tight_layout()
plt.savefig(f"{OUT}/roc_curve.png", dpi=150)
plt.close()
plt.figure(figsize=(6, 4))
plt.plot(m0.history["train"], label="train")
plt.plot(m0.history["val"], label="validation")
plt.axvline(m0.best_epoch - 1, ls="--", c="gray", label=f"early stop (epoch {m0.best_epoch})")
plt.xlabel("Epoch")
plt.ylabel("Cross-entropy")
plt.title("Training curve (run 0)")
plt.legend()
plt.grid(alpha=.3)
plt.tight_layout()
plt.savefig(f"{OUT}/training_curve.png", dpi=150)
plt.close()
plt.figure(figsize=(6, 3.5))
plt.hist([r["acc"] * 100 for r in per_run], bins=12)
plt.xlabel("Test accuracy (%)")
plt.ylabel("Runs")
plt.title("Test accuracy over 30 runs")
plt.tight_layout()
plt.savefig(f"{OUT}/acc_hist.png", dpi=150)
plt.close()

# ---------- E4: 10-fold stratified CV ----------
skf = StratifiedKFold(10, shuffle=True, random_state=0)
cv = []
for k, (a, b) in enumerate(skf.split(X, y)):
    Xa, Xb, ya, yb = X[a], X[b], y[a], y[b]
    Xtr, Xva, ytr, yva = train_test_split(Xa, ya, test_size=0.15, stratify=ya, random_state=k)
    m = ANN(seed=k, **PAPER).fit(Xtr, ytr, Xva, yva)
    pr = m.predict_proba(Xb)
    row = {k_: v * 100 for k_, v in metrics(yb, pr.argmax(1), pr[:, 1]).items()}
    row["train_acc"] = acc(m, Xtr, ytr) * 100
    cv.append(row)
R["cv10"] = dict(folds=cv, mean={k: float(np.mean([f[k] for f in cv])) for k in cv[0]},
                 std={k: float(np.std([f[k] for f in cv])) for k in cv[0]})
print("E4 cv10", R["cv10"]["mean"], flush=True)

# ---------- E5: baselines on the same 30 splits (trained on train+val) ----------
base = {
    "Decision tree": lambda: DecisionTreeClassifier(random_state=0),
    "Linear SVM": lambda: make_pipeline(StandardScaler(), SVC(kernel="linear", random_state=0)),
    "RBF SVM": lambda: make_pipeline(StandardScaler(), SVC(random_state=0)),
    "KNN (k=5)": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(5)),
    "Logistic regression": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
    "Random forest": lambda: RandomForestClassifier(200, random_state=0),
    "AdaBoost": lambda: AdaBoostClassifier(random_state=0),
}
bres = {}
for name, mk in base.items():
    accs = []
    for s in range(30):
        Xtr, ytr, Xva, yva, Xte, yte = split(s, .70, .15)
        c = mk().fit(np.vstack([Xtr, Xva]), np.r_[ytr, yva])
        accs.append(accuracy_score(yte, c.predict(Xte)) * 100)
    bres[name] = (float(np.mean(accs)), float(np.std(accs)))
bres["ANN (paper config, ours)"] = agg["acc"]
bres["ANN (Taguchi L9 config, ours)"] = agg_t["acc"]
R["baselines_test_acc"] = bres
print("E5", bres, flush=True)
names_b = list(bres)
plt.figure(figsize=(7, 4))
plt.barh(names_b, [bres[k][0] for k in names_b], xerr=[bres[k][1] for k in names_b], color="#4C78A8")
plt.xlim(90, 100)
plt.xlabel("Test accuracy (%) mean ± std, 30 splits")
plt.tight_layout()
plt.savefig(f"{OUT}/baselines.png", dpi=150)
plt.close()

R["device"] = str(DEVICE) + (" " + torch.cuda.get_device_name(0) if DEVICE.type == "cuda" else "")
R["runtime_seconds"] = time.time() - t0
json.dump(R, open(f"{OUT}/results.json", "w"), indent=2)
print("DONE", f"{R['runtime_seconds']:.0f}s")
