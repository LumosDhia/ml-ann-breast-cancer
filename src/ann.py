"""Single-hidden-layer ANN (PyTorch, runs on GPU when available), following
Rahman et al. (2021): sigmoid hidden layer, 2-neuron softmax output,
cross-entropy loss, full-batch gradient descent with early stopping on a
validation set."""
import numpy as np
import torch

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class ANN:
    def __init__(self, hidden=15, lr=0.1, momentum=0.9, max_epochs=3000,
                 patience=50, seed=0):
        self.hidden, self.lr, self.momentum = hidden, lr, momentum
        self.max_epochs, self.patience, self.seed = max_epochs, patience, seed

    # ---- scaling to [-1, 1] (same as MATLAB patternnet's mapminmax) ----
    def _fit_scaler(self, X):
        self.lo, self.hi = X.min(0), X.max(0)
        self.hi = np.where(self.hi == self.lo, self.lo + 1, self.hi)

    def _t(self, X):
        Z = 2 * (X - self.lo) / (self.hi - self.lo) - 1
        return torch.as_tensor(Z, dtype=torch.float32, device=DEVICE)

    def _logits(self, X):
        return torch.sigmoid(X @ self.W1 + self.b1) @ self.W2 + self.b2

    def fit(self, X, y, Xv, yv):
        g = torch.Generator().manual_seed(self.seed)
        self._fit_scaler(X)
        Xt, Xvt = self._t(X), self._t(Xv)
        yt = torch.as_tensor(y, dtype=torch.long, device=DEVICE)
        yvt = torch.as_tensor(yv, dtype=torch.long, device=DEVICE)
        d = Xt.shape[1]
        mk = lambda *s, sc: (torch.randn(*s, generator=g) * sc).to(DEVICE).requires_grad_()
        self.W1 = mk(d, self.hidden, sc=1 / np.sqrt(d))
        self.b1 = torch.zeros(self.hidden, device=DEVICE, requires_grad=True)
        self.W2 = mk(self.hidden, 2, sc=1 / np.sqrt(self.hidden))
        self.b2 = torch.zeros(2, device=DEVICE, requires_grad=True)
        params = [self.W1, self.b1, self.W2, self.b2]
        opt = torch.optim.SGD(params, lr=self.lr, momentum=self.momentum)
        ce = torch.nn.functional.cross_entropy
        best, best_params, bad = float("inf"), None, 0
        self.history = {"train": [], "val": []}
        for ep in range(self.max_epochs):
            opt.zero_grad()
            loss = ce(self._logits(Xt), yt)      # full-batch gradient descent
            loss.backward()
            opt.step()
            with torch.no_grad():
                tl = ce(self._logits(Xt), yt).item()
                vl = ce(self._logits(Xvt), yvt).item()
            self.history["train"].append(tl)
            self.history["val"].append(vl)
            if vl < best - 1e-6:
                best, bad = vl, 0
                best_params = [p.detach().clone() for p in params]
            else:
                bad += 1
                if bad >= self.patience:
                    break
        with torch.no_grad():
            for p, b in zip(params, best_params):
                p.copy_(b)
        self.best_epoch = int(np.argmin(self.history["val"])) + 1
        return self

    def predict_proba(self, X):
        with torch.no_grad():
            return torch.softmax(self._logits(self._t(X)), dim=1).cpu().numpy()

    def predict(self, X):
        return self.predict_proba(X).argmax(1)
