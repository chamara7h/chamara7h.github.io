"""Draw original teaching diagrams and the quantile-policy results for the Glasgow talk."""
import csv
import math
from html import escape
from presentation_figures import ROOT, NAVY, TEAL, GOLD, GREY, label, rule, draw

def text(x,y,lines,size=20,colour=NAVY,weight=400,leading=27):
    return ''.join(label(x,y+i*leading,line,size,colour,weight=weight) for i,line in enumerate(lines))

def box(x,y,w,h,fill='#fff',stroke='#9aa7b0',r=5):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'

def path(points, colour=NAVY, width=2.5):
    return '<polyline points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in points)+f'" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'

def arrow(points):
    x,y=points[-1]
    return path(points,'#627281',1.8)+f'<path d="M{x-7},{y-4} L{x},{y} L{x-7},{y+4}" fill="none" stroke="#627281" stroke-width="1.8"/>'

def reveal(n,content):
    return f'<g class="fragment" data-fragment-index="{n}">{content}</g>'

def filter_diagram():
    body=label(10,27,'Prediction for this month',23,weight=700)+label(321,27,'What did the clinic record?',23,weight=700)+label(830,27,'Forecast for next month',23,weight=700)
    body+=rule(10,43,1170,43,'#7a95ad',2)
    body+=box(10,117,239,126,'#f1f4f7','#bcc9d2')+text(26,149,['Expected demand'],22,weight=700)
    body+=path([(28,196),(49,184),(72,191),(95,176),(119,179),(143,169),(166,178),(190,163),(220,164)],NAVY)
    body+=label(26,225,'Level, trend, seasonality',17)
    body+=path([(249,180),(280,180)],'#627281',1.8)
    rows=[(65,'Normal month','Use the units issued.','The record measures demand.'),(160,'Stockout','Use expected demand given','that demand reached the stock limit.'),(255,'Service interruption','Skip the measurement update.','Carry the predicted state forward.')]
    for i,(y,title,a,b) in enumerate(rows):
        content=arrow([(280,180),(280,y+40),(307,y+40)])+box(311,y,382,80,'#fff','#b6c3ca')
        content+=label(327,y+23,title,21,[NAVY,'#285e91','#536f86'][i],weight=700)+text(327,y+46,[a,b],17,leading=20)
        content+=path([(693,y+40),(738,y+40),(738,180)],'#627281',1.8)
        body+=reveal(i,content) if i else content
    final=arrow([(738,180),(785,180)])+box(790,131,379,100,NAVY,NAVY)
    final+=text(811,161,['Predict next month'],23,'white',700)+text(811,190,['Project the updated level, trend','and seasonal state.'],19,'white',leading=24)
    final+=path([(979,232),(979,257)],'#627281',1.8)+'<path d="M975,250 L979,257 L983,250" fill="none" stroke="#627281" stroke-width="1.8"/>'
    final+=box(790,262,379,74,'#e8f0f6','#7194b0')+label(807,289,'Calibrate uncertainty',21,weight=700)+label(807,316,'Use past errors from uncensored months.',17)
    body+=reveal(3,final)
    draw('tckf-decision.svg',1180,349,'Three updates in the Truncated Conformal Kalman Filter',body)

def backtest():
    xs=[444,601,758,915]
    body=label(13,32,'What the model knows',23,weight=700)+label(445,32,'What we score',23,weight=700)
    body+=rule(10,48,1135,48,'#7a95ad',2)
    for j,(a,b,lab,dates) in enumerate([('Months 1–70','Numerical experiment','Through month 70',['71','72','73','… 100']),('Jan 2016 – Dec 2018','Côte d’Ivoire','Through Dec 2018',['Jan','Feb','Mar','… Dec 2019'])]):
        y=75+119*j
        group=label(13,y+16,b,20,TEAL,weight=700)+box(13,y+32,372,34,'#e9eef2','#d0d9df')+label(26,y+56,a,19)+arrow([(387,y+48),(428,y+48)])
        for k,x in enumerate(xs):
            group+=box(x,y+32,125,34,'#fff4c8','#bd8a0f')+label(x+62,y+55,dates[k],18,anchor='middle')
            if k<3: group+=arrow([(x+125,y+48),(x+148,y+48)])
        body+=reveal(1,group) if j else group
    body+=label(13,304,'After each forecast, add the newly observed month to the training history and move the origin forward.',22,weight=600)
    draw('one-month-backtest.svg',1160,321,'Expanding training window, one month ahead at successive forecast origins',body)

def policy():
    body=label(12,32,'Forecast next month’s demand',22,weight=700)
    # An illustrative normal distribution with Q90 at 140; there are no facility observations in this example.
    px=lambda v:24+(v-40)*2.14
    py=lambda v:205-100*math.exp(-.5*((v-110)/(30/1.2815515655))**2)
    body+=rule(24,206,333,206,GREY)+path([(px(v),py(v)) for v in range(40,181)],NAVY)
    body+=label(px(110),236,'110',17,anchor='middle')+label(24,267,'Demand in units',19)
    x90=px(140)
    marks=label(454,32,'Set a stock target',22,weight=700)
    marks+=rule(x90,py(140)-12,x90,206,GOLD,3)+label(x90,236,'140',18,GOLD,'middle',700)+label(x90-4,93,'Q90',19,GOLD,'middle',700)
    marks+=arrow([(341,167),(420,167)])+box(444,100,296,130,'#fff4c8','#bc8a18')+label(465,138,'90th percentile',23,weight=700)+label(465,190,'140 units',35,weight=700)
    body+=reveal(1,marks)
    calc=label(843,32,'Order the shortfall',22,weight=700)
    calc+=arrow([(743,167),(813,167)])+text(844,104,['Stock on hand','Already on order'],21,leading=34)+text(1110,104,['70','25'],21,weight=700,leading=34)
    calc+=rule(840,151,1160,151,'#aab6be')+label(844,182,'Inventory position',21)+label(1110,182,'95',21,weight=700)
    calc+=box(839,205,322,56,NAVY,NAVY)+label(856,241,'Order 140 − 95 = 45',24,'white',weight=700)
    body+=reveal(2,calc)
    draw('quantile-order.svg',1180,287,'Illustrative 90th percentile stock target of 140 units and an order for 45',body)

def quantile_outcomes():
    settings=[('Numerical experiment','numerical_inventory_results.csv','avg_inventory','Average stock (units)'),
              ('Côte d’Ivoire','inventory_results.csv','opening_mos','Opening months of stock')]
    body=''
    for i,(title,csvfile,stock,desc) in enumerate(settings):
        with (ROOT/'data'/csvfile).open(encoding='utf-8-sig') as f:
            rows=[r for r in csv.DictReader(f) if r['model']=='TCKF' and r['policy'].startswith('Quantile')]
        rows.sort(key=lambda r:int(r['policy'].split()[1]))
        assert len(rows)==4
        x=20+i*585
        picture=label(x,25,title,24,TEAL,weight=700)+label(x,57,'Months fully served (%)',18)
        xs=[x+105+k*118 for k in range(4)]
        y=lambda value:220-(value-.80)*930
        for v in (.80,.85,.90,.95):
            picture+=rule(x+52,y(v),x+522,y(v),'#dce2e5')+label(x+42,y(v)+5,f'{v*100:.0f}',17,anchor='end')
        points=[(axis,y(float(row['csl']))) for axis,row in zip(xs,rows)]
        picture+=path(points,NAVY,2.8)
        for axis,row in zip(xs,rows):
            value=float(row['csl']);yy=y(value);level=int(row['policy'].split()[1]); selected=level==90
            picture+=f'<circle cx="{axis}" cy="{yy}" r="{7 if selected else 5}" fill="{GOLD if selected else NAVY}"/>'
            picture+=label(axis,yy-12,f'{value*100:.1f}',17,GOLD if selected else NAVY,'middle',700 if selected else 400)
            picture+=label(axis,248,f'Q{level}',17,NAVY,'middle',700 if selected else 400)
            picture+=label(axis,319,f'{float(row[stock]):.2f}',19,GOLD if selected else NAVY,'middle',700 if selected else 400)
        picture+=rule(x,265,x+530,265,'#c9d1d6')+label(x,289,desc,18,weight=600)
        body+=reveal(1,picture) if i else picture
    draw('quantile-service.svg',1160,331,'Achieved cycle service and stock for TCKF under the four quantile targets',body)

if __name__=='__main__':
    filter_diagram()
    backtest()
    policy()
    quantile_outcomes()

