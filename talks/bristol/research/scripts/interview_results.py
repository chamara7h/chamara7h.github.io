"""Presentation views of the inventory tables in the final E-companion."""
import csv
import math
from presentation_figures import ROOT, draw, rule
from observation_figures import tx, dot, NAVY, MUTED

TCKF, SYSTEM, PLANNER = '#1757b5', '#ae5711', '#77458d'
GRID = '#e2e7eb'
POLICIES = ['As-is policy','Myopic (k=5)','Myopic (k=10)','Myopic (k=20)',
            'Quantile 80','Quantile 85','Quantile 90','Quantile 95']
FOCUS = ['TCKF','System-Generated','Demand Planner']

def symbol(x,y,model,index=0,size=6.0):
    if model=='TCKF':
        return f'<circle cx="{x}" cy="{y}" r="{size}" fill="{TCKF}" stroke="white" stroke-width="1.3"/>'
    if model=='System-Generated':
        return f'<path d="M{x},{y-size-1}l{size+1},{2*size+1}h{-2*size-2}z" fill="{SYSTEM}" stroke="white" stroke-width="1.3"/>'
    if model=='Demand Planner':
        return (rule(x-size,y,x+size,y,'white',5.8)+rule(x,y-size,x,y+size,'white',5.8)
                +rule(x-size,y,x+size,y,PLANNER,3.7)+rule(x,y-size,x,y+size,PLANNER,3.7))
    sides=3+index%4
    pts=[(x+4.4*math.cos(2*math.pi*k/sides+.35*(index//4)),y+4.4*math.sin(2*math.pi*k/sides+.35*(index//4))) for k in range(sides)]
    return '<polygon points="'+' '.join(f'{a:.2f},{b:.2f}' for a,b in pts)+'" fill="white" stroke="#8c959d" stroke-width="1.5"/>'

def scaled(row,key):
    value=float(row[key])
    if key in ('csl','lost_demand'):
        return value*100
    return value/1000 if key=='proxy_value' else value

def axis(values,limits=None):
    a,b=limits or (min(values),max(values))
    spread=max(b-a,0.01)
    raw=spread/3.6
    base=10**math.floor(math.log10(raw))
    step=next(z*base for z in [1,2,2.5,5,10] if z*base>=raw)
    first=math.ceil((a-1e-8)/step)*step
    nt=math.floor((b-first+1e-8)/step)+1
    return a-.065*spread,b+.065*spread,[round(first+i*step,6) for i in range(nt)]

def make(filename,out,xkey,ykey,xlabel,ylabel,access=False):
    with (ROOT/'data'/filename).open(encoding='utf-8-sig') as f:
        allrows=list(csv.DictReader(f))
    levels=POLICIES[4:] if access else POLICIES
    rows=[r for r in allrows if r['policy'] in levels and (not access or r['model'] in FOCUS)]
    methods=sorted({r['model'] for r in rows if r['model'] not in FOCUS})
    if access: assert len(rows)==12
    widths=[(90,'TCKF'),(267,'System-Generated'),(554,'Demand Planner')]
    visible=widths[:1] if xkey=='avg_inventory' else widths
    s=''
    for x,name in visible:
        s+=symbol(x,17,name,size=6.8)+tx(x+15,24,name.replace('System-Generated','System-generated').replace('Demand Planner','Demand planner'),18,NAVY,True)
    if not access:
        x=249 if len(visible)==1 else 807
        s+=symbol(x,17,'Other')+tx(x+15,24,'Other forecasts',18,MUTED)
    s+=tx(18,66,ylabel,20,NAVY,True)
    for j,pol in enumerate(levels):
        rr=[r for r in rows if r['policy']==pol]
        l=47+288*(j%4)
        top=114+(238 if not access else 0)*(j//4)
        height=160 if not access else 298
        width=225
        data=rows if access else rr
        xa,xb,xt=axis([scaled(r,xkey) for r in data])
        ya,yb,yt=axis([scaled(r,ykey) for r in data])
        X=lambda x:l+width*(x-xa)/(xb-xa)
        Y=lambda y:top+height*(yb-y)/(yb-ya)
        title=pol.replace('As-is policy','Current rule').replace('Quantile ','Q')
        s+=tx(l+width/2,top-16,title,21,NAVY,True,'middle')
        for tick in yt:
            s+=rule(l,Y(tick),l+width,Y(tick),GRID)+tx(l-7,Y(tick)+4,f'{tick:g}',14,MUTED,anchor='end')
        for tick in xt:
            s+=rule(X(tick),top,X(tick),top+height,GRID)+tx(X(tick),top+height+18,f'{tick:g}',14,MUTED,anchor='middle')
        s+=rule(l,top,l,top+height,'#a1adb7')+rule(l,top+height,l+width,top+height,'#a1adb7')
        if access:s+=rule(l,Y(0),l+width,Y(0),'#61738a',1.3,True)
        for r in sorted(rr,key=lambda r:r['model'] in FOCUS):
            n=r['model'];x,y=scaled(r,xkey),scaled(r,ykey)
            s+=f'<g><title>{n}, {pol}: {x:g}, {y:g}</title>'+symbol(X(x),Y(y),n,methods.index(n) if n in methods else 0,size=8 if access else 6.7)+'</g>'
    h=486 if access else 566
    s+=tx(586,h-8,xlabel,21,NAVY,True,'middle')
    draw(out,1180,h,ylabel+' against '+xlabel,s)

if __name__=='__main__':
    make('numerical_inventory_results.csv','full-numerical-service.svg','avg_inventory','csl','Average inventory (units)','Cycle service level (%)')
    make('inventory_results.csv','full-empirical-service.svg','proxy_value','csl','Total proxy opening inventory value (US$ thousands)','Cycle service level (%)')
    make('inventory_results.csv','full-empirical-unmet.svg','proxy_value','lost_demand','Total proxy opening inventory value (US$ thousands)','Demand left unmet (%)')
    make('inventory_results.csv','access-three-forecasts.svg','opening_mos','relative_mcpr_loss','Opening months of stock','Modelled relative mCPR loss',access=True)

