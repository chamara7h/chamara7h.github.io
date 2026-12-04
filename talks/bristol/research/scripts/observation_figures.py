"""Build the teaching illustrations and the calibration and quantile panels."""
import csv, math
from html import escape
from presentation_figures import ROOT, label, rule, draw
from quantile_diagrams import reveal, path, box

NAVY='#182d4d'
BLUE='#285e91'
MID='#5485ac'
PALE='#dce8f2'
MUTED='#596b79'
GRID='#dce2e7'
WHITE='#ffffff'

def tx(x,y,s,size=20,c=NAVY,b=False,anchor='start'):
    return label(x,y,s,size,c,anchor,700 if b else 400)

def dot(x,y,r,fill=BLUE):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'

def rect(x,y,w,h,fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'

def series():
    true=[84,91,99,94,105,113,119,123,117,109,106,112,119,127,134,129,122,128,139,148,144,135,132,140]
    obs=true.copy();obs[7:9]=[70,75];obs[15:18]=[0,0,0]
    x=lambda i:80+(i-1)*46
    y=lambda v:441-v*2.18
    s=tx(80,29,'Demand (units)',22,b=True)
    s+=rule(692,23,741,23,NAVY,4)+tx(752,30,'Recorded demand',19)
    s+=reveal(1,rule(954,23,1004,23,MID,3,True)+tx(1014,30,'True demand',19))
    s+=reveal(2,rect(x(7.56),72,85,368,'#faebd7'))+reveal(3,rect(x(15.54),72,134,368,'#e0ebf7'))
    for k in (0,40,80,120,160):
        s+=rule(80,y(k),1146,y(k),GRID)+tx(65,y(k)+6,k,18,MUTED,anchor='end')
    s+=rule(80,72,80,441,MUTED)+rule(80,441,1146,441,MUTED)
    for m in (1,4,8,12,16,20,24):
        s+=rule(x(m),441,x(m),449,MUTED)+tx(x(m),474,m,19,MUTED,anchor='middle')
    s+=tx(617,500,'Month',21,b=True,anchor='middle')
    points=lambda a:' '.join(f'{x(i+1)},{y(v):.1f}' for i,v in enumerate(a))
    s+=f'<polyline points="{points(obs)}" fill="none" stroke="{NAVY}" stroke-width="4.2"/>'
    # Coincident curves are expected in ordinary months. Only the hidden portions need a separate stroke.
    segs=''
    for lo,hi in [(6,9),(14,18)]:
        data=' '.join(f'{x(i+1)},{y(true[i]):.1f}' for i in range(lo,hi+1))
        segs+=f'<polyline points="{data}" fill="none" stroke="{MID}" stroke-width="3.5" stroke-dasharray="8 6"/>'
    s+=reveal(1,segs)
    def note(xx,yy,title,lines,points):
        colour = {"Normal month": "#495968", "Stockout": "#a54e15", "Service interruption": "#2353a1"}[title]
        xp,yp=points[-1]
        if title == "Normal month":
            marker=dot(xp,yp,5,colour)
        elif title == "Stockout":
            marker=f'<polygon points="{xp},{yp-7} {xp-7},{yp+5} {xp+7},{yp+5}" fill="{colour}"/>'
        else:
            marker=rect(xp-5.5,yp-5.5,11,11,colour)
        out=path(points,colour,1.4)+marker
        width=max([len(t) for t in [title]+lines])*10.5+21
        out+=rect(xx-5,yy-23,width,30+len(lines)*23,'white')
        out+=tx(xx,yy,title,22,colour,True)
        return out+''.join(tx(xx,yy+25+22*i,t,19,NAVY) for i,t in enumerate(lines))
    s+=reveal(1,note(104,100,'Normal month',['Clients received what','they requested.'],[(212,161),(212,188),(x(4),y(obs[3]))]))
    s+=reveal(2,note(337,324,'Stockout',['The clinic issued its last units.','Demand was at least that high.'],[(426,303),(426,287),(x(9),y(obs[8]))]))
    s+=reveal(3,note(889,324,'Service interruption',['The clinic recorded zero issues.','Demand is unknown.'],[(893,371),(859,392),(x(17),y(0))]))
    draw('annotated-demand.svg',1180,508,'Recorded and true demand in a 24-month illustration. Three observations are explained on the plot.',s)

def distribution():
    # Each frame starts with exactly the same illustrative normal prior.
    left,right,base=60,1020,355
    X=lambda a:left+a*(right-left)/174
    Y=lambda a:base-182*math.exp(-.5*((a-100)/20)**2)
    stages=[('Normal month','The clinic expected demand of 100 units. It filled all 110 requests.','With a gain of 0.4, the updated estimate is 100 + 0.4 × (110 − 100) = 104 units.'),
            ('Stockout at 100','The clinic issued its last unit at 100.','Only demand of 100 or more is consistent with that stockout.'),
            ('What does the stockout tell us?','Average demand over the remaining part of the curve.','The conditional mean is about 116. It supplies the observation used in the update.'),
            ('Service interruption','The clinic closed. The record says zero units issued.','Demand could have been 80, 100 or 120 units. The closure gives no demand measurement.'),
            ('What if we updated from the zero?','With an illustrative gain of 0.4, a zero would pull the estimate down to 60.','TCKF skips that measurement update and carries forward the predicted mean of 100.')]
    for index,(title,l1,l2) in enumerate(stages):
        area=rect(0,0,1180,486,WHITE)
        area+=tx(12,31,title,27,BLUE,True)+tx(12,66,l1,22)
        if index in (1,2):
            pts=[(X(100),base)]+[(X(a),Y(a)) for a in range(100,175)]+[(X(174),base)]
            area+=f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a,b in pts)}" fill="{PALE}"/>'
            area+=path([(X(a),Y(a)) for a in range(0,101)],'#bec9d3',2.5)+path([(X(a),Y(a)) for a in range(100,175)],NAVY,3.6)
        else:
            area+=path([(X(a),Y(a)) for a in range(0,175)],NAVY,3.6)
        area+=rule(left,base,right,base,MUTED,1.5)
        for a in (0,40,60,80,100,120,140,160):
            area+=rule(X(a),base,X(a),base+6,MUTED)+tx(X(a),base+28,a,18,MUTED,anchor='middle')
        area+=tx((left+right)/2,410,'Monthly demand (units)',21,b=True,anchor='middle')
        if index in (0,1,2,4):
            area+=rule(X(100),153,X(100),base,BLUE,2,True)
            area+=tx(X(100)-11,145,'Stock limit 100' if index in (1,2) else 'Predicted mean 100',20,BLUE,True,'end')
        if index==0:
            area+=rule(X(104),138,X(104),base,NAVY,2.6)
            area+=tx(X(104)+8,128,'Updated estimate 104',20,NAVY,True)
            area+=dot(X(110),base,6)
            area+=path([(X(110),base+7),(X(110),390),(X(117),406),(X(124),406)],BLUE,1.5)
            area+=tx(X(126),413,'110 units observed',19,BLUE)
        if index==2:
            area+=rule(X(115.96),185,X(115.96),base,NAVY,3)+tx(X(115.96)+10,177,'Conditional mean ≈ 116',21,NAVY,True)
        if index in (3,4):
            area+=dot(X(0),base,6)+tx(X(0),base-25,'0 issued',21,BLUE,True)
        if index==3:
            for a,h in [(80,241),(100,160),(120,241)]:
                area+=rule(X(a),h+9,X(a),base,MID,1.5,True)+tx(X(a),h,str(a),19,BLUE,True,'middle')
        if index==4:
            area+=rule(X(60),229,X(60),base,MUTED,2,True)+tx(X(60),217,'Update from zero: 60',19,MUTED,True,'middle')
        area+=tx(12,464,l2,21,NAVY,True)
        draw(f'update-{index}.svg',1180,486,title+'. '+l1+' '+l2,area)
    # A printable page tells the same story without relying on the final animation frame.
    body=''
    for i,(title,lines) in enumerate([('Normal month',['All 110 requests were filled.','100 + 0.4 × (110 − 100) = 104.']),('Stockout',['100 units issued before stock ran out.','Conditional mean ≈ 116 units.']),('Service interruption',['0 units issued during a closure.','The demand estimate stays at 100.'])]):
        l=15+386*i
        body+=tx(l,43,title,23,BLUE,True)
        xp=lambda a:l+12+a*1.89
        yp=lambda a:235-102*math.exp(-.5*((a-100)/20)**2)
        if i==1:
            pts=[(xp(100),235)]+[(xp(a),yp(a)) for a in range(100,173)]+[(xp(172),235)]
            body+=f'<polygon points="{" ".join(f"{a:.2f},{b:.2f}" for a,b in pts)}" fill="{PALE}"/>'
        body+=path([(xp(a),yp(a)) for a in range(173)],NAVY,3)+rule(xp(0),235,xp(172),235,MUTED)
        for a in [0,100,160]:body+=tx(xp(a),257,a,16,MUTED,anchor='middle')
        body+=rule(xp(100),120,xp(100),235,MID,2,True)
        if i==0:body+=rule(xp(104),177,xp(104),235,NAVY,2.4)+dot(xp(110),235,4.5)
        if i==1:body+=rule(xp(116),142,xp(116),235,NAVY,3)+tx(xp(116)+5,139,'116',18,BLUE,True)
        if i==2:body+=dot(xp(0),235,6)
        for j,line in enumerate(lines):body+=tx(l,304+j*32,line,18,NAVY,j==1)
    body+=tx(15,415,'Illustrative prior: mean 100, standard deviation 20 units. Updating from a closure zero with gain 0.4 would give 60.',19,MUTED)
    draw('update-print.svg',1175,445,'The three observation types compared',body)

def rolling():
    s=''
    for j,(setting,base,months) in enumerate([('Numerical experiment','Months 1–70',['71','72','73']),('Côte d’Ivoire','Jan 2016 – Dec 2018',['Jan 2019','Feb 2019','Mar 2019'])]):
        x=12+j*589;g=tx(x,32,setting,25,BLUE,True)
        g+=tx(x,64,'Forecast origin',17,MUTED)+tx(x+140,64,'Information available at that origin',17,MUTED)
        for k in range(3):
            y=89+58*k
            g+=tx(x,y+24,('End of '+str(70+k)) if j==0 else ['Dec 2018','Jan 2019','Feb 2019'][k],19,NAVY)
            g+=box(x+130,y,161,39,'#e4ebf2','#becbd5')+tx(x+210,y+25,base,15,NAVY,False,'middle')
            for n in range(k+1):
                xx=x+298+n*80
                g+=box(xx,y,75,39,BLUE if n==k else '#e4ebf2',BLUE if n==k else '#becbd5')
                g+=tx(xx+37,y+25,months[n],15,'white' if n==k else NAVY,n==k,'middle')
        g+=tx(x,300,'Repeat through month 100.' if j==0 else 'Repeat through December 2019.',20,b=True)
        s+=reveal(1,g) if j else g
    s+=rect(15,332,23,17,'#e4ebf2')+tx(47,347,'Training history',18)+rect(234,332,23,17,BLUE)+tx(267,347,'Month forecast and scored where demand is observable',18)
    draw('expanding-origins.svg',1180,364,'Rolling-origin evaluation with an expanding training window',s)

def coverage():
    with (ROOT/'data/regime_quantile_coverage.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['evaluation_period']=='After interruption']
    s=tx(8,26,'Realised coverage (%)',21,b=True)
    for j,scenario in enumerate(['Short interruptions','Moderate interruptions','Persistent interruptions']):
        l=57+j*381;X=lambda v:l+30+(v-.8)*1720
        Y=lambda v:300-(v-.74)*875
        s+=tx(l+143,66,['Isolated months','Runs of 2–3 months','Runs of 4–6 months'][j],22,b=True,anchor='middle')
        for t in (.75,.8,.85,.9,.95,1):
            s+=rule(l,Y(t),l+320,Y(t),GRID)+tx(l-8,Y(t)+5,round(t*100),15,MUTED,anchor='end')
        s+=rule(X(.8),Y(.8),X(.95),Y(.95),MUTED,1.5,True)
        for v in ['TCKF-Pooled','TCKF-Separated']:
            rr=sorted((r for r in rows if r['scenario']==scenario and r['variant']==v),key=lambda r:float(r['quantile_level']))
            assert len(rr)==4
            colour=BLUE if v=='TCKF-Separated' else '#8497a8'
            shift=-2 if v=='TCKF-Separated' else 2
            pts=[]
            for r in rr:
                xx=X(float(r['quantile_level']))+shift;yy=Y(float(r['mean_coverage']));pts.append((xx,yy))
                lo,hi=Y(float(r['coverage_lower'])),Y(float(r['coverage_upper']))
                s+=rule(xx,lo,xx,hi,colour,1.4)+rule(xx-4,lo,xx+4,lo,colour)+rule(xx-4,hi,xx+4,hi,colour)
            s+=path(pts,colour,2.5)
            for xx,yy in pts:
                s+=dot(xx,yy,4.5,colour) if v=='TCKF-Separated' else f'<polygon points="{xx},{yy-5} {xx-5},{yy+4} {xx+5},{yy+4}" fill="{colour}"/>'
        for t in (.8,.85,.9,.95):s+=tx(X(t),320,round(t*100),18,MUTED,anchor='middle')
    s+=tx(596,354,'Forecast percentile (%)',21,b=True,anchor='middle')+tx(22,404,'●  Separate updates',19,BLUE,True)+tx(268,404,'▲  Pooled updates',19,'#617586',True)+rule(551,398,597,398,MUTED,1.6,True)+tx(607,404,'Nominal coverage',18)+tx(853,404,'Bars: 95% confidence intervals',17,MUTED)
    draw('coverage-after-closure.svg',1177,423,'Controlled simulation. Quantile coverage after a service interruption',s)

if __name__=='__main__':
    series()
    distribution()
    rolling()
    coverage()
