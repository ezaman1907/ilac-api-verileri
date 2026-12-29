import zipfile, re, sys
import xml.etree.ElementTree as ET
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def col_index(ref):
    n=0
    for ch in re.match(r'[A-Z]+',ref).group(0): n=n*26+ord(ch)-64
    return n-1
def sheets(path):
    z=zipfile.ZipFile(path)
    return [n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml$',n)]
def rows(path, sheet=None):
    z=zipfile.ZipFile(path)
    shared=[]
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.parse(z.open('xl/sharedStrings.xml')).getroot().findall('m:si',NS):
            shared.append(''.join(t.text or '' for t in si.iter('{%s}t'%NS['m'])))
    sheet=sheet or sorted(sheets(path))[0]
    for ev,el in ET.iterparse(z.open(sheet)):
        if el.tag=='{%s}row'%NS['m']:
            out=[]
            for c in el.findall('m:c',NS):
                i=col_index(c.get('r')); t=c.get('t'); v=c.find('m:v',NS)
                if t=='s' and v is not None: val=shared[int(v.text)]
                elif t=='inlineStr': val=''.join(x.text or '' for x in c.iter('{%s}t'%NS['m']))
                else: val=v.text if v is not None else ''
                while len(out)<=i: out.append('')
                out[i]=(val or '').strip()
            yield out
            el.clear()
