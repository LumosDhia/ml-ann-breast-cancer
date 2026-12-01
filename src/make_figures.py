"""Redraws every figure in results/ in the report's visual style.
Reads results/results.json; only run 0 (seed 0) is retrained, for the ROC curve and the training curve."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_curve, roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "results")
sys.path.insert(0, HERE)
R = json.load(open(os.path.join(OUT, "results.json")))

for f in os.listdir(os.path.join(HERE, "..", "fonts")):
    if f.startswith("Poppins"):
        fm.fontManager.addfont(os.path.join(HERE, "..", "fonts", f))
NAVY, PERI, GOLD, RUST, INK, CARD = "#2E3A8C", "#7C8BDB", "#E0A93B", "#D1603D", "#1F2766", "#FFFDF5"
plt.rcParams.update({"font.family": "Poppins", "font.size": 13, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.edgecolor": INK, "axes.facecolor": CARD,
                     "figure.facecolor": CARD, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#E4DDC4", "grid.linewidth": .7, "axes.axisbelow": True,
                     "legend.frameon": False})
PARTS = ["50/25/25", "60/20/20", "70/15/15", "80/10/10"]


def save(name):
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, name), dpi=200, facecolor=CARD)
    plt.close()


# neuron sweep
sw = R["neuron_sweep"]
plt.figure(figsize=(7.2, 4))
for p, c, m in zip(PARTS, [NAVY, GOLD, RUST, PERI], "osD^"):
    plt.plot(range(10, 21), [sw[f"{p}|{h}"][1] for h in range(10, 21)], marker=m, color=c, lw=1.8, ms=5, label=p)
plt.xlabel("Hidden neurons")
plt.ylabel("Validation accuracy (%)")
plt.ylim(95, 100)   # wider axis on purpose: the differences are noise-sized and should look it
plt.legend(title="train / val / test", ncol=4, fontsize=11, title_fontsize=11, loc="upper center",
           bbox_to_anchor=(0.5, -0.3))
save("neuron_sweep.png")

# Taguchi S/N
tg = R["taguchi"]
fig, ax = plt.subplots(1, 4, figsize=(11, 3.2), sharey=True)
for a, n in zip(ax, tg["mean_snr_per_level"]):
    a.plot(range(3), tg["mean_snr_per_level"][n], "o-", color=NAVY, lw=2, ms=7)
    a.set_xticks(range(3))
    a.set_xticklabels(tg["levels"][n], fontsize=12)
    a.set_title(n, fontsize=14, color=NAVY, fontweight="semibold")
ax[0].set_ylabel("Mean S/N (dB)")
save("taguchi_snr.png")

# confusion matrix
cm = np.array(R["final_paper_config"]["pooled_confusion"])
plt.figure(figsize=(4.4, 4))
plt.imshow(cm, cmap=matplotlib.colors.LinearSegmentedColormap.from_list("n", [CARD, PERI, NAVY]))
plt.grid(False)
for i in range(2):
    for j in range(2):
        plt.text(j, i, cm[i, j], ha="center", va="center", fontsize=22, fontweight="semibold",
                 color="white" if cm[i, j] > cm.max() / 2 else INK)
plt.xticks([0, 1], ["Benign", "Malignant"])
plt.yticks([0, 1], ["Benign", "Malignant"])
plt.xlabel("Predicted")
plt.ylabel("Actual")
save("confusion_matrix.png")

# accuracy histogram
plt.figure(figsize=(6, 3.5))
plt.hist(R["final_paper_config"]["per_run_test_acc"], bins=12, color=NAVY, edgecolor=CARD)
plt.xlabel("Test accuracy (%)")
plt.ylabel("Runs")
save("acc_hist.png")

# baselines
bl = R["baselines_test_acc"]
names = sorted(bl, key=lambda k: bl[k][0])
cols = [GOLD if k.startswith("ANN") else NAVY for k in names]
plt.figure(figsize=(7.2, 4))
plt.barh(names, [bl[k][0] for k in names], xerr=[bl[k][1] for k in names], color=cols,
         error_kw=dict(ecolor=INK, lw=1, capsize=3))
plt.xlim(90, 100)
plt.grid(axis="y", visible=False)
plt.xlabel("Test accuracy (%), mean ± std over 30 splits")
save("baselines.png")

# run 0 retrained: ROC + training curve (same split/model as run_experiments.py, seed 0, 70/15/15)
from ann import ANN
d = load_breast_cancer()
X, y = d.data, 1 - d.target
Xtr, Xr, ytr, yr = train_test_split(X, y, train_size=.70, stratify=y, random_state=0)
Xva, Xte, yva, yte = train_test_split(Xr, yr, train_size=.15 / .30, stratify=yr, random_state=0)
m = ANN(seed=0, **R["final_paper_config"]["config"]).fit(Xtr, ytr, Xva, yva)
p1 = m.predict_proba(Xte)[:, 1]
fpr, tpr, _ = roc_curve(yte, p1)
print("run 0 test AUC", roc_auc_score(yte, p1), "acc", (m.predict(Xte) == yte).mean(), "best epoch", m.best_epoch)
plt.figure(figsize=(4.4, 4))
plt.plot(fpr, tpr, color=NAVY, lw=2.2, label=f"AUC = {roc_auc_score(yte, p1):.4f}")
plt.plot([0, 1], [0, 1], "--", color=PERI, lw=1)
plt.xlabel("False positive rate")
plt.ylabel("True positive rate")
plt.legend(loc="lower right")
save("roc_curve.png")
plt.figure(figsize=(6, 3.6))
plt.plot(m.history["train"], color=NAVY, lw=2, label="train")
plt.plot(m.history["val"], color=GOLD, lw=2, label="validation")
plt.axvline(m.best_epoch - 1, ls="--", color=RUST, label=f"early stop (epoch {m.best_epoch})")
plt.xlabel("Epoch")
plt.ylabel("Cross-entropy")
plt.legend()
save("training_curve.png")
