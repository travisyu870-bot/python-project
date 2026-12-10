"""Check boundary geometry, class-column mapping, probability scales and saved outputs."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageChops
from sklearn.linear_model import LogisticRegression
from main import prepare_data
from tasks import decision_plane, probability_probes, plot_probabilities, draw_frame


def main():
    root = Path(__file__).resolve().parent
    iris, X, y, train, val, scaler = prepare_data()
    assert len(train) == 105 and len(val) == 45
    assert not set(train) & set(val)
    np.testing.assert_allclose(scaler.mean_, X[train].mean(axis=0))
    mask = y > 0
    X3, y3 = iris.data[mask][:, [1, 2, 3]], y[mask]
    model = LogisticRegression(max_iter=1000).fit(X3, y3)
    coords = decision_plane(model, X3)
    vertices = np.column_stack([coord.ravel() for coord in coords])
    vertices = vertices[np.isfinite(vertices).all(axis=1)]
    assert len(vertices) > 100
    residual = np.abs(model.decision_function(vertices)).max()
    np.testing.assert_allclose(model.predict_proba(vertices), 0.5, atol=1e-12, rtol=0)
    probes, q = probability_probes(model, X3)

    class ReverseColumns:
        classes_ = model.classes_[::-1]

        def predict_proba(self, rows):
            return model.predict_proba(rows)[:, ::-1]

    other_probes, other_q = probability_probes(ReverseColumns(), X3)
    np.testing.assert_array_equal(other_probes, probes)
    np.testing.assert_allclose(other_q, q, atol=0, rtol=0)
    assert len(probes) == 9 * 13 * 9 and np.all((q >= 0) & (q <= 1))
    xx, yy = np.meshgrid(np.linspace(1, 6, 7), np.linspace(0.2, 2.5, 5))
    raw = np.column_stack([xx.ravel(), yy.ravel()])
    probability = np.broadcast_to([0.1, 0.3, 0.6], (*xx.shape, 3))
    fig, axes = plt.subplots(1, 3)
    layers = plot_probabilities(axes, xx, yy, probability, iris.target_names)
    assert all(layer.get_clim() == (0.0, 1.0) for layer in layers)
    plt.close(fig)
    with np.load(root / 'data/learning_states.npz', allow_pickle=False) as states:
        weights, biases = states['weights'], states['biases']
    fig, ax = plt.subplots()
    draw_frame(ax, (weights[300], biases[300]),
               {'raw': raw, 'standardized': scaler.transform(raw)}, xx.shape, X, y)
    np.testing.assert_allclose(ax.get_xlim(), (1, 6))
    np.testing.assert_allclose(ax.get_ylim(), (0.2, 2.5))
    plt.close(fig)
    metrics = json.loads((root / 'outputs/metrics.json').read_text(encoding='utf-8'))
    for values in metrics['models'].values():
        matrix = np.array(values['confusion_matrix'])
        assert matrix.sum() == 45 and matrix.trace() == values['correct']
        assert len(values['errors']) == 45 - values['correct']
    required = ['logistic_regions', 'logistic_probabilities', 'forest_regions',
                'forest_probabilities', 'boundary_3d', 'probability_3d',
                'learning_replay', 'learning_accuracy']
    for name in required:
        with Image.open(root / 'outputs' / (name + '.png')) as source:
            image = source.convert('RGB')
            assert min(image.size) > 400
            assert ImageChops.difference(image.getchannel('R'), image.getchannel('G')).getbbox() is None
            assert ImageChops.difference(image.getchannel('R'), image.getchannel('B')).getbbox() is None
    with Image.open(root / 'outputs/learning_replay.gif') as movie:
        assert movie.n_frames == 61
    print('PASS: fixed stratified split; training-only scaler; disjoint held-out rows')
    print('PASS: boundary vertices have P = 0.5; max score residual = %.3e' % residual)
    print('PASS: probability column selected by class ID even with reversed columns')
    print('PASS: fixed probability scales and non-default replay grid coordinates')
    print('PASS: confusion matrices and error lists agree with held-out counts')
    print('PASS: eight monochrome static outputs and 61 GIF frames')


if __name__ == '__main__':
    main()
