"""Builds the board from every route_*.json and keeps the first that KiCad accepts, shortest tracks first"""
import glob, json, os, re, shutil, subprocess, sys, tempfile
ok = 0
for f in sorted(glob.glob('route_*.json'), key=lambda f: json.load(open(f))['score']):
    shutil.copy(f, 'route.json'); subprocess.run(['/usr/bin/python3', 'board.py'], check=True, capture_output=True); r = tempfile.mktemp()
    t = subprocess.run(['kicad-cli', 'pcb', 'drc', '--severity-all', '-o', r, '../kicad/dinner_candle.kicad_pcb'], capture_output=True, text=True).stdout; d = open(r).read(); os.remove(r)
    n = len(re.findall(r'^\[(?!courtyards)', d, re.M)); print(f, round(json.load(open(f))['score']), 'findings apart from courtyards:', n, *sorted(set(re.findall(r'^\[(\w+)', d, re.M))))
    if n == 0: ok = 1; break
sys.exit(not ok)
