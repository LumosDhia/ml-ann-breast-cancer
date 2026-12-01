"""Builds report/report.pdf (A4). Every number comes from ../results/results.json.
Design: navy / cream template, Oswald headings, Poppins body (fonts are in ../fonts)."""
import json, math, os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle,
                                PageBreak, NextPageTemplate, KeepTogether, Flowable)

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
FONTS = os.path.join(HERE, "..", "fonts")
R = json.load(open(os.path.join(RES, "results.json")))
W, H = A4

for n in ["Poppins-Regular", "Poppins-Medium", "Poppins-SemiBold", "Poppins-Italic", "Oswald-Regular", "Oswald-Medium"]:
    pdfmetrics.registerFont(TTFont(n, os.path.join(FONTS, n + ".ttf")))
pdfmetrics.registerFontFamily("Poppins-Regular", normal="Poppins-Regular", bold="Poppins-SemiBold",
                              italic="Poppins-Italic", boldItalic="Poppins-SemiBold")

NAVY, CREAM, INK, MUTED, CARD = (colors.HexColor(h) for h in ("#2E3A8C", "#FBF6E3", "#1F2766", "#5B6194", "#FFFDF5"))
SOFT = colors.HexColor("#D9D4EA")
GRID = colors.HexColor("#D8D1B5")

B = ParagraphStyle("B", fontName="Poppins-Regular", fontSize=9.2, leading=14, textColor=INK, spaceAfter=7, alignment=TA_LEFT)
H2 = ParagraphStyle("H2", parent=B, fontName="Poppins-SemiBold", fontSize=11, leading=14, textColor=NAVY,
                    spaceBefore=8, spaceAfter=4, keepWithNext=1)
CAP = ParagraphStyle("C", parent=B, fontSize=8, leading=11, textColor=MUTED, spaceAfter=0, alignment=1)
CELL = ParagraphStyle("CELL", parent=B, fontSize=8.3, leading=10.5, spaceAfter=0)
REF = ParagraphStyle("REF", parent=B, fontSize=8.4, leading=12, spaceAfter=4)
S = []


def star(c, cx, cy, r, n, inner, rot=90):
    p = c.beginPath()
    for k in range(2 * n):
        a = math.radians(rot + k * 180 / n)
        rad = r if k % 2 == 0 else r * inner
        (p.moveTo if k == 0 else p.lineTo)(cx + rad * math.cos(a), cy + rad * math.sin(a))
    p.close()
    c.drawPath(p, fill=1, stroke=0)


class H1Block(Flowable):
    """Section heading: Oswald title, star on the right, thin rule underneath (like the slide template)."""
    def __init__(self, text, toc=True):
        super().__init__()
        self.text = text
        self.toc = toc
        self.keepWithNext = True

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 1.45 * cm

    def draw(self):
        c = self.canv
        c.setFillColor(NAVY); c.setStrokeColor(NAVY)
        c.setFont("Oswald-Medium", 22)
        c.drawString(0, 0.5 * cm, self.text)
        star(c, self.aw - 0.35 * cm, 0.72 * cm, 0.33 * cm, 8, 0.32)
        c.setLineWidth(0.7)
        c.line(0, 0.1 * cm, self.aw, 0.1 * cm)


class StatTiles(Flowable):
    """Row of outlined tiles with a big Oswald number, as on the slides."""
    def __init__(self, tiles):
        super().__init__()
        self.tiles = tiles

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, 2.1 * cm

    def draw(self):
        c = self.canv
        n = len(self.tiles)
        gap = 0.4 * cm
        w = (self.aw - gap * (n - 1)) / n
        for k, (big, small) in enumerate(self.tiles):
            x = k * (w + gap)
            c.setStrokeColor(NAVY); c.setLineWidth(0.9); c.setFillColor(CARD)
            c.roundRect(x, 0, w, 2.0 * cm, 0.3 * cm, fill=1, stroke=1)
            c.setFillColor(NAVY); c.setFont("Oswald-Medium", 28)
            c.drawCentredString(x + w / 2, 1.0 * cm, big)
            c.setFillColor(INK); c.setFont("Poppins-Regular", 7.8)
            c.drawCentredString(x + w / 2, 0.45 * cm, small)


BUL = ParagraphStyle("BUL", parent=B, leftIndent=14, bulletIndent=2, spaceAfter=2.5, bulletFontName="Poppins-SemiBold", bulletColor=NAVY)


def bullets(items):
    for t in items:
        S.append(Paragraph(t, BUL, bulletText="\u2022"))
    S.append(Spacer(1, 2))


def p(t): S.append(Paragraph(t, B))
def h1(t): S.append(H1Block(t))
def h2(t): S.append(Paragraph(t, H2))


def fig(name, width_cm, caption):
    path = os.path.join(RES, name)
    from PIL import Image as PI
    w, h = PI.open(path).size
    t = Table([[Image(path, width=width_cm * cm, height=width_cm * cm * h / w)], [Paragraph(caption, CAP)]],
              colWidths=[W - 4 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CARD), ("BOX", (0, 0), (-1, -1), 0.9, NAVY),
                           ("ROUNDEDCORNERS", [8, 8, 8, 8]), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                           ("TOPPADDING", (0, 0), (-1, 0), 10), ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
                           ("TOPPADDING", (0, 1), (-1, 1), 2), ("BOTTOMPADDING", (0, 1), (-1, 1), 9)]))
    S.append(KeepTogether([t, Spacer(1, 10)]))


def fig2(a, b, width_cm, caption):
    """Two figures side by side in one card."""
    from PIL import Image as PI
    cells = []
    for n in (a, b):
        w, h = PI.open(os.path.join(RES, n)).size
        cells.append(Image(os.path.join(RES, n), width=width_cm * cm, height=width_cm * cm * h / w))
    t = Table([cells, [Paragraph(caption, CAP), ""]], colWidths=[(W - 4 * cm) / 2] * 2)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CARD), ("BOX", (0, 0), (-1, -1), 0.9, NAVY),
                           ("ROUNDEDCORNERS", [8, 8, 8, 8]), ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                           ("VALIGN", (0, 0), (-1, 0), "MIDDLE"), ("SPAN", (0, 1), (1, 1)),
                           ("TOPPADDING", (0, 0), (-1, 0), 10), ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
                           ("BOTTOMPADDING", (0, 1), (-1, 1), 9)]))
    S.append(KeepTogether([t, Spacer(1, 10)]))


def table(rows, widths=None, head=True):
    data = [[Paragraph(str(v), ParagraphStyle("h", parent=CELL, fontName="Poppins-SemiBold", textColor=CREAM) if (head and i == 0)
                       else CELL) for v in row] for i, row in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
          ("LEFTPADDING", (0, 0), (-1, -1), 6), ("LINEBELOW", (0, 0), (-1, -1), 0.4, GRID),
          ("BOX", (0, 0), (-1, -1), 0.9, NAVY), ("ROUNDEDCORNERS", [6, 6, 6, 6])]
    if head:
        st += [("BACKGROUND", (0, 0), (-1, 0), NAVY)]
    for i in range(1 if head else 0, len(rows)):
        st.append(("BACKGROUND", (0, i), (-1, i), CARD if i % 2 else CREAM))
    t.setStyle(TableStyle(st))
    S.append(KeepTogether([t, Spacer(1, 9)]))


ms = lambda d, k: f"{d[k][0]:.2f} ± {d[k][1]:.2f}"
fp = R["final_paper_config"]
ft = R["final_taguchi_config"]
agg, aggt = fp["mean_std_percent"], ft["mean_std_percent"]
cm_ = fp["pooled_confusion"]
(TN, FP), (FN, TP) = cm_
tg = R["taguchi"]
sweep = R["neuron_sweep"]
parts = ["50/25/25", "60/20/20", "70/15/15", "80/10/10"]


# ---------------------------------------------------------------- page templates
def cover_page(c, d):
    c.setFillColor(NAVY); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(CREAM); c.setStrokeColor(CREAM)
    c.setFont("Poppins-Regular", 8.5)
    c.drawString(2 * cm, H - 1.6 * cm, "Machine Learning")
    c.drawRightString(W - 2 * cm, H - 1.6 * cm, "Project 1  |  Artificial Neural Networks")
    c.setLineWidth(0.6); c.line(2 * cm, H - 2.0 * cm, W - 2 * cm, H - 2.0 * cm)
    star(c, W - 4.3 * cm, H - 5.4 * cm, 2.5 * cm, 12, 0.3)
    c.setFont("Oswald-Regular", 66)
    y = H - 10.2 * cm
    for ln in ("ANN for Breast", "Cancer", "Classification"):
        c.drawString(2 * cm, y, ln)
        y -= 67
    c.setLineWidth(0.9); c.line(2 * cm, y - 0.2 * cm, 3 * cm, y - 0.2 * cm)
    c.setFont("Poppins-Regular", 12.5)
    c.drawString(3.4 * cm, y - 0.05 * cm, "Reproducing and stress-testing a Taguchi-tuned")
    c.drawString(3.4 * cm, y - 0.75 * cm, "neural network on the WDBC dataset")
    c.setFont("Poppins-SemiBold", 9)
    c.drawString(2 * cm, 6.2 * cm, "Reference article")
    c.setFont("Poppins-Regular", 9)
    c.drawString(2 * cm, 5.6 * cm, "Rahman, Muniyandi, Albashish, Rahman, Usman (2021)")
    c.drawString(2 * cm, 5.05 * cm, "PeerJ Computer Science 7:e344")
    c.setFont("Poppins-SemiBold", 9.5)
    c.drawString(2 * cm, 3.7 * cm, "Group members:  ______________________________")
    star(c, 2.35 * cm, 2.1 * cm, 0.5 * cm, 4, 0.22)
    c.line(3.4 * cm, 2.1 * cm, W - 2 * cm, 2.1 * cm)


def body_page(c, d):
    c.setFillColor(CREAM); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(MUTED); c.setFont("Poppins-Regular", 7.5)
    c.drawString(2 * cm, H - 1.25 * cm, "ANN for Breast Cancer Classification")
    c.setStrokeColor(NAVY); c.setLineWidth(0.6)
    c.line(2 * cm, H - 1.6 * cm, W - 2 * cm, H - 1.6 * cm)
    c.circle(W - 2.25 * cm, H - 1.2 * cm, 0.3 * cm, fill=0, stroke=1)
    c.setFillColor(NAVY); c.setFont("Poppins-Regular", 7.5)
    c.drawCentredString(W - 2.25 * cm, H - 1.29 * cm, str(d.page))


class Doc(BaseDocTemplate):
    def __init__(self, fn):
        super().__init__(fn, pagesize=A4, title="ANN for Breast Cancer Classification (WDBC)", author="")
        full = Frame(2 * cm, 2 * cm, W - 4 * cm, H - 4.2 * cm, leftPadding=0, rightPadding=0, topPadding=0,
                     bottomPadding=0, id="body")
        self.addPageTemplates([PageTemplate("cover", [Frame(2 * cm, 2 * cm, 1, 1, id="x")], onPage=cover_page),
                               PageTemplate("body", [full], onPage=body_page)])



S.append(NextPageTemplate("body"))
S.append(PageBreak())
h1("1. Introduction")
p("<b>Problem and context.</b> According to the reference article, breast cancer is the leading cause of cancer death "
  "among women, and early, accurate diagnosis is decisive for treatment. Computer-aided diagnosis (CAD) systems can "
  "support physicians by classifying a tumour as benign or malignant from measurements of a fine-needle aspirate "
  "(FNA). This project studies one such classifier: a feed-forward artificial neural network (ANN) with a single "
  "hidden layer, applied to the Wisconsin Diagnostic Breast Cancer (WDBC) dataset.")
p("<b>Motivation.</b> The reference article, Rahman et al. (2021), proposes to choose the number of hidden neurons "
  "with the Taguchi method and reports 98.8% test accuracy with 15 hidden neurons. A result this precise on a "
  "569-sample dataset deserves an independent check, and a missed malignant tumour is a costly error, so the "
  "evaluation must look beyond accuracy.")
p("<b>Objectives.</b> (i) Build and train the ANN classifier described in the article; (ii) tune its "
  "hyperparameters, including with a genuine Taguchi orthogonal-array design; (iii) evaluate it with accuracy, "
  "precision, recall, F1-score, confusion matrix and ROC-AUC; and (iv) check critically whether the article's "
  "claims hold in our reproduction.")

h1("2. Literature Review")
p("<b>Reference article.</b> Rahman, Muniyandi, Albashish, Rahman and Usman, 'Artificial neural network with "
  "Taguchi method for robust classification model to improve classification accuracy of breast cancer', "
  "PeerJ Computer Science 7:e344 (2021). The authors argue that the number of hidden neurons controls "
  "under- and over-fitting and use the Taguchi method, a design-of-experiments technique based on orthogonal "
  "arrays and signal-to-noise (S/N) ratios, to select it. They sweep 10 to 20 neurons over four "
  "train/validation/test partitions (50/25/25, 60/20/20, 70/15/15, 80/10/10), conclude that 15 neurons with "
  "the 70/15/15 partition is best, and report an average test accuracy of 98.8% over 30 runs and 98.7% in "
  "10-fold cross-validation. They benchmark against 20 preset classifiers (their Table 5) and seven methods from the literature (their Table 6).")
p("<b>Main contributions of the article.</b> (1) The 'Improved-ANN' (IANN): a single-hidden-layer network whose "
  "hidden size is chosen with the Taguchi method (15 neurons); (2) the finding that a 70/15/15 "
  "train/validation/test partition works best; (3) a reported 98.8% test accuracy, above the 20 preset "
  "classifiers of its Table 5 and the seven literature methods of its Table 6.")
p("<b>Related work cited by the article.</b> Accuracies on WDBC as listed in its Table 6. Earlier Taguchi-for-ANN "
  "studies used the method to set back-propagation parameters, reduce training time and design feed-forward "
  "networks. The article identifies two gaps: low accuracy of earlier models and the lack of a principled "
  "choice of hidden-layer size.")
table([["Method", "Authors (year)", "Accuracy"],
       ["GA-based ANN", "Aalaei et al. (2016)", "96.50%"],
       ["SMO", "Salama and Abdelhalim (2012)", "97.70%"],
       ["PSO + KNN", "Xue, Zhang and Browne (2014)", "92.98%"],
       ["Memetic algorithm + SVM", "Nekkaa and Boughaci (2015)", "97.88% (97.85% in its text)"],
       ["APSO-optimised NN (20 hidden neurons, 70/30 split)", "Quy et al. (2020)", "98.24%"],
       ["KNN", "Amrane et al. (2018)", "97.51%"],
       ["SV-NB-3-MetaClassifier", "Abdar et al. (2020)", "98.07%"],
       ["Proposed IANN (15 hidden neurons)", "Rahman et al. (2021)", "98.80%"]],
      [7.2 * cm, 5.3 * cm, 4.5 * cm])
p("<b>Critical reading of the article.</b> Our close reading found several points that limit how strongly its "
  "conclusions can be trusted:")
bullets([
  "<b>Not a real Taguchi design.</b> The 'orthogonal array' in its Table 1 is a one-hot (identity-like) matrix "
  "with 20 columns, so each run switches on a single neuron count. This is effectively a one-factor sweep, not a "
  "fractional-factorial design, and no S/N ratio is reported.",
  "<b>31 inputs, 30 features.</b> It states 31 input neurons while WDBC has 30 features (the extra column is "
  "presumably the ID or the label).",
  "<b>Inconsistent split.</b> 70/15/15 of the whole set in one place, but 399 training and 170 test samples (70/30) "
  "with a further split in another.",
  "<b>Vague preprocessing.</b> Only described as 'filtered to remove noise'.",
  "<b>No uncertainty.</b> Gains of fractions of a percentage point are given without confidence intervals or "
  "significance tests, although a 15% test set of 569 samples contains only about 85 cases, so one error changes "
  "accuracy by about 1.2 points.",
  "<b>Pronounced peak at 15 neurons.</b> Its Table 2 shows, for the 70/15/15 partition, validation accuracy of "
  "93.1% at 10 neurons, 98.3% at 15 and 96.3% at 20. This is the central evidence for its conclusion; our "
  "reproduction does not show such a peak. These points motivate the critical analysis in Section 7."])

h1("3. Dataset Description")
p("The Wisconsin Diagnostic Breast Cancer (WDBC) dataset (UCI Machine Learning Repository, dataset 17) "
  "contains <b>569 samples</b>: <b>357 benign</b> and <b>212 malignant</b>, with <b>30 real-valued features</b> "
  "and no missing values. Features are computed from digitised FNA images of cell nuclei: for each of ten "
  "characteristics (radius, texture, perimeter, area, smoothness, compactness, concavity, concave points, "
  "symmetry, fractal dimension) the mean, the standard error and the 'worst' (mean of the three largest "
  "values) are given. The class balance is 62.7% / 37.3%, so accuracy alone can hide poor recall on the "
  "minority (malignant) class; we therefore also report precision, recall, F1 and AUC with malignant as the "
  "positive class. The data are loaded with <font face='Courier'>sklearn.datasets.load_breast_cancer</font>, "
  "which ships the same data, so no download is needed.")

h1("4. Methodology")
h2("4.1 Network")
p("One hidden layer with sigmoid activation and a two-neuron softmax output (benign / malignant), trained with "
  "cross-entropy loss, as in the article. <b>Justification.</b> One hidden layer is what the article studies and "
  "is enough for a 30-feature, two-class problem. Softmax with cross-entropy is the standard pairing for "
  "classification and delivers class probabilities, which the ROC-AUC needs. Inputs are scaled to [-1, 1], because "
  "sigmoid units saturate on large inputs and the 30 features have very different ranges (area against fractal "
  "dimension); the minimum and maximum are fitted on the training split only, to avoid leakage. This mirrors "
  "MATLAB's default mapminmax.")
h2("4.2 Training and early stopping")
p("Full-batch gradient descent with momentum; after every epoch the validation cross-entropy is computed, "
  "training stops after 50 epochs without improvement (maximum 3000) and the weights with the lowest validation "
  "loss are restored. The test set is never used for training or model selection. <b>Justification.</b> The "
  "training set is small (about 400 samples), so full-batch updates are cheap and deterministic. Momentum speeds "
  "up convergence. Early stopping on the validation loss limits overfitting without an extra regulariser, and the "
  "patience of 50 epochs avoids stopping on a short plateau. A learning rate of 0.1 and momentum of 0.9 are common "
  "defaults for sigmoid networks; the article gives no optimiser settings, so these are our choice, and the Taguchi "
  "study below explores them.")
h2("4.3 Hyperparameter tuning")
p("<b>Replication of the article's sweep.</b> 10 to 20 hidden neurons for each of the four partitions, mean "
  "validation accuracy over 10 seeds, so that our results are comparable with the article's Table 2. "
  "<b>Real Taguchi design.</b> An L9(3<super>4</super>) orthogonal array over four factors with three levels each: "
  "hidden neurons {10, 15, 20}, learning rate {0.01, 0.1, 0.5}, momentum {0, 0.5, 0.9} and partition "
  "{60/20/20, 70/15/15, 80/10/10}. Each of the 9 runs is repeated with 5 seeds and scored by the "
  "larger-is-better S/N ratio, S/N = -10 log10( mean( 1/y<super>2</super> ) ), with y the validation accuracy. The "
  "level with the highest mean S/N per factor is selected.")
p("<b>Justification.</b> A full factorial of four 3-level factors needs 81 configurations; the L9 array covers the "
  "same four factors in 9 runs and still estimates each factor's main effect, which is the purpose of Taguchi's "
  "method. The larger-is-better S/N ratio is dominated by the weakest repeats, so it favours configurations that "
  "are accurate and also stable across seeds. The neuron levels bracket the article's range and its optimum of "
  "15; the learning-rate levels span a factor of 50 because the learning rate usually matters most for gradient "
  "descent; an L9 array takes three levels per factor, so we kept the three largest of the article's four "
  "partitions. All splits are stratified so that every subset keeps the 62.7% / 37.3% class ratio.")

h1("5. Implementation")
p("<b>Tools.</b> Python 3.12; the ANN is written in PyTorch 2.15 (<font face='Courier'>src/ann.py</font>); "
  "scikit-learn provides the dataset loader, the splits and the metrics; NumPy and matplotlib handle arrays and "
  "figures. All experiments are in <font face='Courier'>src/run_experiments.py</font> with fixed seeds, the "
  "figures in <font face='Courier'>src/make_figures.py</font>, and all numbers in this report are read from "
  "<font face='Courier'>results/results.json</font> by the report generator. The README explains installation "
  "and how to run everything.")
p("<b>Architecture.</b> A fully connected 30-15-2 network with 497 trainable parameters.")
table([["Layer", "Size", "Activation", "Trainable parameters"],
       ["Input", "30 features", "scaling to [-1, 1]", "0"],
       ["Hidden", "15 neurons", "sigmoid", "30 x 15 + 15 = 465"],
       ["Output", "2 neurons", "softmax", "15 x 2 + 2 = 32"],
       ["Total", "", "", "497"]], [3 * cm, 4 * cm, 4.5 * cm, 5.5 * cm])
p("<b>Technical details.</b> Weights are initialised from a zero-mean normal with standard deviation "
  "1/sqrt(fan-in) and biases at zero. The loss is cross-entropy, the optimiser is full-batch SGD with momentum, "
  "the best-validation weights are restored after early stopping, the predicted class is the arg-max of the "
  "softmax, and the malignant-class probability is used for the ROC-AUC.")
S.append(Paragraph("<b>Deviations from the article</b> (they used MATLAB R2017b, patternnet): different software; "
                   "gradient descent with momentum 0.9 and learning rate 0.1 because the article gives no "
                   "optimiser settings; stratified splits; our own early-stopping rule; 30 input features "
                   "instead of its stated 31; unspecified 'noise filtering' omitted.", B))

h1("6. Experiments")
p("<b>Protocol.</b> Each run draws a stratified random 70/15/15 split (training / validation / test). The ANN "
  "trains on the training part, stops early on the validation part, and is scored once on the test part. The "
  "procedure is repeated for seeds 0 to 29 and results are reported as mean ± standard deviation; the article also "
  "uses 30 runs. Repetition matters because a 15% test set holds only about 85 samples. The configuration chosen "
  "by the Taguchi study is evaluated in exactly the same way.")
table([["Hyperparameter", "Value", "Origin"],
       ["Hidden neurons", "15", "article"],
       ["Partition (train/val/test)", "70/15/15", "article"],
       ["Learning rate", "0.1", "ours (the article gives none)"],
       ["Momentum", "0.9", "ours"],
       ["Batch", "full batch", "ours"],
       ["Maximum epochs / patience", "3000 / 50", "ours"],
       ["Input scaling", "[-1, 1], fitted on training split", "MATLAB mapminmax default"],
       ["Seeds", "0 to 29", "ours"]], [5.5 * cm, 6 * cm, 5.5 * cm])
p("These values were set once and were not tuned on the test sets. The tuning experiments (the neuron sweep and the "
  "Taguchi L9 study) are described in Section 4.3 and use the validation sets only.")
p("<b>Evaluation strategy.</b> Accuracy, precision, recall, F1-score and ROC-AUC, with malignant as the positive "
  "class and a 0.5 decision threshold; a confusion matrix pooled over the 30 test sets; the ROC curve of run 0; "
  "and the training and validation loss curves.")

h1("7. Results and Discussion")
h2("7.1 Hidden-neuron sweep (replication of the article's Table 2)")
p("Mean validation accuracy (%) over 10 seeds, per train/validation/test partition.")
rows = [["Neurons"] + parts]
for hh in range(10, 21):
    rows.append([hh] + [f"{sweep[f'{q}|{hh}'][1]:.2f}" for q in parts])
table(rows, [2 * cm] + [3.2 * cm] * 4)
fig("neuron_sweep.png", 11, "Figure 1. Validation accuracy vs hidden neurons (mean of 10 seeds).")
spread = {q: max(sweep[f"{q}|{hh}"][1] for hh in range(10, 21)) - min(sweep[f"{q}|{hh}"][1] for hh in range(10, 21))
          for q in parts}
bestn = {q: max(range(10, 21), key=lambda hh: sweep[f"{q}|{hh}"][1]) for q in parts}
p(f"Within every partition the validation accuracy is nearly flat: the spread between the best and worst neuron "
  f"count is only {min(spread.values()):.2f} to {max(spread.values()):.2f} percentage points. The best count "
  f"per partition is {', '.join(f'{q}: {bestn[q]}' for q in parts)}. <b>We therefore do not reproduce the "
  f"article's clear peak at 15 neurons.</b> The validation sets hold 57 to 142 samples "
  f"(85 for 70/15/15), so one sample is worth 0.7 to 1.8 points and these differences are within noise. The 70/15/15 partition has the highest validation "
  f"accuracy, which agrees with the article, but note that validation accuracy also drives early stopping and "
  f"is therefore optimistic.")

h2("7.2 Taguchi L9 design")
rows = [["Run", "Neurons", "LR", "Momentum", "Partition", "Val acc (%)", "S/N (dB)"]]
for i, r in enumerate(tg["runs"], 1):
    c = r["cfg"]
    rows.append([i, c["neurons"], c["lr"], c["momentum"], c["partition"], f"{r['mean_val_acc']:.2f}", f"{r['snr']:.3f}"])
table(rows)
rows = [["Factor", "Level 1", "Level 2", "Level 3", "Selected"]]
for n_, v in tg["mean_snr_per_level"].items():
    rows.append([n_] + [f"{tg['levels'][n_][i]}: {v[i]:.3f}" for i in range(3)] + [tg["best"][n_]])
table(rows)
fig("taguchi_snr.png", 15, "Figure 2. Mean S/N ratio per factor level (higher is better).")
rng = {n_: max(v) - min(v) for n_, v in tg["mean_snr_per_level"].items()}
p(f"The ranges of mean S/N across levels are {', '.join(f'{k}: {v:.3f} dB' for k, v in rng.items())}. "
  f"The learning rate has the largest effect (lr 0.01 is clearly worst; we did not investigate why, but slow "
  f"convergence within the epoch limit is a plausible cause). For the number of neurons, 10 is worse than 15 "
  f"and 20, which are indistinguishable; the partition effect comes from 60/20/20 being worst. The selected levels (neurons={tg['best']['neurons']}, "
  f"lr={tg['best']['lr']}, momentum={tg['best']['momentum']}, partition={tg['best']['partition']}) differ from "
  f"the article's choice of 15 neurons. Caveat: each run uses 5 seeds and a validation set of 57 to 114 "
  f"samples, so S/N differences of a few tenths of a dB between the upper two levels are not statistically "
  f"reliable; only the weakest levels (lr 0.01, momentum 0) are clearly inferior. In addition, 'partition' as a "
  f"factor changes the size and content of the validation set, so its S/N values are not measured on a common "
  f"yardstick and its effect should be read with caution.")

h2("7.3 Final model: 30 runs at 70/15/15")
rows = [["Metric (%)", "Article config (15 neurons, lr 0.1, mom 0.9)",
         f"Taguchi config ({tg['best']['neurons']} neurons, lr {tg['best']['lr']}, mom {tg['best']['momentum']})"]]
for k, nm in [("acc", "Accuracy"), ("precision", "Precision"), ("recall", "Recall"), ("f1", "F1-score"), ("auc", "ROC-AUC")]:
    rows.append([nm, ms(agg, k), ms(aggt, k)])
table(rows, [3 * cm, 7 * cm, 7 * cm])
p(f"Mean ± standard deviation over 30 runs (test sets of about 85 samples each). With the article's "
  f"configuration we obtain <b>{agg['acc'][0]:.2f}% accuracy</b>, {agg['precision'][0]:.2f}% precision, "
  f"{agg['recall'][0]:.2f}% recall, {agg['f1'][0]:.2f}% F1 and {agg['auc'][0]:.2f}% AUC. The article reports 98.8% "
  f"accuracy; <b>our result is {98.8 - agg['acc'][0]:.1f} points lower and is not reproduced</b>. The gap is "
  f"larger than the run-to-run standard deviation ({agg['acc'][1]:.2f} points). The Taguchi-selected "
  f"configuration is not better on the test sets ({aggt['acc'][0]:.2f}% vs {agg['acc'][0]:.2f}%), which is "
  f"expected given the noise level discussed above.")
fig2("confusion_matrix.png", "roc_curve.png", 6.8, "Figure 3 (left). Pooled confusion matrix over 30 test sets (article configuration), malignant = positive class. Figure 4 (right). ROC curve of run 0 (test set).")
p(f"Pooled over the 30 test sets: {TN} benign correctly classified, {FP} benign flagged as malignant (false "
  f"positives), <b>{FN} malignant missed (false negatives)</b> and {TP} malignant detected. The pooled recall for "
  f"malignant tumours is {TP / (TP + FN) * 100:.1f}% and the false-negative count is {FN / FP:.1f} times the "
  f"false-positive count. In a diagnostic setting a missed malignancy is the more costly error, as the article "
  f"itself notes in its conclusions, so this asymmetry matters more than the headline accuracy. The default "
  f"0.5 decision threshold was used; lowering it would trade false positives for fewer misses but we did not "
  f"tune it.")

p(f"The AUC of {agg['auc'][0]:.2f}% shows that the ranking of cases is very good even though the thresholded "
  f"recall is limited; this also indicates that a better operating point exists. Test accuracy varies from run to "
  f"run with a standard deviation of {agg['acc'][1]:.2f} points; Figure 5 shows the early-stopping point of run 0.")
fig("training_curve.png", 9.5, "Figure 5. Training and validation cross-entropy of run 0 with the early-stopping point.")

h2("7.4 Why do our results differ from the article?")
p("We can only offer hypotheses, which we did not test: (a) MATLAB's training algorithm and its stopping "
  "rules differ from our gradient descent with momentum; (b) the article's "
  "unspecified preprocessing ('filtering noise') may have changed the inputs; (c) its partition description is "
  "internally inconsistent (Section 2), so we cannot be sure which test set the 98.8% refers to; (d) "
  "selecting the best neuron count on small validation sets inflates reported numbers; (e) we used stratified "
  "splits and seeds 0-29, which can shift results by about one standard deviation. Our own early-stopping "
  "patience and optimiser settings were not tuned, so a better-tuned ANN might close part of the gap; we "
  "have not shown this.")

h1("8. Conclusion")
p("We implemented the article's single-hidden-layer ANN in PyTorch, replicated its neuron sweep, added a proper "
  "Taguchi L9 design with S/N ratios, and evaluated it over 30 repeated splits with accuracy, precision, recall, "
  "F1, ROC-AUC and a confusion matrix.")
S.append(StatTiles([(f"{agg['acc'][0]:.1f}%", "test accuracy (article: 98.8%)"), (f"{agg['auc'][0]:.1f}%", "ROC-AUC"),
                    (f"{TP / (TP + FN) * 100:.1f}%", "recall on malignant tumours")]))
S.append(Spacer(1, 10))
h2("Main findings")
bullets([f"The ANN reaches {agg['acc'][0]:.1f}% test accuracy and {agg['auc'][0]:.1f}% AUC: strong, but "
         f"{98.8 - agg['acc'][0]:.1f} points below the article's 98.8%, which we could not reproduce.",
         "Between 10 and 20 hidden neurons there is no measurable effect beyond noise, so the 'optimal 15 neurons' "
         "claim is not supported.",
         "In the Taguchi design the learning rate has the largest effect.",
         f"Recall is the weak point: {FN} malignant tumours were missed against {FP} false alarms."])
h2("Limitations")
bullets(["One dataset; test sets of about 85 samples.",
         "Tuning and testing reuse the same 569 samples (no nested validation); the 30 runs overlap in data.",
         "No significance tests; our optimiser settings are our own."])
h2("Possible future improvements")
bullets(["Repeated nested cross-validation with confidence intervals.",
         "Tuning the decision threshold to favour recall.",
         "Feature selection, as suggested by the article.",
         "Testing on an independent breast cancer dataset."])

h1("References")
for r in [
    "Rahman, M.A., Muniyandi, R.C., Albashish, D., Rahman, M.M., Usman, O.L. (2021). Artificial neural network with Taguchi method for robust classification model to improve classification accuracy of breast cancer. PeerJ Computer Science 7:e344. https://doi.org/10.7717/peerj-cs.344",
    "Wolberg, W.H., Street, W.N., Mangasarian, O.L. (1995). Breast Cancer Wisconsin (Diagnostic). UCI Machine Learning Repository, dataset 17. https://archive.ics.uci.edu/dataset/17",
    "Taguchi, G. (1986). Introduction to Quality Engineering. Asian Productivity Organization.",
    "Paszke, A. et al. (2019). PyTorch: An imperative style, high-performance deep learning library. NeurIPS.",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. JMLR 12, 2825-2830.",
    "PyTorch documentation. https://pytorch.org/docs/stable/ and scikit-learn user guide. https://scikit-learn.org/stable/user_guide.html",
]:
    S.append(Paragraph(r, REF))



Doc(os.path.join(HERE, "report.pdf")).build(S)
print("report.pdf written")
