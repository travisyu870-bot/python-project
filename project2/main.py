"""Run the supplied Iris split/models and save the six required figures plus evidence."""
from pathlib import Path
import argparse
import json
import platform
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import sklearn
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix
from tasks import plot_regions, plot_probabilities, plot_boundary_3d, plot_probability_3d


def prepare_data():
    iris = load_iris()
    X, y = iris.data[:, 2:4], iris.target
    train, val = train_test_split(np.arange(len(y)), test_size=0.3, stratify=y, random_state=42)
    scaler = StandardScaler().fit(X[train])
    return iris, X, y, train, val, scaler


def set_plot_style():
    plt.rcParams.update({'font.size': 12, 'axes.labelsize': 12, 'axes.titlesize': 14,
                         'figure.facecolor': 'white', 'axes.facecolor': 'white',
                         'savefig.facecolor': 'white', 'pdf.fonttype': 42})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('outputs'))
    parser.add_argument('--completed', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    set_plot_style()
    iris, X, y, train, val, scaler = prepare_data()
    xx, yy = np.meshgrid(np.linspace(0.6, 7.3, 160), np.linspace(-0.1, 2.8, 120))
    grid = np.column_stack((xx.ravel(), yy.ravel()))
    metrics = {'environment': {'python': platform.python_version(), 'numpy': np.__version__,
                               'matplotlib': matplotlib.__version__, 'scikit-learn': sklearn.__version__},
               'feature_order_2d': ['petal length (cm)', 'petal width (cm)'],
               'train_indices': train.tolist(), 'validation_indices': val.tolist(),
               'scaler_mean': scaler.mean_.tolist(), 'scaler_scale': scaler.scale_.tolist(),
               'models': {}}
    unfinished = 0

    def save(name, fig, draw):
        nonlocal unfinished
        try:
            draw()
            extra = []
            for axis in fig.axes:
                if hasattr(axis, 'zaxis'):
                    extra.append(axis.zaxis.label)
                    if axis.get_legend() is not None:
                        extra.append(axis.get_legend())
            fig.savefig(args.out / (name + '.png'), dpi=180, bbox_inches='tight',
                        bbox_extra_artists=extra or None,
                        metadata={'Software': 'Matplotlib'})
            print('SAVED', name)
        except NotImplementedError as error:
            unfinished += 1
            print('TODO', error)
        finally:
            plt.close(fig)

    for name, model in [('logistic', LogisticRegression(max_iter=500)),
                        ('forest', RandomForestClassifier(n_estimators=100, random_state=42))]:
        model.fit(scaler.transform(X[train]), y[train])
        probability = model.predict_proba(scaler.transform(grid))
        region = model.classes_[probability.argmax(axis=1)].reshape(xx.shape)
        predicted = model.predict(scaler.transform(X[val]))
        correct = int(np.sum(predicted == y[val]))
        accuracy = correct / len(val)
        errors = []
        for i, actual, guess in zip(val, y[val], predicted):
            if actual != guess:
                errors.append({'iris_row': int(i), 'petal_length_cm': float(X[i, 0]),
                               'petal_width_cm': float(X[i, 1]), 'actual': iris.target_names[actual],
                               'predicted': iris.target_names[guess]})
        metrics['models'][name] = {'classes': model.classes_.tolist(), 'correct': correct,
                                   'validation_count': len(val), 'accuracy': accuracy,
                                   'confusion_matrix': confusion_matrix(y[val], predicted, labels=[0, 1, 2]).tolist(),
                                   'errors': errors}
        print(name, 'validation accuracy', accuracy, '(' + str(correct) + '/45)')
        fig, ax = plt.subplots(figsize=(7, 4.5), layout='constrained')
        title = ('Logistic regression' if name == 'logistic' else 'Random forest')
        ax.set_title(title + ' | validation ' + str(correct) + '/45')
        save(name + '_regions', fig, lambda: plot_regions(ax, xx, yy, region, X, y))
        fig, axes = plt.subplots(1, 3, figsize=(11.7, 3.5), layout='constrained')
        fig.suptitle(title + ' | per-species probability (dark = high)', fontsize=14)
        class_names = iris.target_names[model.classes_]
        save(name + '_probabilities', fig,
             lambda: plot_probabilities(axes, xx, yy, probability.reshape(*xx.shape, -1), class_names))

    mask = y > 0
    X3, y3 = iris.data[mask][:, [1, 2, 3]], y[mask]
    model3 = LogisticRegression(max_iter=1000).fit(X3, y3)
    metrics['binary_geometry'] = {'feature_order': ['sepal width (cm)', 'petal length (cm)', 'petal width (cm)'],
                                   'fitted_rows': len(y3), 'classes': model3.classes_.tolist(),
                                   'coef': model3.coef_[0].tolist(), 'intercept': float(model3.intercept_[0]),
                                   'evaluation': 'Geometry of a model fitted to all 100 non-setosa flowers; no held-out accuracy.'}
    for name, function in [('boundary_3d', plot_boundary_3d), ('probability_3d', plot_probability_3d)]:
        fig = plt.figure(figsize=(8, 5.3))
        ax = fig.add_subplot(projection='3d')
        fig.subplots_adjust(left=0, right=0.87 if name == 'probability_3d' else 0.97, bottom=0.08, top=0.94)
        save(name, fig, lambda: function(ax, model3, X3, y3))
    (args.out / 'metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Unfinished plotting calls:', unfinished)
    raise SystemExit(1 if args.completed and unfinished else 0)


if __name__ == '__main__':
    main()
