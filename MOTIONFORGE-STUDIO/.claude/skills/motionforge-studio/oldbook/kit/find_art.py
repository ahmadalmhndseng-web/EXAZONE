"""Find free old art.
python3 find_art.py book "Octopus vulgaris" "Octopus"   illustrated pages in old nature books (use Latin names). First run downloads a big index, 2 to 4 minutes.
python3 find_art.py museum "machine gun" "Ford"         free-to-use Smithsonian photos and drawings, about a minute.
Prints web addresses to use in art.json. Look at the images before you choose."""
import sys,gzip,json,os,io,urllib.request,concurrent.futures as cf
kind,terms=sys.argv[1],[t.lower() for t in sys.argv[2:]]
B='https://bhl-open-data.s3.amazonaws.com/'; S='https://smithsonian-open-access.s3.us-west-2.amazonaws.com/'
def lines(url):
    with urllib.request.urlopen(url) as r:
        for l in io.TextIOWrapper(gzip.GzipFile(fileobj=r) if url.endswith('.gz') else r,encoding='utf-8',errors='ignore'): yield l
if kind=='book':
    if not os.path.exists('models/pages.tsv'):
        items={}
        for l in lines(B+'data/item.txt.gz'):
            p=l.split('\t')
            if len(p)>6: items[p[0]]=p[3]
        os.makedirs('models',exist_ok=True)
        with open('models/pages.tmp','w') as o:
            for l in lines(B+'data/page.txt.gz'):
                p=l.split('\t')
                if len(p)>8 and 'Illustration' in p[8] and items.get(p[1]) and not p[3][:4]>'1925': o.write(f'{p[0]}\t{items[p[1]]}\t{p[2]}\t{p[3]}\n')
        os.rename('models/pages.tmp','models/pages.tsv')
    ids=set()
    for l in lines(B+'data/pagename.txt.gz'):
        if any(t in l.lower() for t in terms): ids|={x for x in l.split('\t') if x.isdigit()}
    n=0
    for l in open('models/pages.tsv'):
        i,b,s,y=l.rstrip('\n').split('\t')
        if i in ids: print(f'{B}images/{b}/{b}_{int(s):04d}.jp2',y or 'year unknown, check the book'); n+=1
    print(n,'pages')
else:
    def one(a):
        k,h=a; o=[]
        try:
            for l in lines(f'{S}metadata/edan/{k}/{h:02x}.txt'):
                if '"CC0"' in l and '"media":[' in l and any(t in l.lower() for t in terms):
                    d=json.loads(l); m=d['content']['descriptiveNonRepeating']['online_media']['media'][0]
                    if m.get('usage',{}).get('access')=='CC0' and any(t in d['title'].lower() for t in terms): o.append(f"{S}media/{k}/{m['idsId']}.jpg  {d['title'][:80]}")
        except Exception: pass
        return o
    with cf.ThreadPoolExecutor(16) as ex:
        for o in ex.map(one,[(k,h) for k in ('nmah','nasm','npg') for h in range(256)]):
            for x in o: print(x)
