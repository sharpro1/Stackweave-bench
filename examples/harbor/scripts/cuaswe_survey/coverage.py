"""Classify every CUA-SWE task by what the ab-eva-cua environment still lacks.

    uv run --no-project --with pyyaml python coverage.py survey.json coverage.json

Tiers used in docs/CUASWE-GAP-SURVEY.md:
  A  Game task without a WebGL requirement: fits the existing Game task template
  B  Web or DevOps task without a WebGL requirement: needs a generic Web/DevOps template
  C  needs WebGL; runs on CPU, but the frame rate distorts timing without a GPU
  D  Mobile task: needs the mobile runtime

WebGL is a requirement only where the running page renders with it. This was checked
by loading pages in headless Chromium and recording the canvas contexts they create:
Fabric's WebGL code is an optional filter backend and Boxel's EaselJS uses 2D canvas,
while MapLibre, Captain Callisto and Astray render with WebGL.
"""
import collections
import json
import sys

WEBGL_FAMILIES = ('web.maplibre-', 'gameqa.captain-callisto-', 'gameqa.astray-')
# Highest engines.node floor among each task's locked packages, computed from package-lock.json.
NODE_22 = {'web.handsontable-menu-scroll-anchor.001'} | {
    f'web.maplibre-{name}.001' for name in (
        'mouse-ridge-attachment', 'post-wheel-reacquisition', 'reset-integration-handoff',
        'reset-terrain-reacquisition', 'reset-touch-reacquisition', 'reset-wheel-reacquisition',
        'terrain-pinch-anchor')}
NODE_20 = {'web.react-spectrum-combobox-selection.lower-1.001', 'web.react-spectrum-combobox-selection.lower-2.001',
           'web.responsive-masonry-overlap.001', 'web.saleor-export-current-search.lower-1.001',
           'web.vue-sticky-table-columns.lower-1.001'}


def tier(row):
    if row['domain'] == 'mobile':
        return 'D'
    if row['task_id'].startswith(WEBGL_FAMILIES):
        return 'C'
    return 'A' if row['domain'] == 'game' else 'B'


def main():
    rows = json.load(open(sys.argv[1]))
    out = [{'domain': r['domain'], 'task_id': r['task_id'], 'tier': tier(r),
            'node': '22.22+' if r['task_id'] in NODE_22 else '20.19+' if r['task_id'] in NODE_20 else '18 ok'}
           for r in rows]
    json.dump(out, open(sys.argv[2], 'w'), indent=1)
    counts = collections.Counter((x['domain'], x['tier']) for x in out)
    for domain in ('web', 'game', 'devops', 'mobile'):
        print(f'{domain:7s}', {t: counts[(domain, t)] for t in 'ABCD' if counts[(domain, t)]})
    print('totals', dict(sorted(collections.Counter(x['tier'] for x in out).items())))


if __name__ == '__main__':
    main()
