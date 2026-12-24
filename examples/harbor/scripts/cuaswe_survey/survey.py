"""Extract environment requirements from every CUA-SWE task into a JSON file.

    uv run --no-project --with pyyaml python survey.py /path/to/cua-swe survey.json

The upstream checkout should be kingofspace0wzz/cua-swe at ace4d97. Used to build
docs/CUASWE-GAP-SURVEY.md; the output is a static analysis, not a run of each task.
"""
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])

PAT = {
    'webgl': r'getContext\(\s*[\'"](?:webgl2?|experimental-webgl)[\'"]|\bTHREE\.|WebGLRenderer|\bpixi\b|\bbabylon\b',
    'canvas2d': r'getContext\(\s*[\'"]2d[\'"]',
    'touch': r'touchstart|touchmove|pointerType\s*===?\s*[\'"]touch|TouchEvent',
    'pinch': r'pinch|gesturechange|two[- ]?finger',
    'wheel': r'addEventListener\(\s*[\'"]wheel|onwheel|\bwheel\b',
    'drag': r'dragstart|mousedown|pointerdown',
    'keyboard': r'keydown|keyup',
    'clipboard': r'clipboard|paste',
    'resize': r'ResizeObserver|addEventListener\(\s*[\'"]resize|matchMedia',
    'audio': r'AudioContext|new Audio\(',
    'worker': r'new Worker\(|SharedWorker|serviceWorker',
    'websocket': r'new WebSocket\(',
    'localstorage': r'localStorage|indexedDB|sessionStorage',
    'fetch': r'\bfetch\(|XMLHttpRequest',
    'raf': r'requestAnimationFrame',
}
TEXT_EXT = {'.js', '.mjs', '.cjs', '.ts', '.tsx', '.jsx', '.vue', '.html', '.css', '.svelte'}
SKIP_DIRS = {'node_modules', 'dist', 'build', '.git', 'verifiers', 'verifier-artifacts', 'test', 'tests', '__tests__',
             'docs', 'examples', 'bench', 'benchmarks', 'debug'}


def source_files(repo):
    for p in repo.rglob('*'):
        if p.is_file() and p.suffix in TEXT_EXT and not (SKIP_DIRS & set(p.relative_to(repo).parts)):
            if p.stat().st_size < 3_000_000 and not p.name.endswith('.min.js'):
                yield p


def scan_sources(repo):
    hits = {k: 0 for k in PAT}
    n = 0
    for p in source_files(repo):
        n += 1
        try:
            t = p.read_text(errors='replace')
        except Exception:
            continue
        for k, pat in PAT.items():
            if re.search(pat, t, re.I):
                hits[k] += 1
    return n, hits


def dir_kb(p):
    return sum(f.stat().st_size for f in p.rglob('*') if f.is_file()) // 1024 if p.exists() else 0


def text_of(paths):
    out = []
    for p in paths:
        if p.is_file():
            out.append(p.read_text(errors='replace'))
        elif p.is_dir():
            for f in p.rglob('*'):
                if f.is_file() and f.suffix in {'.py', '.js', '.mjs', '.ts', '.yaml', '.json', '.md'} and f.stat().st_size < 2_000_000:
                    out.append(f.read_text(errors='replace'))
    return '\n'.join(out)


def verifier_features(text):
    return {
        'playwright': bool(re.search(r'playwright', text, re.I)),
        'page_evaluate': bool(re.search(r'page\.evaluate|\.evaluate\(', text)),
        'keyboard_down_up': bool(re.search(r'keyboard\.down', text)),
        'mouse_down_up': bool(re.search(r'mouse\.down', text)),
        'touchscreen': bool(re.search(r'touchscreen|has_touch|hasTouch|dispatchEvent\([^)]*touch', text, re.I)),
        'wheel': bool(re.search(r'mouse\.wheel', text)),
        'screenshot_compare': bool(re.search(r'pixelmatch|ImageChops|compare_images|getImageData|toDataURL|screenshot\(', text)),
        'clock_virtual': bool(re.search(r'clock\.install|virtual[_ ]time|setSystemTime|fake_timers', text, re.I)),
        'reload': bool(re.search(r'page\.reload|\.reload\(', text)),
        'multi_page': bool(re.search(r'new_page\(\).*new_page\(|context\.new_page|browser\.new_context\(.*\n.*browser\.new_context', text, re.S)),
        'node_test': bool(re.search(r'node --test|\bmocha\b|\bjest\b|\bvitest\b|\bnpm (run )?test', text)),
        'http_service': bool(re.search(r'urlopen|requests\.|fetch\(|http\.client', text)),
    }


def web_like(dom):
    rows = []
    for tdir in sorted((ROOT / 'dataset' / dom / 'tasks').iterdir()):
        task = yaml.safe_load((tdir / 'task.yaml').read_text())
        env = task.get('environment') or {}
        setup = task.get('setup') or {}
        budgets = task.get('budgets') or {}
        repo = tdir / 'repo'
        pkg = json.loads((repo / 'package.json').read_text()) if (repo / 'package.json').exists() else {}
        deps = {**(pkg.get('dependencies') or {}), **(pkg.get('devDependencies') or {})}
        engines = (pkg.get('engines') or {}).get('node')
        lock = repo / 'package-lock.json'
        lock_pkgs = 0
        native = []
        if lock.exists():
            try:
                lp = json.loads(lock.read_text()).get('packages', {})
                lock_pkgs = len(lp)
                native = sorted({k.split('node_modules/')[-1] for k, v in lp.items()
                                 if v.get('hasInstallScript') or v.get('os') or v.get('cpu')})[:12]
            except Exception:
                pass
        contract = yaml.safe_load((tdir / 'runtime-contract.yaml').read_text()) if (tdir / 'runtime-contract.yaml').exists() else None
        svc_cmd = ((contract or {}).get('service') or {}).get('command', '')
        n_src, src_hits = scan_sources(repo)
        vtext = text_of([repo / 'verifiers', tdir / 'env', tdir / 'verifiers'])
        verifier_cmds = task.get('verifiers') or {}
        gold = (tdir / 'gold.patch').read_text(errors='replace') if (tdir / 'gold.patch').exists() else ''
        gold_files = re.findall(r'^\+\+\+ b/(.+)$', gold, re.M)
        launch = ' && '.join(setup.get('launch') or [])
        install = setup.get('install') or []
        tooling = sorted({t for t in ('java', 'closure', 'webpack', 'vite', 'esbuild', 'rollup', 'tsc', 'babel', 'parcel', 'next', 'gulp', 'grunt')
                          if any(t in (k + ' ' + str(v)).lower() for k, v in deps.items()) or t in (launch + ' '.join(install)).lower()})
        frameworks = sorted({f for f in ('react', 'vue', 'svelte', 'angular', 'jquery', 'three', 'phaser', 'pixi', 'maplibre-gl', 'mapbox-gl',
                                          'echarts', 'recharts', 'd3', 'fabric', 'quill', 'slate', 'tiptap', 'handsontable', '@jupyterlab',
                                          'react-aria', '@react-spectrum', 'leaflet', 'chart.js', 'prosemirror')
                             if any(k == f or k.startswith(f + '/') or k.startswith(f) for k in deps)})
        rows.append({
            'domain': dom, 'task_id': tdir.name, 'type': task.get('type'), 'difficulty': task.get('difficulty'),
            'adapter': env.get('adapter'), 'viewport': env.get('viewport_or_device'), 'observation': env.get('observation_mode'),
            'start_url': env.get('start_url'), 'install': install, 'launch': launch, 'reset': setup.get('reset') or [],
            'budgets': budgets, 'size_kb': dir_kb(tdir), 'repo_kb': dir_kb(repo), 'node_engine': engines,
            'lock_packages': lock_pkgs, 'native_or_platform_pkgs': native, 'tooling': tooling, 'frameworks': frameworks,
            'n_deps': len(deps), 'has_runtime_contract': contract is not None, 'service_cmd': svc_cmd,
            'service_runtime': 'node' if svc_cmd.startswith('node') else ('python' if 'python' in svc_cmd else ('' if not svc_cmd else 'other')),
            'agent_policy': (contract or {}).get('agent_policy'), 'contract_keys': sorted((contract or {}).keys()),
            'verifier_commands': {k: v for k, v in verifier_cmds.items() if v}, 'verifier_features': verifier_features(vtext),
            'n_src_files': n_src, 'src_features': src_hits, 'gold_files': gold_files,
            'negatives': len([p for p in tdir.iterdir() if p.name.startswith('negative')]) + (len(list((tdir / 'negatives').iterdir())) if (tdir / 'negatives').is_dir() else 0),
            'game_runtime': task.get('game_runtime'), 'allowed_tools': task.get('allowed_tools'),
            'extra_files': sorted(p.name for p in tdir.iterdir() if p.name not in {'repo', 'task.yaml', 'gold.patch', 'negative.patch', 'replay.md'}),
        })
    return rows


def mobile():
    rows = []
    for tdir in sorted((ROOT / 'dataset' / 'mobile' / 'tasks').iterdir()):
        task = json.loads((tdir / 'task.json').read_text())
        public = tdir / 'public'
        pkg = json.loads((public / 'package.json').read_text()) if (public / 'package.json').exists() else {}
        fixture = json.loads((tdir / 'protected' / 'fixture.json').read_text()) if (tdir / 'protected' / 'fixture.json').exists() else {}
        n_src, src_hits = scan_sources(public)
        vtext = text_of([tdir / 'protected'])
        ftxt = json.dumps(fixture)
        rows.append({
            'domain': 'mobile', 'task_id': tdir.name, 'size_kb': dir_kb(tdir), 'public_kb': dir_kb(public),
            'editable': task.get('editable'), 'dependencies': task.get('dependencies'), 'backend': task.get('backend'),
            'expected_assertions': task.get('expected_assertions'), 'controls': sorted((task.get('controls') or {}).keys()),
            'n_deps': len({**(pkg.get('dependencies') or {}), **(pkg.get('devDependencies') or {})}),
            'fixture_keys': sorted(fixture.keys())[:20],
            'viewport_hint': re.findall(r'"(?:width|height|viewport|device|deviceScaleFactor|isMobile|hasTouch)"\s*:\s*[^,}\]]+', ftxt)[:8],
            'n_src_files': n_src, 'src_features': src_hits, 'verifier_features': verifier_features(vtext),
            'build_sh': (public / 'build.sh').read_text()[:300] if (public / 'build.sh').exists() else None,
        })
    return rows


rows = web_like('web') + web_like('game') + web_like('devops') + mobile()
OUT.write_text(json.dumps(rows, indent=1, default=str))
print('tasks:', len(rows), '->', OUT)
