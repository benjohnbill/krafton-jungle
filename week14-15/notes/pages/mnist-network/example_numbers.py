"""Print every number the MNIST network Notes show (forward, loss, backward, update).

Runs the assignment's real TwoLayerNet, SoftmaxWithLoss, and SGD on the
hand-calculation example: image samples A, B, C with two pixels each.
Run: python3 week14-15/notes/pages/mnist-network/example_numbers.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mnist" / "src"))

from losses import SoftmaxWithLoss  # noqa: E402
from network import TwoLayerNet  # noqa: E402
from optimizers import SGD  # noqa: E402

# Rows are image samples A, B, C. Columns are pixel 0 and pixel 1.
EXAMPLE_X = np.array([[2.0, 1.0], [1.0, 2.0], [3.0, 1.0]])
EXAMPLE_Y = np.array([0, 1, 0])


def build():
    model = TwoLayerNet(input_size=2, hidden_size=2, output_size=2)
    model.params["W1"][...] = [[1, -1], [-1, 1]]
    model.params["b1"][...] = 0
    model.params["W2"][...] = [[1, 0], [2, 1]]
    model.params["b2"][...] = 0
    return model


def show(name, value):
    print(f"{name} {np.shape(value)}:\n{np.asarray(value)}")


def main():
    np.set_printoptions(precision=6, suppress=True)
    model = build()
    affine1, relu, affine2 = model.layers

    z = affine1.forward(EXAMPLE_X)
    h = relu.forward(z)
    logits = affine2.forward(h)
    criterion = SoftmaxWithLoss()
    loss = criterion.forward(logits, EXAMPLE_Y)
    correct = criterion.y_prob[np.arange(len(EXAMPLE_Y)), EXAMPLE_Y]

    G = criterion.backward()
    dh = affine2.backward(G)
    dz = relu.backward(dh)
    affine1.backward(dz)

    for name, value in [
        ("z", z), ("mask", relu.mask), ("h", h), ("logits", logits),
        ("y_prob", criterion.y_prob), ("correct", correct), ("-log(correct)", -np.log(correct)),
        ("G", G), ("dW2", affine2.dW), ("db2", affine2.db), ("dh", dh), ("dz", dz),
        ("dW1", affine1.dW), ("db1", affine1.db),
    ]:
        show(name, value)
    print(f"loss {loss:.12f}")

    # backward.html section 5: move b2[1] alone and measure the batch mean loss.
    def loss_at(delta):
        moved = build()
        moved.params["b2"][1] += delta
        return SoftmaxWithLoss().forward(moved.forward(EXAMPLE_X), EXAMPLE_Y)

    loss_minus, loss_plus = loss_at(-1e-3), loss_at(1e-3)
    numeric = (loss_plus - loss_minus) / 2e-3
    print(f"loss(b2[1]-0.001) {loss_minus:.12f}")
    print(f"loss(b2[1]+0.001) {loss_plus:.12f}")
    print(f"numeric db2[1] {numeric:.9f}  backward db2[1] {affine2.db[1]:.9f}  diff {abs(numeric - affine2.db[1]):.3e}")

    # update.html: one SGD step, then image sample B again.
    model.backward(G)
    SGD(lr=0.1).update(model.params, model.grads)
    for key in ("W1", "b1", "W2", "b2"):
        show(f"{key} after update", model.params[key])
    h_b = relu.forward(affine1.forward(EXAMPLE_X[1:2]))
    show("B h after update", h_b)
    show("B logits after update", affine2.forward(h_b))


if __name__ == "__main__":
    main()
