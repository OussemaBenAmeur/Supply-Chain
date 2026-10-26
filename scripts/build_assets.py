"""Export PostgreSQL DDL, a BPMN 2.0 model with diagram coordinates, and a preview."""
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree, register_namespace
from sqlalchemy.schema import CreateTable,CreateIndex
from sqlalchemy.dialects import postgresql
from app.db import Base
Path('docs/schema.sql').write_text('-- Generated from app/db.py; PostgreSQL dialect\n'+ '\n'.join(str(CreateTable(t).compile(dialect=postgresql.dialect()))+';' for t in Base.metadata.sorted_tables))
ns={'bpmn':'http://www.omg.org/spec/BPMN/20100524/MODEL','bpmndi':'http://www.omg.org/spec/BPMN/20100524/DI','dc':'http://www.omg.org/spec/DD/20100524/DC','di':'http://www.omg.org/spec/DD/20100524/DI'}
for k,v in ns.items():register_namespace(k,v)
def node(parent,tag,**attrs):
    prefix,local=tag.split(':');return SubElement(parent,'{'+ns[prefix]+'}'+local,attrs)
root=Element('{'+ns['bpmn']+'}definitions',{'id':'Definitions','targetNamespace':'urn:supply-chain'})
process=node(root,'bpmn:process',id='SupplyChain',name='Request to final delivery',isExecutable='false')
steps=[('start','startEvent','Request received'),('review','task','Validate request'),('stock','exclusiveGateway','Stock available?'),('procure','task','Issue purchase order'),('receive','task','Receive and inspect parts'),('reserve','task','Reserve and pick parts'),('ship','task','Dispatch delivery'),('confirm','task','Confirm quantity and receipt'),('complete','exclusiveGateway','In full?'),('close','task','Close customer request'),('end','endEvent','Delivered')]
coords={'start':(40,170,36,36),'review':(130,150,130,76),'stock':(310,163,50,50),'procure':(280,310,130,76),'receive':(460,310,130,76),'reserve':(460,150,130,76),'ship':(650,150,130,76),'confirm':(830,150,130,76),'complete':(1010,163,50,50),'close':(1110,150,130,76),'end':(1300,170,36,36)}
for id,typ,name in steps:node(process,'bpmn:'+typ,id=id,name=name)
edges=[('start','review',''),('review','stock',''),('stock','reserve','Yes'),('stock','procure','No'),('procure','receive',''),('receive','reserve',''),('reserve','ship',''),('ship','confirm',''),('confirm','complete',''),('complete','close','Yes'),('complete','procure','No · replenish balance'),('close','end','')]
diagram=node(root,'bpmndi:BPMNDiagram',id='Diagram');plane=node(diagram,'bpmndi:BPMNPlane',id='Plane',bpmnElement='SupplyChain')
for id,typ,name in steps:
    shape=node(plane,'bpmndi:BPMNShape',id=id+'_shape',bpmnElement=id);x,y,w,h=coords[id];node(shape,'dc:Bounds',x=str(x),y=str(y),width=str(w),height=str(h))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="470" viewBox="0 0 1400 470"><rect width="1400" height="470" fill="#f4f6f2"/><text x="30" y="40" font-family="sans-serif" font-size="22">Supply chain · Request to delivery</text><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="8" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="#5a7363"/></marker></defs>']
for i,(a,b,label) in enumerate(edges):
    flow=node(process,'bpmn:sequenceFlow',id='flow'+str(i),sourceRef=a,targetRef=b,name=label)
    edge=node(plane,'bpmndi:BPMNEdge',id='edge'+str(i),bpmnElement='flow'+str(i))
    x,y,w,h=coords[a];xx,yy,ww,hh=coords[b];points=[(x+w,y+h/2),(xx,yy+hh/2)]
    if a=='complete' and b=='procure':points=[(x+w/2,y+h),(x+w/2,430),(xx+ww/2,430),(xx+ww/2,yy+hh)]
    for px,py in points:node(edge,'di:waypoint',x=str(px),y=str(py))
    svg.append('<polyline points="'+' '.join(f'{px},{py}' for px,py in points)+'" fill="none" stroke="#5a7363" marker-end="url(#arrow)"/>')
    if label:svg.append(f'<text x="{points[0][0]+2}" y="{points[0][1]-8}" font-family="sans-serif" font-size="10">{label}</text>')
for id,typ,name in steps:
    x,y,w,h=coords[id]
    if 'Event' in typ:svg.append(f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="18" ry="18" fill="white" stroke="#226449" stroke-width="2"/>')
    elif 'Gateway' in typ:svg.append(f'<polygon points="{x+w/2},{y} {x+w},{y+h/2} {x+w/2},{y+h} {x},{y+h/2}" fill="#e3ecd8" stroke="#226449"/>')
    else:svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="white" stroke="#226449"/>')
    words=name.split();lines=[' '.join(words[j:j+2]) for j in range(0,len(words),2)]
    for j,line in enumerate(lines):svg.append(f'<text x="{x+w/2}" y="{(y+h+18 if "Event" in typ or "Gateway" in typ else y+24)+j*15}" text-anchor="middle" font-family="sans-serif" font-size="11">{line}</text>')
svg.append('</svg>');Path('docs/workflow.svg').write_text(''.join(svg));ElementTree(root).write('docs/workflow.bpmn',xml_declaration=True,encoding='utf-8')
