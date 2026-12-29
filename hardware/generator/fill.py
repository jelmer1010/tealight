# puts KiCad's own ground fill into the board file; the rest of the file stays as written (KiCad 8 format)
# runs with the Python that has KiCad's pcbnew module: /usr/bin/python3 fill.py <board>
import re,sys,pcbnew
fn=sys.argv[1];b=pcbnew.LoadBoard(fn);pcbnew.ZONE_FILLER(b).Fill(b.Zones());s=open(fn).read()
v=lambda n:('%.6f'%(n/1e6)).rstrip('0').rstrip('.')
for ly in('F.Cu','B.Cu'):
    z=[z for z in b.Zones() if z.GetNetname()=='GND' and z.IsOnLayer(b.GetLayerID(ly))];assert len(z)==1
    ps=z[0].GetFilledPolysList(b.GetLayerID(ly)).CloneDropTriangulation();ps.Fracture();new=[]
    for i in range(ps.OutlineCount()):
        o=ps.Outline(i);new.append(f'(filled_polygon (layer "{ly}") (pts '+' '.join(f'(xy {v(o.CPoint(j).x)} {v(o.CPoint(j).y)})' for j in range(o.PointCount()))+'))')
    lines=s.split('\n');k=[i for i,l in enumerate(lines) if l.startswith('(zone ') and f'(layer "{ly}")' in l and '(net_name "GND")' in l];assert len(k)==1
    l=lines[k[0]];lines[k[0]]=l[:l.index('(filled_polygon')]+' '.join(new)+')';s='\n'.join(lines)
    print('KiCad fill',ly,'areas',len(new))
open(fn,'w').write(s)
