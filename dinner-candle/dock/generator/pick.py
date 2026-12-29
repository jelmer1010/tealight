"""Keeps the shortest routing that KiCad accepts"""
import glob, json, os, re, shutil, subprocess, sys, tempfile
for f in sorted(glob.glob('route_?.json'), key=lambda f: json.load(open(f))['score']):
    shutil.copy(f, 'route.json'); subprocess.run(['/usr/bin/python3', 'board.py', 'finish'], check=True, capture_output=True); r = tempfile.mktemp()
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--severity-all', '--schematic-parity', '-o', r, '../kicad/dock.kicad_pcb'], capture_output=True); d = open(r).read(); os.remove(r)
    n = len(re.findall(r'^\[', d, re.M)); print(f, 'findings:', n)
    if not n: sys.exit(0)
print(d[:3500]); sys.exit(1)
