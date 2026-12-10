"""Plot fitted Iris classifiers; every coordinate is displayed in centimeters."""
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap, Normalize

CLASS_NAMES = ("setosa", "versicolor", "virginica")
CLASS_GRAY = ("0.96", "0.77", "0.52")
MARKERS = ("o", "^", "s")
CLASS_CMAP = ListedColormap(CLASS_GRAY)
CLASS_NORM = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], CLASS_CMAP.N)
PROBABILITY_CMAP = "Greys"
PROBABILITY_NORM = Normalize(0, 1)


def _flowers(ax, X, y, *, three_dimensional=False):
    artists = []
    for cls in np.unique(y):
        cls = int(cls)
        samples = X[y == cls]
        coords = samples.T if three_dimensional else samples[:, :2].T
        artists.append(ax.scatter(
            *coords, marker=MARKERS[cls], s=33 if three_dimensional else 27,
            facecolors=CLASS_GRAY[cls], edgecolors="black", linewidths=0.65,
            label=CLASS_NAMES[cls] + " (measured)",
            **({"depthshade": False} if three_dimensional else {"zorder": 3}),
        ))
    return artists


def _axes_2d(ax, xx, yy):
    ax.set(xlabel="Petal length (cm)", ylabel="Petal width (cm)",
           xlim=(xx.min(), xx.max()), ylim=(yy.min(), yy.max()))
    ax.tick_params(labelsize=11)


def plot_regions(ax, xx, yy, region, X, y):
    """Draw winning classes in the background and measured species on top."""
    filled = ax.contourf(xx, yy, region, levels=[-0.5, 0.5, 1.5, 2.5],
                         cmap=CLASS_CMAP, norm=CLASS_NORM)
    if np.unique(region).size > 1:
        ax.contour(xx, yy, region, levels=[0.5, 1.5], colors="black", linewidths=0.8)
    _flowers(ax, np.asarray(X), np.asarray(y))
    _axes_2d(ax, xx, yy)
    ax.legend(loc="upper left", fontsize=10, framealpha=0.95)
    return filled


def plot_probabilities(axes, xx, yy, probabilities, class_names):
    """One panel per probability column, all normalized to exactly [0, 1]."""
    axes = np.asarray(axes, dtype=object).ravel()
    probabilities = np.asarray(probabilities)
    if probabilities.shape != (*xx.shape, len(class_names)) or len(axes) != len(class_names):
        raise ValueError("One grid-shaped probability layer and axis are needed per class.")
    layers = []
    for k, (ax, name) in enumerate(zip(axes, class_names)):
        layer = ax.contourf(xx, yy, probabilities[..., k],
                            levels=np.linspace(0, 1, 21), cmap=PROBABILITY_CMAP,
                            norm=PROBABILITY_NORM)
        ax.set_title(str(name), fontsize=13)
        _axes_2d(ax, xx, yy)
        ax.set_ylabel("Petal width (cm)" if k == 0 else "")
        cb = ax.figure.colorbar(layer, ax=ax, ticks=[0, 0.5, 1], fraction=0.055, pad=0.025)
        cb.set_label("P(" + str(name) + ")", fontsize=10)
        cb.ax.tick_params(labelsize=9)
        layers.append(layer)
    return layers


def _limits_3d(X):
    return np.column_stack((np.min(X, axis=0) - [0.15, 0.25, 0.15],
                            np.max(X, axis=0) + [0.15, 0.25, 0.15]))


def _axes_3d(ax, X):
    limits = _limits_3d(X)
    ax.set(xlabel="Sepal width (cm)", ylabel="Petal length (cm)", zlabel="Petal width (cm)",
           xlim=limits[0], ylim=limits[1], zlim=limits[2])
    ax.view_init(elev=23, azim=-58)
    ax.set_box_aspect((1.05, 1.25, 1))
    ax.tick_params(labelsize=9, pad=0)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1, 1, 1, 1))


def decision_plane(model, X, resolution=45):
    """Solve w @ x + b = 0 along the largest coefficient to avoid a small divisor."""
    w = np.asarray(model.coef_[0], dtype=float)
    b = float(model.intercept_[0])
    if w.shape != (3,) or np.max(np.abs(w)) == 0:
        raise ValueError("The boundary needs a nonzero three-feature binary linear model.")
    solved = int(np.argmax(np.abs(w)))
    free = [axis for axis in range(3) if axis != solved]
    limits = _limits_3d(X)
    a, c = np.meshgrid(*(np.linspace(*limits[j], resolution) for j in free))
    coords = [None] * 3
    coords[free[0]], coords[free[1]] = a, c
    coords[solved] = -(w[free[0]] * a + w[free[1]] * c + b) / w[solved]
    outside = (coords[solved] < limits[solved, 0]) | (coords[solved] > limits[solved, 1])
    coords[solved] = np.where(outside, np.nan, coords[solved])
    return tuple(coords)


def plot_boundary_3d(ax, model, X, y):
    """Show the fitted raw-unit model's equal-probability plane and measured flowers."""
    coords = decision_plane(model, X)
    surface = ax.plot_surface(*coords, color="0.6", alpha=0.24,
                              edgecolor="0.45", linewidth=0.15, shade=False)
    _flowers(ax, X, y, three_dimensional=True)
    _axes_3d(ax, X)
    ax.set_title("Binary logistic model: P(virginica) = 0.5", fontsize=13, pad=4)
    ax.legend(loc="upper left", bbox_to_anchor=(-0.1, 1), fontsize=9)
    return surface


def probability_probes(model, X, counts=(9, 13, 9)):
    """Return synthetic 3D coordinates and the probability column named by classes_."""
    limits = _limits_3d(X)
    grid = np.meshgrid(*(np.linspace(*limits[j], counts[j]) for j in range(3)), indexing="ij")
    probes = np.column_stack([part.ravel() for part in grid])
    columns = np.flatnonzero(np.asarray(model.classes_) == 2)
    if columns.size != 1:
        raise ValueError("The fitted model must identify virginica with class ID 2.")
    probabilities = model.predict_proba(probes)[:, int(columns[0])]
    return probes, probabilities


def plot_probability_3d(ax, model, X, y):
    """Map synthetic probe probabilities to grayscale; measured flowers use large markers."""
    probes, q = probability_probes(model, X)
    cloud = ax.scatter(*probes.T, c=q, cmap=PROBABILITY_CMAP, norm=PROBABILITY_NORM,
                       s=12, alpha=1, depthshade=False, edgecolors='0.4', linewidths=0.15,
                       label="Synthetic probes (small dots)")
    _flowers(ax, X, y, three_dimensional=True)
    _axes_3d(ax, X)
    ax.set_title("Synthetic probes: P(virginica)", fontsize=13, pad=4)
    ax.figure.colorbar(cloud, ax=ax, shrink=0.62, pad=0.07, ticks=[0, 0.5, 1],
                       label="P(virginica), dark = high")
    ax.legend(loc="upper left", bbox_to_anchor=(-0.15, 1), fontsize=8)
    return cloud


def draw_frame(ax, state, grid, shape, X, y):
    """Replay saved weights; grid contains 'raw' and train-scaled 'standardized' rows."""
    weights, biases = state
    raw, scaled = np.asarray(grid['raw']), np.asarray(grid['standardized'])
    scores = scaled @ np.asarray(weights) + np.asarray(biases)
    if scores.shape[1] != 3 or len(raw) != int(np.prod(shape)):
        raise ValueError("The replay expects three classes and one row per probe.")
    xx, yy = raw[:, 0].reshape(shape), raw[:, 1].reshape(shape)
    ax.clear()
    plot_regions(ax, xx, yy, scores.argmax(axis=1).reshape(shape), X, y)
    return ax
