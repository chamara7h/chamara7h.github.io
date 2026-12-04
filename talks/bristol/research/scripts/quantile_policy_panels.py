"""Four quantile-policy panels from the numerical and empirical tables in the E-companion."""
import csv, math
from presentation_figures import ROOT, draw, rule
from observation_figures import tx,dot,NAVY,BLUE,MID,MUTED,GRID

def axis_range(values):
    a,b=min(values),max(values)
    span=max(b-a,1e-6)*1.09
    unit=10**math.floor(math.log10(span/4))
    step=next(x*unit for x in [1,2,2.5,5,10] if x*unit>=span/4)
    low=math.floor(a/step)*step
    high=math.ceil(b/step)*step
    return low,high,[low+i*step for i in range(round((high-low)/step)+1)]

def mark(x,y,name,index):
    if name=='TCKF': return dot(x,y,6,NAVY)
    if name=='System-Generated': return f'<polygon points="{x},{y-7} {x-6.5},{y+5} {x+6.5},{y+5}" fill="none" stroke="{MID}" stroke-width="2.7"/>'
    if name=='Demand Planner': return rule(x-7,y,x+7,y,BLUE,3)+rule(x,y-7,x,y+7,BLUE,3)
    sides=[3,4,5,6][index%4];angle=(index//4)*26
    pts=' '.join(f'{x+4.6*math.cos(math.radians(angle+k*360/sides)):.2f},{y+4.6*math.sin(math.radians(angle+k*360/sides)):.2f}' for k in range(sides))
    return f'<polygon points="{pts}" fill="none" stroke="#909aa5" stroke-width="1.6"/>'

def panels(csvfile,stem,xvar,yvar,xunit,yunit):
    with (ROOT/'data'/csvfile).open(encoding='utf-8-sig') as f: rows=[r for r in csv.DictReader(f) if r['policy'] in ['Quantile 80','Quantile 85','Quantile 90','Quantile 95']]
    def v(r,k):
        value=float(r[k])
        if k=='proxy_value':return value/1000
        if k in ('csl','lost_demand'):return value*100
        return value
    xmin,xmax,xt=axis_range([v(r,xvar) for r in rows])
    ymin,ymax,yt=axis_range([v(r,yvar) for r in rows])
    body=tx(15,32,yunit,21,b=True)
    bench={name:i for i,name in enumerate(sorted({r['model'] for r in rows}-{'TCKF','Demand Planner','System-Generated'}))}
    for j,q in enumerate([80,85,90,95]):
        l=58+288*j;X=lambda a:l+(a-xmin)/(xmax-xmin)*220;Y=lambda a:325-(a-ymin)/(ymax-ymin)*222
        body+=tx(l+110,77,f'Quantile {q}',23,BLUE,True,'middle')
        for tick in yt:
            body+=rule(l,Y(tick),l+220,Y(tick),GRID)
            if j==0:body+=tx(l-7,Y(tick)+5,f'{tick:g}',15,MUTED,anchor='end')
        for tick in xt:
            body+=rule(X(tick),103,X(tick),325,GRID)+tx(X(tick),351,f'{tick:g}',15,MUTED,anchor='middle')
        if yvar=='relative_mcpr_loss':body+=rule(l,Y(0),l+220,Y(0),MUTED,1.4,True)
        rr=sorted([r for r in rows if r['policy']==f'Quantile {q}'],key=lambda r:r['model'] not in bench)
        for r in rr:
            name=r['model'];xx,yy=v(r,xvar),v(r,yvar)
            body+=f'<g><title>{name}, Q{q}: {xx:g}, {yy:g}</title>'+mark(X(xx),Y(yy),name,bench.get(name,0))+'</g>'
    body+=tx(581,387,xunit,21,b=True,anchor='middle')
    xx=22
    legend=[('TCKF','TCKF')]+([] if xvar=='avg_inventory' else [('System-Generated','System-generated'),('Demand Planner','Demand planner')])
    for method,title in legend:
        body+=mark(xx,432,method,0)+tx(xx+17,439,title,19,b=True);xx+=len(title)*10+67
    body+=tx(xx,439,'Grey symbols: other methods',18,MUTED)
    draw(stem+'-quantiles.svg',1180,464,f'{yunit} and {xunit} across all four quantile policies',body)

if __name__=='__main__':
    panels('numerical_inventory_results.csv','policies-numerical','avg_inventory','csl','Average inventory (units)','Months fully served (%)')
    panels('inventory_results.csv','policies-service','proxy_value','csl','Total proxy opening inventory value (US$ thousands)','Months fully served (%)')
    panels('inventory_results.csv','policies-unmet','proxy_value','lost_demand','Total proxy opening inventory value (US$ thousands)','Demand left unmet (%)')
    panels('inventory_results.csv','policies-access','opening_mos','relative_mcpr_loss','Opening months of stock','Relative mCPR loss')

