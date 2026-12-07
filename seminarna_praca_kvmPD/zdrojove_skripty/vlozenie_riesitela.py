import re, json, os, shutil
from xml.sax.saxutils import escape
pages=json.load(open('pages.json')) if os.path.exists('pages.json') else None
u=open('x/word/document.xml',encoding='utf8').read()
P=re.compile(r'<w:p[ >](?:(?!</w:p>).)*?</w:p>|<w:p(?: [^>]*)?/>',re.S)
def txt(x): return ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>',x))
def norm(t): return t.replace('\xa0',' ')
def find(pred):
    for mm in P.finditer(u):
        if pred(norm(txt(mm.group(0))),mm.group(0)): return mm
    raise Exception('nf')
def starts(s): return lambda t,x: t.startswith(s)
def ppr(x):
    m=re.search(r'<w:pPr>.*?</w:pPr>',x,re.S); return m.group(0) if m else ''
def first_rpr(x):
    m=re.search(r'<w:r(?: [^>]*)?>(<w:rPr>.*?</w:rPr>)?',x,re.S); return (m.group(1) or '') if m else ''
def run(t,rpr=''): return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'
def set_text(pred,new):
    global u
    mm=find(pred); x=mm.group(0); rpr=re.sub(r'<w:b/>|<w:bCs/>','',first_rpr(x)) if 'Nadpis' not in x else first_rpr(x)
    u=u[:mm.start()]+'<w:p>'+ppr(x)+run(new,rpr)+'</w:p>'+u[mm.end():]
def replace_text(pred,old,new):
    mm=find(pred); t=norm(txt(mm.group(0))); assert old in t,(old,t[:80]); set_text(pred,t.replace(old,new))
def delete(pred):
    global u
    mm=find(pred); u=u[:mm.start()]+u[mm.end():]
def insert_after(pred,xml):
    global u
    mm=find(pred); u=u[:mm.end()]+xml+u[mm.end():]

# --- media
rels=open('x/word/_rels/document.xml.rels',encoding='utf8').read()
for rid,src,dst in [('rId901','img_7.png','solver_nastavenie.png'),('rId902','img_8.png','solver_vysledok.png'),('rId903','sheet.png','excel_harok.png')]:
    shutil.copy(src,'x/word/media/'+dst)
    if rid not in rels: rels=rels.replace('</Relationships>',f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{dst}"/></Relationships>')
open('x/word/_rels/document.xml.rels','w',encoding='utf8').write(rels)
def img(rid,cx,cy,did,name):
    return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{did}" name="{name}"/>'
     '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
     '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
     f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{did}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
     f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
     f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
EMU=360000  # per cm
w1=int(7.7*EMU); h1=int(w1*1176/1212); w2=int(7.7*EMU); h2=int(w2*827/1255)
w3=int(16*EMU); h3=int(w3*436/1848)

# --- caption formatting from graph caption
gm=find(starts('Obrázok 1:')); cap_ppr=ppr(gm.group(0)); cap_rpr=first_rpr(gm.group(0))
gimg=find(lambda t,x:'<w:drawing>' in x); img_ppr=ppr(gimg.group(0))
replace_text(starts('Obrázok 1:'),'Obrázok 1:','Obrázok 3:')
replace_text(starts('Výsledky sú zapísané v sieťovom grafe'),'(Obrázok 1)','(Obrázok 3)')

# --- insert Solver screenshots only
replace_text(starts('Model bol prenesený do hárku'),'výsledky sčíta.','výsledky sčíta. Nastavenie doplnku Riešiteľ a hlásenie o nájdení riešenia sú na Obrázku 1, hárok s optimálnym riešením na Obrázku 2.')
figs=('<w:p>'+img_ppr+img('rId901',w1,h1,901,'Riešiteľ – nastavenie')+run('  ')+img('rId902',w2,h2,902,'Riešiteľ – výsledok')+'</w:p>'
     +'<w:p>'+cap_ppr+run('Obrázok 1: Nastavenie doplnku Riešiteľ (vľavo) a hlásenie o nájdení optimálneho riešenia (vpravo)',cap_rpr)+'</w:p>'
     +'<w:p>'+img_ppr+img('rId903',w3,h3,903,'Excel – hárok s riešením')+'</w:p>'
     +'<w:p>'+cap_ppr+run('Obrázok 2: Hárok MS Excel s optimálnym riešením po spustení Riešiteľa',cap_rpr)+'</w:p>')
insert_after(starts('Metóda riešenia: Simplex LP'),figs)
# --- TOC page numbers
if pages:
    def tocfix(mm):
        x=mm.group(0)
        if 'w:leader="dot"' not in x: return x
        t=norm(txt(x)); m=re.match(r'(.*?)(\d+)$',t)
        if not m: return x
        h=m.group(1)
        if h in pages and str(pages[h])!=m.group(2):
            rs=list(re.finditer(r'<w:t[^>]*>'+m.group(2)+'</w:t>',x))
            if rs: r=rs[-1]; x=x[:r.start()]+re.sub(r'>\d+<','>'+str(pages[h])+'<',r.group(0))+x[r.end():]
        return x
    u=P.sub(tocfix,u)
heads=[norm(txt(mm.group(0))).strip() for mm in P.finditer(u) if re.search(r'<w:pStyle w:val="Nadpis[12]"',mm.group(0)) and txt(mm.group(0)).strip()]
json.dump(heads,open('heads.json','w'),ensure_ascii=False)
open('y.xml','w',encoding='utf8').write(u)
