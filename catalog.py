import json
import os
import re
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

GENRES = dict(action='أكشن', adventure='مغامرة', animation='رسوم متحركة', comedy='كوميديا', crime='جريمة', documentary='وثائقي', drama='دراما', family='عائلي', fantasy='فانتازيا', horror='رعب', mystery='غموض', romance='رومانسي', scifi='خيال علمي', thriller='تشويق', war='حرب', western='ويسترن', music='موسيقى', history='تاريخ', news='أخبار', reality='تلفزيون الواقع', talk='حواري')
ROWS = [
('Interstellar','بين النجوم',2014,'en','us','scifi adventure','space','Matthew McConaughey · Anne Hathaway','رحلة عبر ثقب دودي بحثاً عن موطن جديد للبشرية.',169,8.7),
('Train to Busan','قطار إلى بوسان',2016,'ko','kr','horror action','zombies','Gong Yoo · Ma Dong-seok','يحاول أب حماية ابنته على متن قطار بينما ينتشر وباء خارج عرباته.',118,7.6),
('Arrival','الوافدة',2016,'en','us','scifi drama','space','Amy Adams · Jeremy Renner','تبحث عالمة لغويات عن طريقة للتفاهم مع زوّار غامضين.',116,7.9),
('Kingdom','المملكة',2019,'ko','kr','horror thriller history','zombies','Ju Ji-hoon · Bae Doona','يتتبع ولي عهد وباءً غامضاً يهدد المملكة.',2,8.3),
('The Martian','المريخي',2015,'en','us','scifi adventure','space','Matt Damon · Jessica Chastain','عالقاً على المريخ، يستخدم رائد فضاء علمه ليبقى حيّاً.',144,8.0),
('Wadjda','وجدة',2012,'ar','sa','drama family','','Waad Mohammed · Reem Abdullah','تضع فتاة من الرياض خطة لشراء دراجة خضراء.',98,7.5),
('Theeb','ذيب',2014,'ar','jo','adventure drama','','Jacir Eid Al-Hwietat · Hassan Mutlag Al-Maraiyeh','يرافق فتى بدوي شقيقه في رحلة محفوفة بالمخاطر عبر الصحراء.',100,7.2),
('Shaun of the Dead','شون والموتى',2004,'en','gb','comedy horror','zombies','Simon Pegg · Nick Frost','يحاول صديقان إنقاذ أحبائهما عند اجتياح الموتى الأحياء للحي.',99,7.9)]
def demo():
    return [dict(id='d'+str(i),title=r[0],arabic=r[1],year=r[2],lang=r[3],production=r[4],genre=r[5].split(),theme=r[6],cast=r[7],synopsis=r[8],length=r[9],rating=r[10],type='series' if i==3 else 'movie',link='',art=i) for i,r in enumerate(ROWS)]

def request(url, key, header, body=None):
    req=Request(url,data=json.dumps(body).encode() if body else None,headers={header:key,'Content-Type':'application/json'})
    with urlopen(req,timeout=8) as response:
        return json.load(response)

def interpret(query):
    q=query.lower().strip()
    if not q: return {},''
    key=os.getenv('GEMINI_API_KEY')
    fields='genre type lang production yearFrom yearTo rating sort theme term'.split()
    if key:
        try:
            model=os.getenv('GEMINI_MODEL','gemini-2.5-flash')
            schema={k:{'type':'STRING'} for k in fields}
            rules='Return only explicit filters. genre one of '+','.join(GENRES)+'. type movie/series, lang and production two-letter lowercase codes, sort newest/oldest, theme zombies/space, term for remaining title/keywords. Never determine availability.'
            data=request('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',key,'x-goog-api-key',{'systemInstruction':{'parts':[{'text':rules}]},'contents':[{'parts':[{'text':query[:400]}]}],'generationConfig':{'responseMimeType':'application/json','responseSchema':{'type':'OBJECT','properties':schema}}})
            parsed=json.loads(data['candidates'][0]['content']['parts'][0]['text'])
            return {k:v for k,v in parsed.items() if k in fields and isinstance(v,str) and v},'Gemini'
        except Exception: pass
    out={}
    groups={'theme':{'zombies':'zombie|زومبي|موتى أحياء','space':'space|فضاء|فضائي'},'type':{'movie':'movie|film|فيلم|أفلام','series':'series|مسلسل'},'lang':{'en':'english|إنجليزي|انجليزي','ko':'korean|كوري','ar':'arabic|عربي'},'sort':{'oldest':'oldest|الأقدم','newest':'newest|الأحدث'},'genre':{k:k+'|'+v for k,v in GENRES.items()}}
    groups['genre']['scifi'] += '|science fiction|sci-fi'
    for field,options in groups.items():
        for value,pattern in options.items():
            if re.search(pattern,q): out[field]=value; break
    years=re.findall(r'\b(?:19|20)\d{2}\b',q)
    if years: out['yearFrom']=years[0];out['yearTo']=years[-1]
    if not out: out['term']=q
    return out,'بحث محلي'

def applies(r,f):
    text=' '.join([r['title'],r.get('arabic',''),r['synopsis'],r['cast']]).lower()
    theme=f.get('theme')
    terms={'space':['space','astronaut','mars','planet','فضاء'],'zombies':['zombie','undead','زومبي']}
    return (all(not f.get(k) or f[k]==r.get(k) for k in ('type','lang','production')) and
            (not f.get('genre') or f['genre'] in r['genre']) and
            (not theme or theme==r['theme'] or any(t in text for t in terms.get(theme,[theme]))) and
            f.get('term','').lower() in text and r['id'] not in f.get('exclude','').split(',') and
            float(f.get('yearFrom') or 0)<=r['year']<=float(f.get('yearTo') or 9999) and r['rating']>=float(f.get('rating') or 0))

class Live:
    def get(self,path,params=None):
        return request('https://api.movieofthenight.com/v4/'+path+'?'+urlencode(params or {}),os.environ['CATALOG_API_KEY'],'X-API-Key')
    def fetch(self,region,cursor,f):
        countries=self.get('countries')
        if not any(s['id']=='netflix' for s in countries.get(region,{}).get('services',[])): return [],'', 'unsupported'
        params={'country':region,'catalogs':'netflix','order_by':'release_date','order_direction':'desc'}
        for local,remote in [('lang','show_original_language'),('yearFrom','year_min'),('yearTo','year_max'),('type','show_type'),('genre','genres'),('term','keyword')]:
            if f.get(local): params[remote]=f[local]
        if f.get('theme'): params['keyword']={'zombies':'zombie','space':'space'}.get(f['theme'],f['theme'])
        if f.get('rating'): params['rating_min']=int(float(f['rating'])*10)
        if f.get('sort')=='oldest': params['order_direction']='asc'
        if cursor: params['cursor']=cursor
        data=self.get('shows/search/filters',params)
        rows=[]
        for s in data['shows']:
            for o in s['streamingOptions'].get(region,[]):
                if o['service']['id']!='netflix' or o['type']!='subscription' or (o.get('expiresOn') or 1e12)<time.time(): continue
                link=o['link'].split('?')[0]
                if not re.fullmatch(r'https://(?:www\.)?netflix\.com/(?:[a-zA-Z-]{2,10}/)?title/[0-9]+/?',link): link=''
                rows.append(dict(id=s['id'],title=s['title'],arabic='',year=s.get('releaseYear') or s.get('firstAirYear') or 0,lang=s.get('originalLanguage',f.get('lang','')),production='',genre=[g['id'] for g in s['genres']],theme='',cast=' · '.join(s['cast']),synopsis=s['overview'],length=s.get('runtime') or s.get('seasonCount'),rating=s['rating']/10,type=s['showType'],link=link,art=len(rows)%8))
                break
        return rows,data.get('nextCursor') or '', 'live'

def search(f,provider=None):
    region=f.get('region','ps')
    cursor=f.get('cursor','')
    if provider or os.getenv('CATALOG_API_KEY'):
        try: rows,nxt,status=(provider or Live()).fetch(region,cursor,f)
        except Exception: rows,nxt,status=[],'','outage'
    else: rows,nxt,status=[],'','unsupported' if region=='ps' else 'unverified'
    if status!='live': rows=demo()
    rows=sorted((r for r in rows if applies(r,f)),key=lambda r:r['year'],reverse=f.get('sort')!='oldest')
    if status!='live':
        start=int(cursor) if cursor.isdigit() else 0
        nxt=str(start+4) if start+4<len(rows) else ''
        rows=rows[start:start+4]
    return rows,nxt,status
