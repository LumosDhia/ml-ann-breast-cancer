# ANN with Taguchi-style tuning for breast cancer classification (WDBC)

Reproduction and extension of Rahman et al., "Artificial neural network with Taguchi method for robust classification model to improve classification accuracy of breast cancer", PeerJ Computer Science 7:e344 (2021), https://doi.org/10.7717/peerj-cs.344

## What this project does

- Builds the paper's ANN: 30 inputs, one sigmoid hidden layer, 2 softmax outputs, cross-entropy loss, full-batch gradient descent with early stopping on a validation set.
- Replicates the paper's hidden-neuron sweep (10 to 20 neurons) over four train/validation/test partitions.
- Adds a real Taguchi L9(3^4) orthogonal-array design with signal-to-noise ratios to tune neurons, learning rate, momentum and partition.
- Evaluates 30 repeated runs with accuracy, precision, recall, F1, ROC-AUC, confusion matrix and ROC curve.

## Team

Three person team, general roles:

- Dhia: the ANN itself (`src/ann.py`), the training and early stopping, and the experiment runner (`src/run_experiments.py`).
- Ayoub: the paper replication and the Taguchi L9 design, signal-to-noise analysis, repeated runs and baseline comparison.
- Amenallah: the figures (`src/make_figures.py`), the PDF report, the slides and the notebook.

## References

- Rahman, M.A., Muniyandi, R.C., Albashish, D., Rahman, M.M., Usman, O.L. (2021). PeerJ Computer Science 7:e344.
- Wolberg, W.H., Street, W.N., Mangasarian, O.L. (1995). WDBC dataset, UCI Machine Learning Repository.
