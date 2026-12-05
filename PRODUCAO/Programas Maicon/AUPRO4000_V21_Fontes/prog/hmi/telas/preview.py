"""Prévia aproximada das telas (PNG) a partir do XML gerado: python preview.py <pasta do XML> <pasta das PNG>.
Não é captura do TIA. Valores de exemplo sem zeros à esquerda; botões com animação no estado 1 (ex.: Automático);
listas de texto no valor 2 (ex.: etapa Aquecer, motivo Emergência)."""
import sys, os, re, html
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
try:
    F = ImageFont.truetype("tahoma.ttf", 16)
    FB = ImageFont.truetype("tahomabd.ttf", 16)
except Exception:
    F = FB = ImageFont.load_default()

def col(s):
    return tuple(int(x) for x in s.split(","))

def attrs(e):
    al = e.find("AttributeList")
    return {c.tag: (c.text or "") for c in al} if al is not None else {}

def mtext(e, comp):
    for m in e.iter("MultilingualText"):
        if m.get("CompositionName") == comp:
            t = m.find(".//Text").text or ""
            return re.sub(r"<[^>]+>", "", html.unescape(t))
    return ""

_FC = {}

def fnt(e, default_bold=False):
    """Fonte do objeto (FontItem gerado com --fonts) ou Tahoma 16."""
    fi = e.find(".//Hmi.Globalization.FontItem/AttributeList")
    size, bold = 16, default_bold
    if fi is not None:
        size = int(fi.findtext("FontSize", "16"))
        bold = fi.findtext("FontStyle", "Regular") == "Bold"
    k = (size, bold)
    if k not in _FC:
        try:
            _FC[k] = ImageFont.truetype("tahomabd.ttf" if bold else "tahoma.ttf", size)
        except Exception:
            _FC[k] = ImageFont.load_default()
    return _FC[k], size

def sample(fmt):
    """Valor de exemplo para o padrão de formato, sem zeros à esquerda (ShowLeadingZeros = false)."""
    s = fmt.startswith("s")
    f = fmt.lstrip("s")
    ip, _, dp = f.partition(".")
    n = "12" if len(ip) >= 2 else "1"
    return n + ("." + "5" * len(dp) if dp else "")

def anim_state(e):
    """Cores da faixa 1 da animação de aparência (prévia mostra o estado 'ligado'/automático)."""
    rng = list(e.iter("Hmi.Dynamic.Range"))
    for r in rng:
        if r.findtext("AttributeList/LowerLimit") == "1":
            return col(r.findtext("AttributeList/BackColor")), col(r.findtext("AttributeList/ForeColor"))
    return None

TL = {}

def tl_text(name, val=2):
    if name not in TL:
        TL[name] = {}
        p = os.path.join(src, name + ".xml")
        if os.path.exists(p):
            for en in ET.parse(p).getroot().iter("Hmi.TextGraphicList.TextListEntry"):
                TL[name][int(en.findtext("AttributeList/From"))] = mtext(en, "Text")
    return TL[name].get(val, "<" + name + ">")

def draw_items(d, root):
    layer = root.find(".//Hmi.Screen.ScreenLayer/ObjectList")
    if layer is None:
        return
    for e in layer:
        a = attrs(e)
        x, y, w, h = int(a.get("Left", 0)), int(a.get("Top", 0)), int(a.get("Width", 0)), int(a.get("Height", 0))
        t = e.tag.split(".")[-1]
        bw = int(a.get("BorderWidth", 1))
        if t == "Rectangle":
            r = int(a.get("RoundCornerWidth", 20))  # padrão do TIA = 20 (cantos arredondados)
            if r > 0:
                d.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=r // 2, fill=col(a["BackColor"]), outline=col(a["BorderColor"]))
            else:
                d.rectangle([x, y, x + w - 1, y + h - 1], fill=col(a["BackColor"]), outline=col(a["BorderColor"]))
        elif t == "Circle":
            rng = [col(r.find("AttributeList/BackColor").text) for r in e.iter("Hmi.Dynamic.Range")]
            d.ellipse([x, y, x + w, y + h], fill=rng[-1] if rng else (150, 150, 150), outline=(0, 0, 0))
        elif t == "TextField":
            txt = mtext(e, "Text")
            f, sz = fnt(e)
            tw = d.textlength(txt, font=f)
            if tw > w:
                d.rectangle([x, y, x + w, y + h], outline=(255, 0, 255))   # texto não cabe: marca em magenta
            if bw > 0:   # TextField sem BorderWidth no XML = borda preta de 1 px no TIA
                d.rectangle([x, y, x + w - 1, y + h - 1], outline=(0, 0, 0))
            tx = x + (w - tw) / 2 if a.get("HorizontalAlignment") == "Center" else x
            d.text((tx, y + (h - sz) // 2 - 1), txt, fill=col(a.get("ForeColor", "0,0,0")), font=f)
        elif t == "IOField":
            fill = col(a["BackColor"]) if "BackColor" in a else ((255, 255, 255) if a.get("Mode") == "InOutput" else (225, 225, 225))
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=fill, outline=col(a.get("BorderColor", "0,0,0")) if bw > 0 else fill)
            f, sz = fnt(e)
            txt = sample(a.get("FormatPattern", "9")) + a.get("Unit", "")
            tw = d.textlength(txt, font=f)
            al = a.get("HorizontalAlignment"); tx = x + 6 if al == "Left" else (x + (w - tw) / 2 if al == "Center" else x + w - tw - 6)
            d.text((tx, y + (h - sz) // 2 - 1), txt, fill=col(a.get("ForeColor", "0,0,0")), font=f)
        elif t == "SymbolicIOField":
            fill = col(a.get("BackColor", "255,255,255"))
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=fill, outline=col(a.get("BorderColor", "0,0,0")) if bw > 0 else fill)
            tl = e.find("LinkList/TextList/Name")
            f, sz = fnt(e)
            d.text((x + 6, y + (h - sz) // 2 - 1), tl_text(tl.text) if tl is not None else "?", fill=col(a.get("ForeColor", "0,0,0")), font=f)
        elif t == "Button":
            back, fore = col(a.get("BackColor", "200,205,210")), col(a.get("ForeColor", "0,0,0"))
            st = anim_state(e)
            if st:
                back, fore = st
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=back, outline=col(a.get("BorderColor", "80,80,80")))
            txt = mtext(e, "TextOff")
            f, sz = fnt(e)
            tw = d.textlength(txt, font=f)
            d.text((x + (w - tw) / 2, y + (h - sz) // 2 - 1), txt, fill=fore, font=f)
        elif t == "GraphicView":
            d.rectangle([x, y, x + w - 1, y + h - 1], fill=col(a.get("BackColor", "255,255,255")))
            pic = e.find("LinkList/Picture/Name")
            gfile = os.path.join(src, pic.text + " files", "DefaultImageStream.png") if pic is not None else ""
            if os.path.exists(gfile):
                g = Image.open(gfile).convert("RGBA").resize((w, h))
                d._image.paste(g, (x, y), g)
            else:
                d.rectangle([x, y, x + w - 1, y + h - 1], outline=(255, 0, 255))

tpl = ET.parse(os.path.join(src, "Modelo_AUPRO.xml")).getroot()
for fn in sorted(os.listdir(src)):
    if not re.match(r"0\d_.*\.xml$", fn):
        continue
    root = ET.parse(os.path.join(src, fn)).getroot()
    bg = root.find("Hmi.Screen.Screen/AttributeList/BackColor")
    im = Image.new("RGB", (800, 480), col(bg.text) if bg is not None else (232, 236, 240))
    d = ImageDraw.Draw(im)
    draw_items(d, tpl)
    draw_items(d, root)
    im.save(os.path.join(out, fn.replace(".xml", ".png")))
print("ok")
