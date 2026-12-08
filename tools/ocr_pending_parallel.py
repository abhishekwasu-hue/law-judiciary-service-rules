# Parallel OCR of pages marked (pending) in text/**.txt (2 tesseract workers, mar+eng, 200 dpi); then run
# python3 tools/build_text_cache.py --no-ocr to refresh text/INDEX.tsv. usage: python3 tools/ocr_pending_parallel.py <minutes> [glob]
import glob, os, re, subprocess, sys, tempfile, time
from multiprocessing import Pool
R='/home/claude/law-judiciary-service-rules'; os.chdir(R)
HDR=re.compile(r'^=== पृ\. (\d+) \((\w+)\) ===$', re.M)
def pages_of(txt):
    s=open(txt,encoding='utf-8').read(); parts=HDR.split(s)
    out={}; 
    for i in range(1,len(parts),3): out[int(parts[i])]=(parts[i+1],parts[i+2])
    return out
def ocr(job):
    pdf,n=job
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(['pdftoppm','-r','200','-gray','-f',str(n),'-l',str(n),'-png',pdf,td+'/p'],check=True)
        img=sorted(glob.glob(td+'/p*.png'))[0]
        r=subprocess.run(['tesseract',img,'-','-l','mar+eng','--psm','6'],capture_output=True,text=True,env=dict(os.environ,OMP_THREAD_LIMIT='1'))
        return pdf,n,r.stdout.strip()
jobs=[]
for txt in glob.glob(sys.argv[2] if len(sys.argv)>2 else 'text/**/*.txt',recursive=True):
    pdf='pdf/'+txt[len('text/'):-4]+'.pdf'
    for n,(kind,body) in pages_of(txt).items():
        if kind=='pending': jobs.append((pdf,n))
print('jobs',len(jobs),flush=True)
deadline=time.time()+float(sys.argv[1])*60
res={}
with Pool(2) as p:
    for pdf,n,t in p.imap_unordered(ocr,jobs):
        res.setdefault(pdf,{})[n]=t
        if time.time()>deadline: p.terminate(); break
for pdf,d in res.items():
    txt='text/'+pdf[len('pdf/'):-4]+'.txt'; pg=pages_of(txt)
    for n,t in d.items(): pg[n]=('ocr','\n'+t+'\n')
    open(txt,'w',encoding='utf-8').write(''.join(f'=== पृ. {n} ({k}) ==={b}' for n,(k,b) in sorted(pg.items())))
print('done pages',sum(len(d) for d in res.values()))
