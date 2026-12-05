# Helpers para montar elementos de tela (Canvas) do BluePlant
WATER='#FF38BDF8'; GREEN='#FF22C55E'; GRAY='#FF94A3B8'; RED='#FFEF4444'; AMBER='#FFF59E0B'; DARK='#FF475569'; PIPE_OFF='#FF64748B'
T='Bancada/'
def tag(p): return '@Tag.'+T+p
def panel(x,y,w,h,title=None,ts=15):
    e=[{"Type":"Rectangle","Left":x,"Top":y,"Width":w,"Height":h,"FillTheme":"PanelBackground","StrokeTheme":"DefaultBorder","StrokeThickness":1,"RadiusX":4,"RadiusY":4}]
    if title: e.append(text(x+12,y+8,w-24,22,title,ts,bold=True,theme='TextAccentForeground'))
    return e
def text(x,y,w,h,s,size=13,bold=False,theme='TextForeground',align=None,fg=None):
    d={"Type":"TextBlock","Left":x,"Top":y,"Width":w,"Height":h,"LinkedValue":s,"FontSize":size,"TextWrapping":"NoWrap"}
    if fg: d["Foreground"]=fg
    else: d["ForegroundTheme"]=theme
    if bold: d["FontWeight"]="Bold"
    if align: d["TextAlignment"]=align
    return d
def value(x,y,w,h,tagp,unit='',size=15,bold=True,label=None,lw=0,lsize=12):
    out=[]
    if label:
        out.append(text(x,y+(size-lsize)/2+1,lw,h,label,lsize,theme='TextSubtleForeground')); x+=lw; w-=lw
    s='{'+tag(tagp)+'}'+((' '+unit) if unit else '')
    out.append(text(x,y,w,h,s,size,bold=bold))
    return out
def led(x,y,tagp,on=GREEN,off=GRAY,d=14,expr=None):
    lv=expr if expr else tag(tagp)
    return {"Type":"Ellipse","Left":x,"Top":y,"Width":d,"Height":d,"StrokeTheme":"DefaultBorder","StrokeThickness":1,"Fill":off,
            "Dynamics":[{"Type":"FillColorDynamic","LinkedValue":lv,"ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":off},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":on}]}]}
def ledlabel(x,y,w,tagp,label,on=GREEN,off=GRAY,size=13,expr=None):
    return [led(x,y+2,tagp,on,off,expr=expr), text(x+22,y,w-22,20,label,size)]
def nav(x,y,w,h,label,display,size=13):
    return {"Type":"Button","Left":x,"Top":y,"Width":w,"Height":h,"LabelLink":label,"FontSize":size,"HorizontalContentAlignment":"Center","VerticalContentAlignment":"Center",
            "Dynamics":[{"Type":"ActionDynamic","MouseLeftButtonDown":{"Type":"DynamicActionInfo","ActionType":"OpenDisplay","ObjectLink":display}}]}
def cmd(x,y,w,h,label,cmdtag,confirm=None,size=13,bg=None,disable=None):
    dyn=[{"Type":"ActionDynamic","ForceChange":True,"MouseLeftButtonDown":{"Type":"DynamicActionInfo","ActionType":"SetValue","ObjectLink":tag('Cmd/'+cmdtag),"ObjectValueLink":"1"}}]
    sec={"Type":"SecurityDynamic"}
    if confirm: sec.update({"ConfirmRequired":True,"ConfirmMessage":confirm})
    if disable: sec["DisableLink"]=disable
    if confirm or disable: dyn.append(sec)
    d={"Type":"Button","Left":x,"Top":y,"Width":w,"Height":h,"LabelLink":label,"FontSize":size,"HorizontalContentAlignment":"Center","VerticalContentAlignment":"Center","Dynamics":dyn}
    if bg: d["Background"]=bg
    return d
def entry(x,y,w,h,sptag,mn,mx,fmt='N1',step='1',unit=''):
    d={"Type":"NumericTextBox","Left":x,"Top":y,"Width":w,"Height":h,"LinkedValue":tag('SP/'+sptag),"MinValueLink":str(mn),"MaxValueLink":str(mx),"StepLink":step,
       "FormatLink":fmt,"LabelPosition":"None","FontSize":14,"HorizontalContentAlignment":"Right","VerticalContentAlignment":"Center"}
    if unit: d["CustomUnits"]=' '+unit
    return d
def trend(x,y,w,h,pens,dur='10m',ymin=0,ymax=100,nav=False,legend='BottomPanel'):
    ch=[]
    for p in pens:
        tg,label,color=p[:3]
        pen={"Type":"TrendPen","LinkedValue":tag(tg),"PenLabel":label,"Stroke":color,"StrokeThickness":2,"Auto":False}
        if len(p)>3:
            pen.update({"LimitMinMaxValue":True,"MinValue":p[3],"MaxValue":p[4]})
        ch.append(pen)
    d={"Type":"TrendChart","Left":x,"Top":y,"Width":w,"Height":h,"Duration":dur,"YMinValue":ymin,"YMaxValue":ymax,"YLabels":5,"XLabels":4,"XGridLines":6,"YGridLines":5,
       "LegendPlacement":legend,"VerticalCursor":True,"NavigationControls":nav,"BackgroundTheme":"ControlBackground","ForegroundTheme":"TextForeground","BorderBrushTheme":"DefaultBorder",
       "Pens":{"Type":"TrendPenList","Children":ch}}
    return d
def pipe(points,color=WATER,th=6,left=0,top=0,flowexpr=None):
    # points: lista de (x,y) absolutos -> Gridline relativo
    xs=[p[0] for p in points]; ys=[p[1] for p in points]; L=min(xs); Tp=min(ys)
    pts=' '.join(f'{p[0]-L},{p[1]-Tp}' for p in points)
    d={"Type":"Gridline","Left":L,"Top":Tp,"Width":max(xs)-L or th,"Height":max(ys)-Tp or th,"Points":pts,"Stroke":color,"StrokeThickness":th,"StrokeLineJoin":"Round","StrokeLineCap":"Round"}
    if flowexpr:
        d["Dynamics"]=[{"Type":"LineColorDynamic","LinkedValue":flowexpr,"ChangeColorItems":[{"Type":"ChangeColorItem","ChangeLimit":0,"LimitColor":PIPE_OFF},{"Type":"ChangeColorItem","ChangeLimit":1,"LimitColor":color}]}]
    return d
def page(name,elements,w=1366,h=712,onresize='StretchUniform',desc=''):
    return {"Name":name,"PanelType":"Canvas","DisplayMode":"Page","Navigate":True,"Size":f"{w} x {h}","OnResize":onresize,"Width":w,"Height":h,
            "Background":"theme:PageBackground","Description":desc,"Elements":elements}
