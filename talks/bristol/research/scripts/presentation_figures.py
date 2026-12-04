"""Build presentation figures from the paper's published vector chart and results table."""
import csv
import math
import re
from html import escape
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
NAVY, TEAL, GOLD, PLUM, GREY = "#212b49", "#285e91", "#965005", "#794878", "#7b858f"

def label(x, y, text, size=18, colour=NAVY, anchor="start", weight=400):
    return f'<text x="{x:.2f}" y="{y:.2f}" fill="{colour}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}">{escape(str(text))}</text>'

def rule(x1, y1, x2, y2, colour, width=1, dashed=False):
    dash = ' stroke-dasharray="5 5"' if dashed else ''
    return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{colour}" stroke-width="{width}"{dash}/>'

def draw(name, width, height, title, body):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{escape(title)}" viewBox="0 0 {width} {height}" font-family="Inter,Arial,sans-serif"><title>{escape(title)}</title>{body}</svg>'
    (ROOT / 'assets' / name).write_text(svg, encoding="utf-8")

def ranks():
    page = PdfReader(ROOT / "data/nemenyi_side_by_side.pdf").pages[0]
    content = page.get_contents().get_data().decode('latin-1')
    # R's vector plot draws one horizontal comparison interval per model.
    segments = [(float(x), float(y), float(end)) for x,y,end,y2 in
                re.findall(r'([\d.]+) ([\d.]+) m\s+([\d.]+) ([\d.]+) l\s+S', content)
                if y == y2 and 30 < float(y) < 220 and 0 < float(end)-float(x) < 30]
    panels = [[], []]
    def read_label(text, cm, tm, font, size):
        match = re.fullmatch(r'(.+?)\s+−\s+([\d.]+)', text.strip())
        if not match: return
        model, rank = match.group(1), float(match.group(2))
        panel = int(tm[4] > 430)
        picks = [(x,e) for x,y,e in segments if int(x>430)==panel and abs(y-tm[5]-4.31)<.03]
        assert len(picks)==1, (model,picks)
        left,right=picks[0]
        panels[panel].append((model.replace('Syntetos−Boylan Approx','SBA'), rank, left, right))
    page.extract_text(visitor_text=read_label)
    for rows, name in zip(panels,["synthetic","empirical"]):
        assert len(rows)==14 and rows[0][0]=="TCKF"
        # Calibrate against the horizontal tick spacing in each source panel.
        units_per_rank = 14.295 if name=="synthetic" else 23.595
        x = lambda rank: 247+(rank-2)*26
        half = (rows[0][3]-rows[0][2])/2/units_per_rank
        body = f'<rect x="{x(rows[0][1]-half)}" y="12" width="{2*half*26}" height="332" fill="#e3edf5"/>'
        for tick in [2,4,6,8,10,12]:
            body += rule(x(tick),12,x(tick),348,"#e2e5e8") + label(x(tick),374,tick,17,anchor="middle")
        for i,(model,rank,start,end) in enumerate(rows):
            y=25+i*24
            c=TEAL if i==0 else GREY
            h=(end-start)/2/units_per_rank
            body+=label(1,y+6,model,17.5,c if i==0 else NAVY,weight=700 if i==0 else 400)
            body+=rule(x(rank-h),y,x(rank+h),y,c,2.3)+rule(x(rank-h),y-4,x(rank-h),y+4,c,2)+rule(x(rank+h),y-4,x(rank+h),y+4,c,2)
            body+=f'<circle cx="{x(rank)}" cy="{y}" r="4.3" fill="{c}"/>'
            if i==0: body+=label(x(rank+h)+9,y+6,f'{rank:.2f}',17,TEAL,weight=700)
        body+=label(387,402,'Mean rank',19,anchor='middle')
        draw(f'rank-{name}.svg',548,408,f'Nemenyi mean ranks and 95% comparison intervals, {name}',body)

def shape(x,y,name,colour):
    size=6.5
    models=['Censored Linear Regression','Linear Regression','Mean','Censored Mean','Naive','Syntetos-Boylan Approx','ARIMA','Censored ARIMA','ETS','TimeGPT','Censored TimeGPT','LightGBM','Censored LightGBM']
    if name=='TCKF': return f'<circle cx="{x}" cy="{y}" r="7" fill="{colour}" stroke="white" stroke-width="1"/>'
    if name=='System-Generated': return f'<rect x="{x-6.5}" y="{y-6.5}" width="13" height="13" fill="{colour}" stroke="white"/>'
    if name=='Demand Planner': return f'<polygon points="{x},{y-8} {x+8},{y+7} {x-8},{y+7}" fill="{colour}" stroke="white"/>'
    n=models.index(name)
    # Open and crossed shapes distinguish overlapping background benchmarks.
    sides=[4,3,4,5,3,6,4,5,6,3,5,6,4][n]
    phi=[0,-90,45,-90,90,0,45,90,30,0,0,15,0][n]
    pts=[(x+size*math.cos(math.radians(phi+360*k/sides)),y+size*math.sin(math.radians(phi+360*k/sides))) for k in range(sides)]
    vertices=' '.join(f'{a:.2f},{b:.2f}' for a,b in pts)
    cross=rule(x-3,y,x+3,y,colour,1.1) if n>=6 else ''
    return f'<polygon points="{vertices}" fill="none" stroke="{colour}" stroke-width="1.7"/>'+cross

def access():
    with (ROOT/"data/inventory_results.csv").open(encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    colours={"TCKF":TEAL, "System-Generated":GOLD, "Demand Planner":PLUM}
    for policy,stem in [('As-is policy','current'),('Quantile 90','q90')]:
        points=[r for r in rows if r['policy']==policy]
        assert len(points)==16
        x=lambda v: 74+(v-1.5)*104
        y=lambda v: 42+(.08-v)*1710
        body=label(73,18,"Relative mCPR loss",19)
        for tick in [-.04,0,.04,.08]:
            body+=rule(74,y(tick),520,y(tick),'#86919a' if tick==0 else '#e2e5e8',1.4,tick==0)
            body+=label(62,y(tick)+5,f'{tick:.2f}',17,anchor='end')
        for tick in range(2,6):
            body+=rule(x(tick),41,x(tick),262,'#e2e5e8')+label(x(tick),287,tick,17,anchor='middle')
        for row in sorted(points,key=lambda r:r['model'] in colours):
            name=row['model']
            body+=f'<g><title>{escape(name)}: {row["opening_mos"]} months, {row["relative_mcpr_loss"]} relative mCPR loss</title>'
            body+=shape(x(float(row['opening_mos'])),y(float(row['relative_mcpr_loss'])),name,colours.get(name,'#89929c'))+'</g>'
        body+=label(298,320,'Opening months of stock',19,anchor='middle')
        draw(f'access-{stem}.svg',546,330,f'{policy}, Côte d’Ivoire. Modelled modern contraceptive prevalence loss relative to TCKF.',body)

if __name__ == '__main__':
    ranks()
    access()

