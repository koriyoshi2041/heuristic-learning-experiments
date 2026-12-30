"""Rebuild all quantitative figures from frozen measurements in a temporary tree."""
from pathlib import Path
import tempfile
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
NAMES = (
    'tappaths', 'authors', 'thread', 'formation', 'penplot', 'flight',
    'questions', 'secondlesson', 'pushplot', 'nextcheck', 'endpoint',
    'keyplot', 'adaptplot', 'pushdetail', 'slideplot', 'reach', 'cacheplot',
    'diagnosis', 'reusepush', 'reconsider', 'mix', 'recoveries'
)

def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='New directory for PDFs and PNGs')
    output = parser.parse_args().out.resolve()
    if output.exists() or any(output.is_relative_to(ROOT / d) for d in ('data', 'figures', 'history', 'second', 'checks')):
        parser.error('Choose a new output directory outside source and data folders.')
    if not shutil.which('pdftoppm'):
        parser.error('Install Poppler for the cache plots.')
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        src = work / 'src'
        plots = work / 'plates'
        plots.mkdir()
        shutil.copytree(ROOT / 'figures' / 'src', src)
        for sub, names in {
            'B': 'means.csv effects.csv 433612.csv.gz 904522.csv.gz predict.csv predict_blocks.csv',
            'I': 'paired.csv mechanism.csv',
            'A': 'first.csv comparisons.csv',
        }.items():
            dest = work / 'data' / sub
            dest.mkdir(parents=True)
            for name in names.split():
                shutil.copyfile(ROOT / 'data' / sub / name, dest / name)
        for sub, target, names in [
            ('O', 'questions', 'jobs.csv routes.csv trials.csv verify.py'),
            ('TAP', 'tappaths', 'paths.csv shots.csv'),
        ]:
            for name in names.split():
                shutil.copyfile(ROOT / 'data' / sub / name, src / target / name)
        env = dict(os.environ, MPLBACKEND='Agg', MPLCONFIGDIR=str(work/'fonts'))
        for job in [*sorted(src.glob('*/plot.py')), src/'plot.py', src/'diagnosis.py', src/'mix.py']:
            subprocess.run([sys.executable, '-B', str(job)], check=True, cwd=work, env=env)
        for name in NAMES:
            for ext in ('pdf', 'png'):
                if not (plots / f'{name}.{ext}').stat().st_size:
                    raise ValueError(name)
        output.mkdir(parents=True)
        for name in NAMES:
            for ext in ('pdf', 'png'):
                shutil.copyfile(plots / f'{name}.{ext}', output / f'{name}.{ext}')
        print(f'Wrote {len(NAMES)} quantitative figures.')

if __name__ == '__main__':
    main()
