# 定時抓公開資料，整理成小檔案。某一項抓不到就沿用上一次的
import json,re,subprocess,sys,os,io,zipfile,html,datetime as D,time
OUT=sys.argv[1];OLD=sys.argv[2] if len(sys.argv)>2 else '';os.makedirs(OUT,exist_ok=True)
H=os.path.dirname(os.path.abspath(__file__));TT=json.load(open(H+'/tt.json',encoding='utf8'))
now=D.datetime.now(D.timezone(D.timedelta(hours=8)));ms=int(time.time()*1000);today=now.date()
def get(u,t=60):
    e=''
    for x in([],['--http1.1','--tls-max','1.2']):
        r=subprocess.run(['curl','-sSL','--fail','--compressed','--retry','2','--retry-delay','5','-m',str(t),*x,'-A','Mozilla/5.0 (compatible; tainan-sewer-walk; +https://anon5523.github.io/tainan-sewer-walk/)',u],capture_output=True)
        # 有些主機送完資料沒有正常收線（56），內容其實完整；後面解析會再檢查
        if r.returncode==0 or r.returncode==56 and len(r.stdout)>400:return r.stdout
        e='curl %d %s (%d)'%(r.returncode,r.stderr.decode(errors='replace').strip()[-90:],len(r.stdout))
    raise RuntimeError(e)
txt=lambda u,t=60:get(u,t).decode('utf-8-sig',errors='replace')
def news(h):
    o=[];S=set()
    for m in re.finditer(r'<(tr|li)\b.*?</\1>',h,re.S|re.I):
        b=m[0];a=re.search(r'<a\b[^>]*href="[^"]*News_Content\.aspx[^"]*[?&](?:amp;)?s=(\d+)[^"]*"[^>]*>(.*?)</a>',b,re.S|re.I);d=re.search(r'(1\d\d)-(\d\d)-(\d\d)',re.sub('<[^>]+>',' ',b))
        if not a or not d or a[1] in S:continue
        q=re.search(r'\btitle="([^"]*)"',a[0][:a[0].find('>')+1]);t=re.sub(r'\s+',' ',html.unescape((q and q[1]) or re.sub('<[^>]+>','',a[2]))).strip()[:80]
        if len(t)<6:continue
        S.add(a[1]);o.append([int(a[1]),f'{int(d[1])+1911}-{d[2]}-{d[3]}',t])
    return o
W='https://wrb1.tainan.gov.tw/News.aspx?n=5234&sms=9749'
def f_wrb():
    L=news(txt(W))[:30]
    if len(L)<3:raise RuntimeError('empty')
    return dict(L=L)
def f_wrba():
    M={}
    for p in range(1,16):
        L=news(txt(f'{W}&page={p}&PageSize=200',90));k=len(M)
        for q in L:M.setdefault(q[0],q)
        if len(M)==k or len(L)<20:break
        time.sleep(1)
    if len(M)<20:raise RuntimeError('few')
    return dict(L=list(M.values()))
def f_moc():
    o={};ok=0;e=None;n=today.isoformat();z=(today+D.timedelta(31)).isoformat()
    for k in(17,5,11,1,15):
        try:J=json.loads(txt(f'https://cloud.culture.tw/frontsite/trans/SearchShowAction.do?method=doFindTypeJ&category={k}',90));ok+=1
        except Exception as x:e=x;continue
        for a in J:
            s=[{q:i.get(q) for q in('time','endTime','location','locationName','latitude','longitude')} for i in(a.get('showInfo') or []) if re.search('[臺台]南',i.get('location') or '') and n<=str(i.get('time') or '')[:10].replace('/','-')<=z]
            if s:o[a.get('UID')]=dict(UID=a.get('UID'),title=a.get('title'),sourceWebPromote=a.get('sourceWebPromote'),showInfo=s[:40])
    if not ok:raise e
    return dict(L=list(o.values())[:200])
def low(o,k):
    for q in o:
        if q.lower()==k:return o[q]
def trains(J):
    I=low(J,'traininfos') or [];cd=lambda s:re.sub(r'\D','',str(low(s,'station'))).zfill(4);rows=lambda t:(lambda r:r if isinstance(r,list) else list(r.values()))(low(t,'timeinfos') or [])
    nw=any(re.match('3',cd(s)) for t in I for s in rows(t));o=[]
    def mn(s):
        p=[int(x) for x in str(s or '').split(':')];return p[0]*60+(p[1] if len(p)>1 else 0)+(p[2] if len(p)>2 else 0)/60
    for t in I:
        S=[]
        for s in rows(t):
            try:S.append((int(low(s,'order')),cd(s) if nw else TT['o'].get(cd(s),cd(s)),mn(low(s,'arrtime')),mn(low(s,'deptime'))))
            except Exception:pass
        S.sort(key=lambda s:s[0])
        if len(S)<2 or not any(s[1] in TT['z'] for s in S):continue
        la=-1;ad=0;L=[]
        for _,c,a,d in S:
            v=[]
            for m in(a,d):
                m+=ad
                if m<la-600:ad+=1440;m+=1440
                la=m;r=int(m*2+.5)/2;v.append(int(r) if r==int(r) else r)
            if c in TT['z']:L.append([int(c),*v])
        nm=lambda c:TT['n'].get(c) or TT['z'].get(c) or '—';y=str(low(t,'carclass') or '')
        o.append([str(low(t,'train')),TT['y'].get(y) or('自強' if y.startswith('110') else '莒光' if y.startswith('111') else '區間'),nm(S[0][1]),nm(S[-1][1]),L])
    return o
def f_tra():
    B='https://ods.railway.gov.tw';h=txt(B+'/tra-ods-web/ods/download/dataResource/railway_schedule/JSON/list');days={}
    for i in range(3):
        ds=(today+D.timedelta(i)).strftime('%Y%m%d');u=None
        for a in re.finditer(r'<a\b[^>]*href="([^"]*)"[^>]*>(.*?)</a>',h,re.S|re.I):
            if ds in re.sub('<[^>]+>','',a[2]):
                m=re.search(r'exceptionDataResource/([0-9a-f]{16,})',a[1])
                if m:u=m[1];break
        if not u:continue
        L=trains(json.loads(txt(B+'/tra-ods-web/ods/download/dataResource/exceptionDataResource/'+u,120)))
        if sum(any(q[0]==4220 for q in t[4]) for t in L)>=40:days[ds]=L
    if not days:raise RuntimeError('no day')
    return dict(days=days)
def arr(o,d=0):
    if d>4 or not isinstance(o,(dict,list)):return None
    if isinstance(o,list):return o if o and isinstance(o[0],dict) and 'EventName' in o[0] else None
    for v in o.values():
        r=arr(v,d+1)
        if r:return r
def f_twt():
    z=zipfile.ZipFile(io.BytesIO(get('https://media.taiwan.net.tw/XMLReleaseAll_public/v2.0/Zh_tw/Event-json.zip',180)));A=None
    for n in z.namelist():
        if n.lower().endswith('.json') and not A:A=arr(json.loads(z.read(n).decode('utf-8-sig')))
    if not A:raise RuntimeError('no list')
    K=('EventID','EventName','PositionLat','PositionLon','PostalAddress','LocatedCities','StartDateTime','EndDateTime','SocialMediaURLs','WebsiteURL');L=[];n=today.isoformat()
    for a in A:
        try:la,lo=float(a.get('PositionLat') or 0),float(a.get('PositionLon') or 0)
        except Exception:continue
        if 22.85<la<23.45 and 119.95<lo<120.7 and max(str(a.get('EndDateTime') or ''),str(a.get('StartDateTime') or ''))[:10].replace('/','-')>=n:L.append({k:a[k] for k in K if a.get(k)})
    return dict(L=L[:300])
st={}
for n,f in(('wrb',f_wrb),('wrba',f_wrba),('moc',f_moc),('tra',f_tra),('twt',f_twt)):
    try:o=f();o['at']=ms;st[n]=dict(ok=1,n=len(o.get('L') or o.get('days')))
    except Exception as x:
        o=None;st[n]=dict(ok=0,e=str(x)[:160])
        if OLD:
            try:o=json.loads(txt(f'{OLD}/{n}.json',30));st[n]['old']=o.get('at')
            except Exception:pass
    if o:json.dump(o,open(f'{OUT}/{n}.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
    print(n,st[n],flush=True)
json.dump(dict(at=ms,t=now.strftime('%Y-%m-%d %H:%M'),st=st),open(OUT+'/meta.json','w',encoding='utf8'),ensure_ascii=False)
