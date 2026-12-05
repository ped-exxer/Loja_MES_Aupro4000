import json,sys
sys.stdout.reconfigure(encoding='utf-8')
def dyn(e):
    out=[]
    for d in e.get('Dynamics',[]):
        t=d['Type'].replace('Dynamic','')
        if t=='Action':
            m=d.get('MouseLeftButtonDown',{}); out.append(f"Act:{m.get('ActionType')}:{m.get('ObjectLink')}={m.get('ObjectValueLink','')}")
        elif t=='Security': out.append(f"Sec:{d.get('ConfirmMessage','')}|dis={d.get('DisableLink','')}")
        elif 'ChangeColorItems' in d: out.append(f"{t}:{d.get('LinkedValue')}:"+','.join(f"{c['ChangeLimit']}>{c['LimitColor']}" for c in d['ChangeColorItems']))
        else: out.append(t+':'+json.dumps({k:v for k,v in d.items() if k not in('Type','BadQualityResourceId','UndefinedQualityResourceId')},ensure_ascii=False))
    return ' '.join(out)
for n in sys.argv[1:]:
    d=json.load(open(f'cur/{n}.json',encoding='utf-8')); r=d['data']['Data'][0]
    print('=====',n,r.get('Size'),r.get('OnResize'),r.get('Background'))
    for e in r['Elements']:
        txt=e.get('LinkedValue') or e.get('LabelLink') or ''
        extra=''
        if e['Type'] in('NumericTextBox',): extra=f" min={e.get('MinValueLink')} max={e.get('MaxValueLink')} fmt={e.get('FormatLink')} u={e.get('CustomUnits')}"
        if e['Type']=='TrendChart': extra=' '+json.dumps({k:v for k,v in e.items() if k not in('Left','Top','Width','Height','Uid')},ensure_ascii=False)[:1500]
        if e['Type'] not in('TextBlock','Rectangle','Ellipse','Gridline','Polygon','Path','Button','NumericTextBox','TrendChart'): extra+=' '+json.dumps({k:v for k,v in e.items() if k not in('Left','Top','Width','Height','Uid','Type')},ensure_ascii=False)[:800]
        print(f"{e['Type'][:10]:10} {e.get('Left'):>5},{e.get('Top'):>4} {e.get('Width')}x{e.get('Height')} fs={e.get('FontSize','')} '{txt}' {dyn(e)}{extra}")
