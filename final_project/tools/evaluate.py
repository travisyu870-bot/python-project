"""Recompute the measurements and extra checks used in the report."""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from test import Test
import numpy as np
import PIL


def ranking(model, scores):
    first, second = model.rank(scores)[:2]
    return dict(first=int(first), second=int(second),
                score=float(scores[first]), runner_up=float(scores[second]),
                gap=float(scores[first]) - float(scores[second]))


def main():
    lab = Test()
    model = lab.model
    images, texts = lab.images, lab.texts
    gallery = lab.gallery
    tokens = model.preprocess_text([row['text'] for row in gallery])
    stats = {
        'environment': {'python': sys.version.split()[0], 'numpy': np.__version__, 'pillow': PIL.__version__},
        'model': model.metadata['model'],
        'parameters': sum(w.size for w in model.weights.values()),
        'scale': float(np.exp(model.weights['logit_scale'])),
        'gallery_ids': [g['article_id'] for g in gallery],
    }
    with np.load(ROOT / 'demo_data/reference.npz', allow_pickle=False) as ref:
        assert (tokens == ref['tokens']).all()
        stats['matched_token_ids'] = int(tokens.size)
        for name, values in [('image', images), ('text', texts)]:
            delta = abs(values - ref[name + '_embeddings'])
            lengths = np.sqrt((values * values).sum(axis=1))
            stats[name] = {'shape': list(values.shape), 'max_abs_error': float(delta.max()),
                           'mean_abs_error': float(delta.mean()),
                           'max_norm_error': float(abs(lengths - 1).max())}
    matrix = model.similarity(images, texts)
    stats['cosine'] = matrix.tolist()
    stats['paired_loss'] = model.contrastive_loss(images, texts)
    rotated = np.concatenate([texts[1:], texts[:1]], axis=0)
    stats['rotated_loss'] = model.contrastive_loss(images, rotated)
    assert stats['paired_loss'] < stats['rotated_loss']
    # Equal real FP32 inputs can have tiny dot-product differences in a blocked GEMM.
    repeated = np.tile(texts[:1], (len(texts), 1))
    simulated = model.similarity(repeated, repeated)
    stats['repeated_fp32_score_range'] = float(simulated.max() - simulated.min())
    stats['repeated_fp32_loss'] = model.contrastive_loss(repeated, repeated)
    error_bound = stats['scale'] * stats['repeated_fp32_score_range'] + 1e-6
    assert abs(stats['repeated_fp32_loss'] - math.log(len(texts))) <= error_bound
    # Unit basis vectors give exactly equal dot products, so loss must be log(B).
    basis = np.array([[1.0] + [0.0] * (texts.shape[1] - 1)], dtype='float32')
    tied = np.tile(basis, (len(texts), 1))
    stats['all_tied_loss'] = model.contrastive_loss(tied, tied)
    assert abs(stats['all_tied_loss'] - math.log(len(texts))) < 1e-6
    assert model.contrastive_loss(images[:1], texts[:1]) == 0.0
    results = []
    for case in lab.demo['cases']:
        index = case['query_index']
        scores = matrix[:, index] if case['direction'] == 'text_to_image' else matrix[index]
        result = ranking(model, scores)
        assert gallery[result['first']]['article_id'] == case['expected_article_id']
        results.append(dict(case=case['case_id'], query=index, **result))
    stats['cases'] = results
    # Recompute a batch of two and compare with the two independent image passes.
    batch = np.concatenate([model.preprocess_image(ROOT / 'demo_data' / row['image'])
                            for row in gallery[:2]], axis=0)
    batched = model.image_encoder(batch)
    stats['batch_max_abs_error'] = float(abs(batched - images[:2]).max())
    assert stats['batch_max_abs_error'] < 5e-5
    # The first EOT vector cannot see any subsequent token, even a second EOT.
    probes = model.preprocess_text(['a panda', 'a panda'])
    eot = probes[0].tolist().index(49407)
    probes[1, eot + 1:eot + 4] = [123, 456, 49407]
    pooled = model.text_encoder(probes)
    stats['after_eot_max_abs_change'] = float(abs(pooled[0] - pooled[1]).max())
    assert stats['after_eot_max_abs_change'] < 5e-6
    assert model.preprocess_text('panda ' * 100)[0, -1] == 49407
    prompts = ['a giant panda', 'a flock of birds over water', 'an old car',
               'a bowl of ice cream', 'a portrait', 'a bicycle on the moon']
    scores = model.similarity(images, model.encode_text(prompts))
    assert scores.shape == (len(images), len(prompts))
    stats['prompts'] = [dict(text=prompt, **ranking(model, scores[:, i]))
                        for i, prompt in enumerate(prompts)]
    folder = ROOT / 'evidence'
    folder.mkdir(exist_ok=True)
    (folder / 'metrics.json').write_text(json.dumps(stats, ensure_ascii=False, indent=2,
                                                   allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in stats.items() if k not in ('gallery_ids', 'cosine')}, indent=2))


if __name__ == '__main__':
    main()
