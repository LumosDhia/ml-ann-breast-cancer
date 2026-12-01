# ANN with Taguchi-style tuning for breast cancer classification (WDBC)

Reproduction and extension of Rahman et al., "Artificial neural network with Taguchi method for robust classification model to improve classification accuracy of breast cancer", PeerJ Computer Science 7:e344 (2021), https://doi.org/10.7717/peerj-cs.344

## What this project does

- Builds the paper's ANN: 30 inputs, one sigmoid hidden layer, 2 softmax outputs, cross-entropy loss, full-batch gradient descent with early stopping on a validation set.
- Replicates the paper's hidden-neuron sweep (10 to 20 neurons) over four train/validation/test partitions.
- Adds a real Taguchi L9(3^4) orthogonal-array design with signal-to-noise ratios to tune neurons, learning rate, momentum and partition.
- Evaluates 30 repeated runs with accuracy, precision, recall, F1, ROC-AUC, confusion matrix and ROC curve.

## Dataset

Wisconsin Diagnostic Breast Cancer (WDBC): 569 samples, 30 features, 357 benign and 212 malignant. Source: https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic . The code loads the identical data through `sklearn.datasets.load_breast_cancer`, so no download is needed.

## Install

Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The ANN trains on the GPU when PyTorch finds CUDA and falls back to the CPU otherwise. The device used is printed at the start and saved in `results/results.json`.

## Run

```bash
python src/run_experiments.py   # all experiments, writes results/results.json (and plain figures)
python src/make_figures.py      # redraws every figure in the report style (retrains run 0 for the ROC and training curve)
```

`results.json` and the figures are written to `results/`. `run_experiments.py` also computes a 10-fold cross-validation and seven baseline classifiers; they are stored in `results.json` but are not part of the report or the slides. Every run uses fixed seeds, so results should be reproducible on the same hardware and library versions; we ran the full suite once and have not re-run it to confirm bit-identical output (GPU floating point can differ between devices).

## Rebuild the report and the slides

Both are generated from `results/results.json`, so no number is typed by hand.

```bash
pip install -r requirements-report.txt
python report/build_report.py        # A4 PDF
python presentation/build_pptx.py    # PowerPoint
```

The design uses the Oswald and Poppins fonts (SIL Open Font License), included in `fonts/`. The PDF embeds them. To see the PowerPoint as designed, install the fonts in `fonts/` on the machine that opens it.

## Layout

- `notebooks/ann_breast_cancer.ipynb`: step by step walkthrough (data, training, metrics, saved results).
- `src/ann.py`: the ANN (PyTorch).
- `src/run_experiments.py`: all experiments.
- `src/make_figures.py`: all figures, in the report style.
- `results/`: generated figures and numbers.
- `report/`: the PDF report (A4) and its source.
- `presentation/`: the PowerPoint and its source.
- `fonts/`: Oswald and Poppins.

## Team

Three person team, general roles:

- Dhia: the ANN itself (`src/ann.py`), the training and early stopping, and the experiment runner (`src/run_experiments.py`).
- Ayoub: the paper replication and the Taguchi L9 design, signal-to-noise analysis, repeated runs and baseline comparison.
- Amenallah: the figures (`src/make_figures.py`), the PDF report, the slides and the notebook.

## References

- Rahman, M.A., Muniyandi, R.C., Albashish, D., Rahman, M.M., Usman, O.L. (2021). PeerJ Computer Science 7:e344.
- Wolberg, W.H., Street, W.N., Mangasarian, O.L. (1995). WDBC dataset, UCI Machine Learning Repository.
