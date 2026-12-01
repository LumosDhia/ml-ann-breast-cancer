"""Builds presentation/presentation.pptx. Every number comes from ../results/results.json.
Design: navy / cream "education" template, Oswald headings, Poppins body (fonts are in ../fonts)."""
import json, math, os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
R = json.load(open(os.path.join(RES, "results.json")))
fp, ft, tg = R["final_paper_config"], R["final_taguchi_config"], R["taguchi"]
agg, aggt = fp["mean_std_percent"], ft["mean_std_percent"]
(TN, FP), (FN, TP) = fp["pooled_confusion"]

rgb = lambda h: RGBColor.from_string(h)
NAVY, CREAM, INK, MUTED, CARD = rgb("2E3A8C"), rgb("FBF6E3"), rgb("1F2766"), rgb("5B6194"), rgb("FFFDF5")
SOFT = rgb("D9D4EA")            # muted text on navy
HEAD, HEAD2, BODY, BOLD = "Oswald Medium", "Oswald", "Poppins", "Poppins SemiBold"
I = lambda v: int(v * 914400)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
COUNT = [0]


# ------------------------------------------------------------------ primitives
def _flat(shape):
    st = shape._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if st is not None:
        shape._element.remove(st)


def fill(shape, color):
    _flat(shape)
    if color is None:
        shape.fill.background()
    else:
        shape.fill.solid(); shape.fill.fore_color.rgb = color


def line(shape, color, w=1.25):
    if color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = color; shape.line.width = Pt(w)


def rect(s, x, y, w, h, color):
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x), I(y), I(w), I(h))
    fill(r, color); line(r, None); r.shadow.inherit = False
    return r


def rrect(s, x, y, w, h, fill_c=None, line_c=None, radius=0.14, lw=1.25):
    r = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, I(x), I(y), I(w), I(h))
    r.adjustments[0] = min(0.5, radius / min(w, h))
    fill(r, fill_c); line(r, line_c, lw); r.shadow.inherit = False
    return r


def oval(s, x, y, d, fill_c, line_c=None):
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, I(x), I(y), I(d), I(d))
    fill(o, fill_c); line(o, line_c, 1); o.shadow.inherit = False
    return o


def star(s, cx, cy, r, n, inner, color, rot=-90):
    pts = []
    for k in range(2 * n):
        a = math.radians(rot + k * 180 / n)
        rad = r if k % 2 == 0 else r * inner
        pts.append((I(cx + rad * math.cos(a)), I(cy + rad * math.sin(a))))
    fb = s.shapes.build_freeform(pts[0][0], pts[0][1], scale=1.0)
    fb.add_line_segments(pts[1:], close=True)
    sh = fb.convert_to_shape()
    fill(sh, color); line(sh, None); sh.shadow.inherit = False
    return sh


def text(s, x, y, w, h, paras, anchor="t", align="l", spacing=1.12):
    box = s.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[p.get("align", align)]
        para.line_spacing = p.get("spacing", spacing)
        para.space_after = Pt(p.get("after", 0))
        r = para.add_run(); r.text = p["t"]
        f = r.font
        f.name = p.get("font", BODY); f.size = Pt(p.get("size", 12.5)); f.color.rgb = p.get("color", INK)
        f.bold = p.get("bold", False); f.italic = p.get("italic", False)
    return box


# ------------------------------------------------------------------ slide frame
def frame(label, title=None, dark=False, sub=None):
    s = prs.slides.add_slide(BLANK)
    COUNT[0] += 1
    bg = NAVY if dark else CREAM
    fg = CREAM if dark else NAVY
    rect(s, 0, 0, 13.333, 7.5, bg)
    text(s, 0.55, 0.27, 6, 0.25, [dict(t=label, size=8.5, color=SOFT if dark else MUTED)])
    rect(s, 0.55, 0.62, 12.23, 0.012, fg)
    oval(s, 12.46, 0.18, 0.32, None, fg)
    text(s, 12.46, 0.18, 0.32, 0.32, [dict(t=str(COUNT[0]), size=8, color=fg, align="c")], anchor="m")
    if title:
        text(s, 0.55, 0.82, 10.8, 0.85, [dict(t=title, font=HEAD, size=40, color=fg)], anchor="m")
        star(s, 12.2, 1.22, 0.42, 8, 0.32, fg)
    if sub:
        text(s, 0.55, 1.62, 11, 0.3, [dict(t=sub, size=12, color=SOFT if dark else MUTED)])
    return s


def card(s, x, y, w, h, head=None, body=None, dark=False, num=None, size=12, head_size=14.5, fill_c=None):
    size, head_size = size * 1.2, head_size * 1.15
    fg = CREAM if dark else INK
    rrect(s, x, y, w, h, fill_c if fill_c is not None else None, CREAM if dark else NAVY)
    px = x + 0.28
    py = y + 0.24
    if num is not None:
        oval(s, px, py - 0.02, 0.36, CREAM if dark else NAVY)
        text(s, px, py - 0.02, 0.36, 0.36, [dict(t=str(num), font=BOLD, size=11, color=NAVY if dark else CREAM, align="c")], anchor="m")
        px_text = px + 0.52
    else:
        px_text = px
    tw = x + w - 0.28 - px_text
    paras = []
    if head:
        paras.append(dict(t=head, font=BOLD, size=head_size, color=CREAM if dark else NAVY, after=5))
    for b in (body if isinstance(body, list) else [body] if body else []):
        paras.append(dict(t=b, size=size, color=fg, after=4))
    text(s, px_text, py, tw, h - 0.4, paras, spacing=1.15)


def stat(s, x, y, w, h, big, small, dark=False):
    rrect(s, x, y, w, h, None, CREAM if dark else NAVY)
    fg = CREAM if dark else NAVY
    text(s, x, y + 0.12, w, h * 0.55, [dict(t=big, font=HEAD, size=40, color=fg, align="c")], anchor="m")
    text(s, x + 0.15, y + h * 0.62, w - 0.3, h * 0.36, [dict(t=small, size=12.5, color=CREAM if dark else INK, align="c")], anchor="t")


def picture(s, name, x, y, w, h, pad=0.18):
    """Picture inside a white card, fitted and centred."""
    rrect(s, x, y, w, h, CARD, NAVY)
    iw, ih = Image.open(os.path.join(RES, name)).size
    bw, bh = w - 2 * pad, h - 2 * pad
    k = min(bw / iw, bh / ih)
    pw, ph = iw * k, ih * k
    s.shapes.add_picture(os.path.join(RES, name), I(x + (w - pw) / 2), I(y + (h - ph) / 2), I(pw), I(ph))


# ================================================================== 1 cover
s = prs.slides.add_slide(BLANK); COUNT[0] += 1
rect(s, 0, 0, 13.333, 7.5, NAVY)
text(s, 0.55, 0.3, 6, 0.3, [dict(t="Machine Learning", size=10, color=CREAM)])
text(s, 6.78, 0.3, 6, 0.3, [dict(t="Project 1  |  Artificial Neural Networks", size=10, color=CREAM, align="r")])
rect(s, 0.55, 0.7, 12.23, 0.012, CREAM)
star(s, 11.55, 1.95, 1.05, 12, 0.3, CREAM)
text(s, 0.55, 1.45, 10.3, 3.4, [dict(t="ANN for Breast", font=HEAD2, size=88, color=CREAM, spacing=0.95),
                               dict(t="Cancer Classification", font=HEAD2, size=88, color=CREAM, spacing=0.95)], anchor="m")
rect(s, 6.35, 5.28, 0.32, 0.018, CREAM)
text(s, 6.85, 5.12, 5.9, 0.6, [dict(t="Reproducing and stress-testing a Taguchi-tuned neural network on the WDBC dataset", size=14, color=CREAM)], anchor="m")
star(s, 0.95, 6.5, 0.36, 4, 0.22, CREAM)
rect(s, 1.6, 6.5, 11.18, 0.012, CREAM)

# ================================================================== 3 problem
s = frame("Problem statement and objectives", "Problem statement and objectives")
rrect(s, 0.55, 2.05, 5.9, 4.85, None, NAVY)
text(s, 0.85, 2.3, 5.3, 4.4, [
    dict(t="Task", font=BOLD, size=17, color=NAVY, after=4),
    dict(t="Classify a breast tumour as benign or malignant from measurements of a fine-needle aspirate (FNA).", size=15, after=14),
    dict(t="Why accuracy is not enough", font=BOLD, size=17, color=NAVY, after=4),
    dict(t="A missed malignant tumour (false negative) is the costly error, so recall matters as much as accuracy.", size=15, after=14),
    dict(t="Reference article", font=BOLD, size=17, color=NAVY, after=4),
    dict(t="Rahman et al., PeerJ Computer Science 7:e344 (2021). It reports 98.8% test accuracy with 15 hidden neurons chosen by the Taguchi method.", size=15),
], spacing=1.2)
objs = ["Build and train the ANN classifier described in the article",
        "Tune its hyperparameters: replicate the sweep and add a real Taguchi L9 design",
        "Evaluate with accuracy, precision, recall, F1, confusion matrix and ROC-AUC",
        "Check critically whether the article's claims hold"]
for k, o in enumerate(objs):
    y = 2.05 + k * 1.24
    rrect(s, 6.75, y, 6.03, 1.07, None, NAVY)
    oval(s, 7.0, y + 0.3, 0.46, NAVY)
    text(s, 7.0, y + 0.3, 0.46, 0.46, [dict(t=str(k + 1), font=BOLD, size=13, color=CREAM, align="c")], anchor="m")
    text(s, 7.7, y + 0.1, 4.85, 0.87, [dict(t=o, size=14.5)], anchor="m")

# ================================================================== 4 article
s = frame("Scientific article and related work", "Scientific article and related work")
card(s, 0.55, 2.05, 3.9, 3.0, "What it builds", ["One hidden layer with sigmoid activation, 2 softmax outputs, gradient descent and early stopping on a validation set. Implemented in MATLAB (patternnet)."])
card(s, 4.72, 2.05, 3.9, 3.0, "How Taguchi is used", ["Hidden neurons from 10 to 20 are compared over four train/validation/test partitions: 50/25/25, 60/20/20, 70/15/15 and 80/10/10.", "Outcome: 15 neurons, 70/15/15."])
card(s, 8.89, 2.05, 3.89, 3.0, "Main contributions", ["The IANN model: hidden size chosen with Taguchi (15 neurons).", "98.8% test accuracy over 30 runs, above 20 preset classifiers and 7 literature methods."])
rrect(s, 0.55, 5.3, 12.23, 1.6, None, NAVY)
text(s, 0.85, 5.5, 11.7, 1.3, [
    dict(t="Related work cited by the article (accuracy on WDBC)", font=BOLD, size=16, color=NAVY, after=6),
    dict(t="GA-based ANN 96.50%   |   SMO 97.70%   |   memetic algorithm + SVM 97.88%   |   APSO-optimised NN 98.24%", size=13, after=6),
    dict(t="Gaps it names: low accuracy of earlier models, and no principled choice of the hidden-layer size.", size=13, color=MUTED),
])

# ================================================================== 5 critical reading
s = frame("Scientific article and related work", "Where the article is weak", dark=True, sub="Our critical reading")
crit = [("Not a real Taguchi design", "Its \"orthogonal array\" is a one-hot matrix, so it is a one-factor sweep. No signal-to-noise ratio is reported."),
        ("31 inputs, 30 features", "The article states 31 input neurons, but WDBC has 30 features."),
        ("Inconsistent data split", "70/15/15 of all samples in one place, 399 train / 170 test in another."),
        ("No uncertainty", "No confidence intervals. A 15% test set has about 85 samples, so one error moves accuracy by 1.2 points.")]
for k, (h, b) in enumerate(crit):
    card(s, 0.55 + (k % 2) * 6.2, 2.15 + (k // 2) * 2.4, 6.03, 2.2, h, [b], dark=True, num=k + 1, size=14)

# ================================================================== 6 dataset
s = frame("Dataset", "Wisconsin Diagnostic Breast Cancer")
stat(s, 0.55, 2.05, 3.9, 1.65, "569", "samples")
stat(s, 4.72, 2.05, 3.9, 1.65, "30", "real-valued features, no missing values")
stat(s, 8.89, 2.05, 3.89, 1.65, "357 / 212", "benign / malignant (62.7% / 37.3%)")
card(s, 0.55, 3.95, 6.0, 2.95, "Features", ["Ten nucleus characteristics, each as mean, standard error and \"worst\" value: radius, texture, perimeter, area, smoothness, compactness, concavity, concave points, symmetry, fractal dimension."], size=12)
card(s, 6.78, 3.95, 6.0, 2.95, "Source and preprocessing", ["UCI repository, dataset 17, loaded through scikit-learn.", "Inputs scaled to [-1, 1], fitted on the training split only (no leakage).", "Malignant is the positive class. Classes are imbalanced, so we report precision, recall, F1 and AUC."], size=12)

# ================================================================== 7 methodology
s = frame("Proposed methodology", "Proposed methodology", dark=True)
card(s, 0.55, 2.05, 6.03, 2.3, "Model", ["One hidden layer, sigmoid units, softmax output, cross-entropy loss, as in the article: the standard choice for two classes with probability outputs."], dark=True, size=12.5)
card(s, 6.75, 2.05, 6.03, 2.3, "Training", ["Full-batch gradient descent with momentum. Early stopping on the validation loss (patience 50) limits overfitting on only 569 samples."], dark=True, size=12.5)
card(s, 0.55, 4.6, 6.03, 2.3, "Hyperparameter tuning", ["Replicate the article's sweep: 10 to 20 neurons x 4 partitions. Add a Taguchi L9(3^4) design: 9 runs instead of 81 for 4 factors with 3 levels each."], dark=True, size=12.5)
card(s, 6.75, 4.6, 6.03, 2.3, "Evaluation", ["30 stratified random splits, because a test set holds only about 85 samples. Accuracy, precision, recall, F1, confusion matrix and ROC-AUC."], dark=True, size=12.5)

# ================================================================== 8 implementation
s = frame("Implementation and architecture", "Implementation and architecture")
boxes = [("Input", "30 features, scaled to [-1, 1]"), ("Hidden", "15 neurons, sigmoid"), ("Output", "2 neurons, softmax")]
for k, (h_, b_) in enumerate(boxes):
    x = 0.55 + k * 4.4
    rrect(s, x, 2.05, 3.45, 1.15, None, NAVY)
    text(s, x, 2.2, 3.45, 0.4, [dict(t=h_, font=BOLD, size=16, color=NAVY, align="c")])
    text(s, x + 0.1, 2.65, 3.25, 0.4, [dict(t=b_, size=13, color=INK, align="c")])
    if k < 2:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, I(x + 3.6), I(2.46), I(0.7), I(0.34))
        fill(a, NAVY); line(a, None); a.shadow.inherit = False
card(s, 0.55, 3.5, 3.9, 3.4, "Tools", ["Python 3.12", "PyTorch 2.15 (ANN)", "scikit-learn (data, splits, metrics)", "NumPy, matplotlib", "Fixed random seeds"], size=13)
card(s, 4.72, 3.5, 3.9, 3.4, "Architecture details", ["497 trainable parameters: 30x15+15 in the hidden layer, 15x2+2 in the output.", "Weights ~ N(0, 1/fan-in), biases 0.", "Best-validation weights restored."], size=12)
card(s, 8.89, 3.5, 3.89, 3.4, "Deviations from the article", ["Python instead of MATLAB.", "Our own optimiser settings (the article gives none).", "Stratified splits; 30 inputs, not 31."], size=12.5)

# ================================================================== 9 protocol
s = frame("Experiments", "Experimental protocol")
card(s, 0.55, 2.05, 3.9, 4.85, "Hyperparameters", ["15 hidden neurons (article)", "Learning rate 0.1, momentum 0.9 (ours)", "Full batch, max 3000 epochs, patience 50", "Inputs scaled to [-1, 1]", "Never tuned on test sets"], size=12.5)
card(s, 4.72, 2.05, 3.9, 4.85, "Splits and runs", ["Stratified 70/15/15 split: train, validation, test.", "Test set used once, for reporting only.", "30 repeats, seeds 0 to 29, mean +/- std.", "The Taguchi-selected configuration is evaluated the same way."], size=12.5)
card(s, 8.89, 2.05, 3.89, 4.85, "Evaluation strategy", ["Accuracy, precision, recall, F1-score, ROC-AUC.", "Confusion matrix pooled over 30 test sets.", "Malignant = positive class, threshold 0.5."], size=12.5)

# ================================================================== 10 sweep
sw = R["neuron_sweep"]
PT = ["50/25/25", "60/20/20", "70/15/15", "80/10/10"]
spread = [max(sw[f"{q}|{h}"][1] for h in range(10, 21)) - min(sw[f"{q}|{h}"][1] for h in range(10, 21)) for q in PT]
s = frame("Results", "Hidden-neuron sweep", sub="Replication of the article's Table 2, mean of 10 seeds")
picture(s, "neuron_sweep.png", 0.55, 2.05, 7.7, 4.85)
card(s, 8.5, 2.05, 4.28, 1.3, "Flat curves", [f"Best minus worst neuron count: {min(spread):.2f} to {max(spread):.2f} points per partition."], size=12.5)
card(s, 8.5, 3.5, 4.28, 1.3, "No peak at 15", ["The article's \"15 neurons is optimal\" is not reproduced."], size=12.5)
card(s, 8.5, 4.95, 4.28, 1.95, "Within noise", ["Validation sets hold 57 to 142 samples: one sample is 0.7 to 1.8 points. 70/15/15 is the best partition, as in the article."], size=12.5)

# ================================================================== 11 taguchi
rng = {n: max(v) - min(v) for n, v in tg["mean_snr_per_level"].items()}
b = tg["best"]
s = frame("Results", "Taguchi L9 design", sub="Mean signal-to-noise ratio per factor level (higher is better)")
picture(s, "taguchi_snr.png", 0.55, 2.05, 12.23, 2.95)
card(s, 0.55, 5.15, 3.9, 1.75, "Selected levels", [f"{b['neurons']} neurons, learning rate {b['lr']}, momentum {b['momentum']}, partition {b['partition']}."], size=12.5, head_size=13.5)
card(s, 4.72, 5.15, 3.9, 1.75, "Learning rate matters most", [f"S/N range {rng['lr']:.2f} dB. lr 0.01 and momentum 0 are clearly worst."], size=12.5, head_size=13.5)
card(s, 8.89, 5.15, 3.89, 1.75, "Upper levels not reliable", ["15 vs 20 neurons are indistinguishable; 5 seeds, 57 to 114 validation samples."], size=12.5, head_size=13.5)

# ================================================================== 12 final model
s = frame("Results", "Final model: 30 runs", sub="70/15/15 split, mean +/- std over 30 test sets of about 85 samples")
rows = [["Metric (%)", "Article (15 neurons)", f"Taguchi ({b['neurons']} neurons)"]]
for k, nm in [("acc", "Accuracy"), ("precision", "Precision"), ("recall", "Recall"), ("f1", "F1-score"), ("auc", "ROC-AUC")]:
    rows.append([nm, f"{agg[k][0]:.2f} +/- {agg[k][1]:.2f}", f"{aggt[k][0]:.2f} +/- {aggt[k][1]:.2f}"])
gt = s.shapes.add_table(len(rows), 3, I(0.55), I(2.05), I(7.4), I(0.5 * len(rows)))
tbl = gt.table
for j, w in enumerate([2.0, 2.7, 2.7]):
    tbl.columns[j].width = I(w)
for i, row in enumerate(rows):
    tbl.rows[i].height = I(0.5)
    for j, v in enumerate(row):
        c = tbl.cell(i, j)
        c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (CARD if i % 2 else CREAM)
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.margin_left = I(0.15)
        tf = c.text_frame; tf.text = ""
        r = tf.paragraphs[0].add_run(); r.text = str(v)
        r.font.name = BOLD if (i == 0 or j == 0) else BODY
        r.font.size = Pt(14); r.font.color.rgb = CREAM if i == 0 else INK
stat(s, 0.55, 5.3, 2.35, 1.6, f"{agg['acc'][0]:.1f}%", "test accuracy (article: 98.8%)")
stat(s, 3.1, 5.3, 2.35, 1.6, f"{agg['auc'][0]:.1f}%", "ROC-AUC")
stat(s, 5.65, 5.3, 2.3, 1.6, f"{TP / (TP + FN) * 100:.1f}%", "recall on malignant")
picture(s, "confusion_matrix.png", 8.25, 2.05, 4.53, 4.0)
text(s, 8.25, 6.18, 4.53, 0.75, [dict(t=f"Pooled over 30 test sets, malignant = positive. {FN} missed malignant tumours against {FP} false alarms: recall {TP / (TP + FN) * 100:.1f}%.", size=12, color=MUTED)])

# ================================================================== 14 discussion
s = frame("Discussion", "Critical discussion", dark=True)
card(s, 0.55, 2.05, 6.03, 2.3, "Gap to the article", [f"{98.8 - agg['acc'][0]:.1f} points, larger than the run-to-run standard deviation ({agg['acc'][1]:.2f})."], dark=True, size=14)
card(s, 6.75, 2.05, 6.03, 2.3, "Hypotheses (untested)", ["MATLAB training and stopping rules, unspecified preprocessing, inconsistent partitions, selection on small validation sets."], dark=True, size=14)
card(s, 0.55, 4.6, 6.03, 2.3, "Recall is the weak point", [f"{FN} false negatives against {FP} false positives at the 0.5 threshold, which we did not tune. AUC of {agg['auc'][0]:.1f}% shows a better operating point exists."], dark=True, size=13.5)
card(s, 6.75, 4.6, 6.03, 2.3, "Limitations", ["One dataset; test sets of about 85 samples; tuning and testing reuse the same 569 samples; our own optimiser settings."], dark=True, size=13.5)

# ================================================================== 15 conclusion
s = frame("Conclusion", "Conclusion and future work")
text(s, 0.55, 2.05, 12.2, 1.0, [dict(t=f"The article's 98.8% is not reproduced: we obtain {agg['acc'][0]:.1f}%.", font=HEAD, size=32, color=NAVY)], anchor="m")
card(s, 0.55, 3.25, 6.03, 3.65, "Findings", [
    f"The ANN reaches {agg['acc'][0]:.1f}% accuracy and {agg['auc'][0]:.1f}% AUC: strong, but below the article's 98.8%.",
    "Between 10 and 20 hidden neurons there is no effect beyond noise; the learning rate matters most.",
    f"Recall is the weak point: {FN} missed malignant tumours against {FP} false alarms."], size=14)
card(s, 6.75, 3.25, 6.03, 3.65, "Future work", [
    "Nested cross-validation with confidence intervals.",
    "Decision-threshold tuning to favour recall.",
    "Feature selection, as the article suggests.",
    "Validation on an independent breast cancer dataset."], size=14)

# ================================================================== 16 references
s = frame("References", "References")
refs = ["Rahman, M.A., Muniyandi, R.C., Albashish, D., Rahman, M.M., Usman, O.L. (2021). Artificial neural network with Taguchi method for robust classification model to improve classification accuracy of breast cancer. PeerJ Computer Science 7:e344. doi:10.7717/peerj-cs.344",
        "Wolberg, W.H., Street, W.N., Mangasarian, O.L. (1995). Breast Cancer Wisconsin (Diagnostic). UCI Machine Learning Repository, dataset 17. archive.ics.uci.edu/dataset/17",
        "Taguchi, G. (1986). Introduction to Quality Engineering. Asian Productivity Organization.",
        "Paszke, A. et al. (2019). PyTorch: an imperative style, high-performance deep learning library. NeurIPS.",
        "Pedregosa, F. et al. (2011). Scikit-learn: machine learning in Python. JMLR 12, 2825-2830.",
        "PyTorch documentation (pytorch.org/docs/stable) and scikit-learn user guide (scikit-learn.org/stable/user_guide.html)."]
y = 2.05
for k, r_ in enumerate(refs):
    h = 1.0 if k == 0 else 0.72
    text(s, 0.55, y, 0.6, h, [dict(t=f"{k + 1:02d}", font=BOLD, size=13, color=NAVY)])
    text(s, 1.25, y, 11.5, h, [dict(t=r_, size=13)])
    rect(s, 0.55, y + h - 0.12, 12.23, 0.012, NAVY)
    y += h + 0.05

out = os.path.join(HERE, "presentation.pptx")
prs.save(out)
print("saved", out, len(prs.slides._sldIdLst), "slides")
