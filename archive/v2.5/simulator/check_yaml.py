"""Checks the ESPHome files without ESPHome: YAML syntax, ids, pins, and all C++ lambdas
are compiled against small stand-ins for the ESPHome classes they use."""
import yaml, re, os, subprocess, copy
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../controller/')
class Lam(str): pass
class Ld(yaml.SafeLoader): pass
Ld.add_constructor('!lambda', lambda l, n: Lam(l.construct_scalar(n)))
Ld.add_constructor('!secret', lambda l, n: 'secret:' + n.value)
Ld.add_constructor('!include', lambda l, n: ('include', l.construct_mapping(n, deep=True)))
def sub(x, v):
    if isinstance(x, dict): return {sub(k, v): sub(y, v) for k, y in x.items()}
    if isinstance(x, list): return [sub(y, v) for y in x]
    if isinstance(x, str): return type(x)(re.sub(r'\$\{(\w+)\}', lambda m: str(v[m[1]]), x))
    return x
main = yaml.load(open(C + 'tealight-controller.yaml'), Ld); subs = main.pop('substitutions'); pk = main.pop('packages')
for k, (_, i) in pk.items():
    part = sub(yaml.load(open(C + i['file']), Ld), {**subs, **i['vars']})
    for d, l in part.items(): main.setdefault(d, []); main[d] = main[d] + l if isinstance(l, list) else l
main = sub(main, subs)
ids, uses, lams, names = {}, [], [], []
SHORT = {'cc1101.set_idle', 'cc1101.begin_tx', 'light.turn_off', 'script.execute', 'transmitter_id', 'output'}
def walk(x, path=''):
    if isinstance(x, dict):
        for k, y in x.items():
            if k == 'id' and isinstance(y, str): ids.setdefault(y, []).append(path)
            if k in SHORT and isinstance(y, str): uses.append(y)
            if k == 'name' and path.split('.')[0] in ('light', 'number', 'button'): names.append(y)
            if k == 'lambda' or isinstance(y, Lam): lams.append((path + '.' + k, y)); uses.extend(re.findall(r'\bid\((\w+)\)', y))
            walk(y, path + '.' + k if path else k)
    elif isinstance(x, list):
        for y in x: walk(y, path)
walk(main)
print('entities:', {k: len(main[k]) for k in ('light', 'number', 'button', 'output')})
print('duplicate ids:', [k for k, v in ids.items() if len(v) > 1], ' unknown ids:', sorted(set(uses) - set(ids)), ' duplicate names:', sorted({n for n in names if names.count(n) > 1}))
pins = re.findall(r'GPIO(\d+)', str(main)); print('pins:', pins, 'all different:', len(pins) == len(set(pins)), 'strapping/USB/flash pins used:', [p for p in pins if int(p) in (2, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18, 19)])
conv = lambda s: re.sub(r'\bid\((\w+)\)(\.?)', lambda m: m[1] + ('->' if m[2] else ''), s)
RET = {'condition.lambda': 'bool', 'transmit_raw.code': 'std::vector<int32_t>', 'repeat.times': 'uint32_t'}
src = '''#include "../../controller/tealight_protocol.h"
#include <cstdio>
#define ESP_LOGI(tag, ...) printf(__VA_ARGS__)
inline uint32_t millis() { return 0; }
namespace light { struct LightCall { LightCall &set_state(bool); LightCall &set_brightness(float); void perform(); };
struct LightColorValues { bool is_on() const; float get_brightness() const; }; struct LightState { LightCall make_call(); LightColorValues remote_values; }; }
namespace number { struct Number { float state; void publish_state(float); }; struct TemplateNumber final : Number {}; }
'''
for i, p in ids.items():
    if p[0] == 'light': src += f'light::LightState *{i};\n'
    if p[0] == 'number': src += f'number::TemplateNumber *{i};\n'
for n, (p, l) in enumerate(lams):
    r = next((t for k, t in RET.items() if p.endswith(k)), 'void'); arg = 'const float &state' if 'write_action' in p else 'float x' if 'on_value' in p else ''
    src += f'// {p}\n{r} f{n}({arg}) {{ {conv(l)} }}\n'
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build/lambdas.cpp'); open(out, 'w').write(src)
r = subprocess.run(['g++', '-std=c++20', '-Wall', '-Wextra', '-Wno-unused-parameter', '-c', out, '-o', '/dev/null'], capture_output=True, text=True)
print(len(lams), 'lambdas compile:', r.returncode == 0, r.stderr[:1500])
