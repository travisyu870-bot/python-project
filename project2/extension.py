"""Task 4: replay supplied parameter states, with a static overview and accuracy curves."""
from pathlib import Path
import argparse
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from main import prepare_data, set_plot_style
from tasks import draw_frame

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--no-gif', action='store_true', help='Skip only the optional animated GIF.')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    set_plot_style()
    iris, X, y, train, val, scaler = prepare_data()
    with np.load(ROOT / 'data/learning_states.npz', allow_pickle=False) as states:
        weights, biases = states['weights'], states['biases']
    history = np.genfromtxt(ROOT / 'data/learning_history.csv', delimiter=',', names=True)
    if weights.shape != (301, 2, 3) or biases.shape != (301, 3):
        raise ValueError('Unexpected saved-state dimensions.')
    measured_scores = np.einsum('nf,efc->enc', scaler.transform(X), weights) + biases[:, None, :]
    predictions = measured_scores.argmax(axis=-1)
    train_percent = (predictions[:, train] == y[train]).mean(axis=1) * 100
    val_percent = (predictions[:, val] == y[val]).mean(axis=1) * 100
    # The CSV stores fractions; convert them to percentages for the plot.
    np.testing.assert_allclose(train_percent, 100 * history['train_accuracy'], atol=1e-10, rtol=0)
    np.testing.assert_allclose(val_percent, 100 * history['val_accuracy'], atol=1e-10, rtol=0)
    np.testing.assert_array_equal(history['epoch'], np.arange(301))
    xx, yy = np.meshgrid(np.linspace(0.6, 7.3, 160), np.linspace(-0.1, 2.8, 120))
    raw = np.column_stack((xx.ravel(), yy.ravel()))
    grid = {'raw': raw, 'standardized': scaler.transform(raw)}
    chosen = [0, 15, 300]
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 4.1), layout='constrained')
    for ax, epoch in zip(axes, chosen):
        draw_frame(ax, (weights[epoch], biases[epoch]), grid, xx.shape, X, y)
        ax.set_title('Epoch %d | validation %.1f%%' % (epoch, val_percent[epoch]), fontsize=14)
        ax.tick_params(labelsize=12)
        ax.set_xlabel('Petal length (cm)', fontsize=14)
        ax.set_ylabel('Petal width (cm)', fontsize=14)
        ax.legend_.remove()
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside lower center', ncols=3, fontsize=10)
    fig.savefig(args.out / 'learning_replay.png', dpi=180, bbox_inches='tight')
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.5, 3.9), layout='constrained')
    ax.plot(history['epoch'], train_percent, color='black', label='Training (105 flowers)', linewidth=1.5)
    ax.plot(history['epoch'], val_percent, color='0.4', linestyle='--', label='Validation (45 flowers)', linewidth=1.5)
    ax.set(xlabel='Saved epoch', ylabel='Accuracy (%)', ylim=(0, 100), xlim=(0, 300),
           title='Replay of saved states | no retraining')
    ax.grid(color='0.87', linewidth=0.6)
    ax.legend(loc='lower right', fontsize=10)
    fig.savefig(args.out / 'learning_accuracy.png', dpi=180, bbox_inches='tight')
    plt.close(fig)
    if not args.no_gif:
        epochs = np.arange(0, 301, 5)
        fig, ax = plt.subplots(figsize=(7, 4.5), layout='constrained')

        def update(epoch):
            draw_frame(ax, (weights[epoch], biases[epoch]), grid, xx.shape, X, y)
            ax.set_title('Saved epoch %d | validation %.1f%%' % (epoch, val_percent[epoch]))
            return []

        movie = FuncAnimation(fig, update, frames=epochs, interval=125, repeat=False)
        movie.save(args.out / 'learning_replay.gif', writer=PillowWriter(fps=8), dpi=100)
        plt.close(fig)
    result = {'history_rows': len(history), 'history_recomputed_and_matched': True,
              'feature_order': ['petal length', 'petal width'],
              'grid_shape': list(xx.shape), 'states': [
                  {'epoch': epoch, 'train_accuracy_percent': float(train_percent[epoch]),
                   'validation_accuracy_percent': float(val_percent[epoch])} for epoch in chosen],
              'gif_epochs': list(range(0, 301, 5)) if (args.out / 'learning_replay.gif').exists() else []}
    (args.out / 'extension_metrics.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('Task 4: all 301 recomputed accuracy rows match the supplied CSV.')
    print(json.dumps(result['states'], indent=2))


if __name__ == '__main__':
    main()
