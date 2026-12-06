from functools import lru_cache
from html import escape
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl,urlsplit,urlencode,quote
import os,time
from catalog import GENRES,interpret,search,demo
BASE=Path(__file__).resolve().parent
if (BASE/'.env').is_file():
    for line in (BASE/'.env').read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            k,v=line.split('=',1);os.environ.setdefault(k.strip(),v.strip())
REGIONS={'ps':'فلسطين','ae':'الإمارات','us':'الولايات المتحدة','gb':'بريطانيا','ca':'كندا','fr':'فرنسا','de':'ألمانيا','jo':'الأردن','sa':'السعودية','eg':'مصر','kr':'كوريا الجنوبية','jp':'اليابان','in':'الهند','tr':'تركيا','es':'إسبانيا'}
LANG={'ar':'العربية','en':'الإنجليزية','ko':'الكورية','fr':'الفرنسية','de':'الألمانية','ja':'اليابانية','es':'الإسبانية','hi':'الهندية','tr':'التركية'}
TYPE={'movie':'فيلم','series':'مسلسل'}
FIELDS={'region':('بلد مشاهدة نتفليكس',REGIONS),'genre':('النوع الفني',GENRES),'theme':('الموضوع',{'zombies':'زومبي','space':'فضاء'}),'type':('شكل العمل',TYPE),'lang':('اللغة الأصلية',LANG),'production':('بلد الإنتاج',REGIONS),'yearFrom':('سنة الإصدار من',None),'yearTo':('سنة الإصدار إلى',None),'rating':('أقل تقييم',None),'sort':('الترتيب',{'newest':'الأحدث','oldest':'الأقدم'})}
STATUS={'unsupported':'بلد المشاهدة خارج تغطية المصدر. نعرض عيّنة استكشافية.','outage':'تعذّر الاتصال بمصدر التوفّر. نعرض عيّنة استكشافية.','unverified':'مصدر التوفّر غير متصل. نعرض عيّنة استكشافية.','live':'التوفّر بحسب Movie of the Night في بلد المشاهدة.'}
def e(x):return escape(str(x),quote=True)
def url(f,path='/'):return path+'?'+urlencode({k:v for k,v in f.items() if v})
def anchor(h,label,attrs=''):return f'<a href="{e(h)}" {attrs}>{label}</a>'
def page(body):
    return '<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>شو نحضر؟ | أحمد وهاشم</title><link rel="stylesheet" href="/style.css"><header><a href="/">◉ &nbsp; شو نحضر؟</a><span>دليل أحمد وهاشم السينمائي</span></header><main>'+body+'</main><footer>شو نحضر؟ &nbsp; / &nbsp; دليل الأفلام والمسلسلات</footer><div id="toast" role="status"></div><script src="/client.js"></script></html>'
def control(k,f):
    label,opts=FIELDS[k]; value=f.get(k,'ps' if k=='region' else '')
    if opts:
        items=([('','الكل')] if k not in ('region','sort') else [])+list(opts.items())
        el='<select name="'+k+'">'+''.join(f'<option value="{v}" '+('selected' if v==value else '')+'>'+e(n)+'</option>' for v,n in items)+'</select>'
    else:el=f'<input name="{k}" type="number" min="0" max="{10 if k=="rating" else 9999}" step="{0.1 if k=="rating" else 1}" value="{e(value)}">'
    return '<label>'+label+el+'</label>'
def hidden(f):return ''.join(f'<input type="hidden" name="{e(k)}" value="{e(v)}">' for k,v in f.items() if v)
def card(r,f,status,detail=False):
    info=anchor(url(dict(f,id=r['id']),'/title'),'تفاصيل العمل ←')
    external='target="_blank" rel="noopener noreferrer"'
    link=r['link'] if status=='live' else ''
    art=f'<img alt="رسم تحريري" src="/assets/scene{r["art"]%8}.jpg">'
    poster=anchor(link,art,external) if link else art
    actions=anchor(link,'شاهد على نتفليكس ↗',external)+f'<button data-copy="{e(link)}">نسخ رابط نتفليكس</button>' if link else ''
    actions+=f'<button data-copy="{e(r["title"])}">نسخ الاسم</button>'
    watched=','.join(filter(None,[f.get('exclude'),r['id']]))
    actions+=anchor(url(dict(f,exclude=watched,cursor='',id='')),'شاهدته ✓')
    badge='التوفّر بحسب المصدر' if status=='live' else 'عيّنة · التوفّر غير موثّق'
    extras=''
    if detail:
        extras=f'<p>{e(r["synopsis"])}</p><p>بطولة &nbsp; {e(r["cast"])}</p><p>المدة / المواسم &nbsp; {e(r["length"] or "—")} {"موسم" if r["type"]=="series" else "دقيقة"} · اللغة الأصلية &nbsp; {e(LANG.get(r["lang"],"غير محددة"))} · بلد الإنتاج &nbsp; {e(REGIONS.get(r["production"],"غير محدد"))}</p>'
    return f'<article><div class="poster">{poster}<small>{badge}</small></div><section><div class="meta">{TYPE[r["type"]]} &nbsp; / &nbsp; إصدار {r["year"]} <b>★ {r["rating"]}</b></div><h2>{e(r.get("arabic") or r["title"])}</h2><div class="en" dir="auto">{e(r["title"])}</div><p>{" · ".join(e(GENRES.get(g,g)) for g in r["genre"])}</p>{extras}<div class="actions">{info if not detail else ""}{actions}</div></section></article>'
def render(f,path):
    region=f.setdefault('region','ps')
    if region not in REGIONS: raise ValueError()
    if f.get('q'):
        parsed,method=interpret(f.pop('q'));f.update(parsed);f['method']=method;f.pop('cursor',None)
    rows,nxt,status=search(f)
    if path=='/title':
        record=next((r for r in rows if r['id']==f.get('id')),None)
        return page(anchor(url(dict(f,id='')),'→ العودة إلى الفهرس')+('<div class="detail">'+card(record,f,status,True)+'</div>' if record else '<p>العمل غير متاح ضمن هذه الصفحة.</p>'))
    topic=lambda val,name:anchor(url(dict(f,theme=val,cursor='')),name)
    hero='<div class="hero"><div class="eyebrow">سينما &nbsp; / &nbsp; تلفزيون</div><h1>شو نحضر <em>الليلة؟</em></h1><p>من الفضاء لآخر قطار زومبي، اختار على مزاجك.</p><form>'+hidden({k:v for k,v in f.items() if k in ('region','exclude')})+'<input name="q" aria-label="وصف البحث" placeholder="احكيلنا شو عبالك تحضر…" maxlength="400"><button>ابحث ←</button></form><div class="topics">'+topic('space','↗ فضاء')+topic('zombies','↗ زومبي')+'</div></div>'
    chips=''
    for k,(label,opts) in FIELDS.items():
        if f.get(k) and k!='region': chips+=anchor(url(dict(f,**{k:'','cursor':''})),e(label+' · '+(opts or {}).get(f[k],f[k]))+' ×')
    if f.get('term'):chips+=anchor(url(dict(f,term='',cursor='')),e(f['term'])+' ×')
    for x in filter(None,f.get('exclude','').split(',')):
        name=next((r['title'] for r in demo() if r['id']==x),x)
        chips+=anchor(url(dict(f,exclude=','.join(i for i in f['exclude'].split(',') if i!=x),cursor='')),'شاهدته · '+e(name)+' ×')
    form='<form class="filters">'+hidden({k:f[k] for k in ('term','exclude') if k in f})+control('region',f)+'<details><summary>تصفية النتائج</summary><div class="fields">'+''.join(control(k,f) for k in FIELDS if k!='region')+'</div></details><button>تطبيق</button></form>'
    result='<div class="grid">'+''.join(card(r,f,status) for r in rows)+'</div>' if rows else '<section>لا توجد نتائج مطابقة في هذه الصفحة. جرّب تعديل الفلاتر.</section>'
    return page(hero+form+'<div class="chips">'+chips+'</div><div class="heading"><h2>رفّ المشاهدة</h2><span>'+e(REGIONS[region])+'</span></div><p class="notice">'+STATUS[status]+' '+e(f.get('method',''))+'</p>'+result+('<p>'+anchor(url(dict(f,cursor=nxt)),'الصفحة التالية ←')+'</p>' if nxt else ''))
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u=urlsplit(self.path)
        if u.path=='/healthz':body=b'ok';mime='text/plain'
        elif u.path in ('/','/title'):
            try: body=render(dict(parse_qsl(u.query)),u.path).encode()
            except (ValueError,OverflowError):self.send_error(400);return
            mime='text/html; charset=utf-8'
        elif u.path in ('/style.css','/client.js') or u.path in [f'/assets/scene{i}.jpg' for i in range(8)]:
            body=(BASE/u.path[1:]).read_bytes();mime='text/css' if u.path.endswith('css') else 'text/javascript' if u.path.endswith('js') else 'image/jpeg'
        else:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
if __name__=='__main__':ThreadingHTTPServer((os.getenv('HOST','127.0.0.1'),int(os.getenv('PORT','8765'))),Handler).serve_forever()
