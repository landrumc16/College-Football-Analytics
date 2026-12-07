"""Prepare an isolated source copy from an existing pinned checkout; no network, git mutations, or credentials."""
import argparse,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SHA='439da36db801434d832fc915dbe69f8a7468cbe2'
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);a=p.parse_args()
source=a.source.resolve();dest=ROOT/'upstream'
if dest.exists():raise SystemExit('upstream already exists: use a fresh extracted experiment directory')
head=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
if head!=SHA:raise SystemExit('Pinned source revision required; do not mutate a production checkout')
dirty=subprocess.check_output(['git','-C',str(source),'status','--porcelain'],text=True).strip()
if dirty:raise SystemExit('Source checkout must be clean; use a separate existing pinned copy')
shutil.copytree(source,dest,ignore=shutil.ignore_patterns('.git','node_modules','__pycache__','.pytest_cache'))
print('Prepared isolated copy of pinned source; original checkout unchanged.')
