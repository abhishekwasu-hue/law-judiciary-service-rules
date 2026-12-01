import json,re,sys
L=open(sys.argv[1],encoding='utf-8').read().split('\n')
cur=None;sec={};items=[];buf=None
lines=[]
for l in L:
    if l.startswith(' ') and lines: lines[-1]+=l
    else: lines.append(l)
key=None
for l in lines:
    if l.startswith('##'):
        if l.startswith('##ROW'):
            n,lab=l[6:].split('|',1)
            lab=re.sub(r'^Para No\.','',lab)
            items.append({"para":lab,"remarks":[]}); key='row'
        elif l.startswith('##SECTION'):
            items.append({"section":l[10:]}); key=None
        elif l=='##END': key=None
        else: key=l[2:]; sec[key]=''
        continue
    if not l.strip(): continue
    if key=='row': items[-1]['remarks'].append(l.strip())
    elif key: sec[key]=l.strip()
for it in items:
    if 'remarks' in it: it['remarks']='\n'.join(it['remarks'])
spec={"parawise":{"case":"WRIT PETITION NO. 10801 OF 2026","petitioner":"Shri. Sunil Raosaheb Kalekar & Ors.",
 "respondent":"The State of Maharashtra and Ors.","intro":sec['INTRO'],"paras":items}}
json.dump(spec,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len([i for i in items if 'para' in i]),'rows')
