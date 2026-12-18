"""V2 : sept sources Excel, nettoyage réel, journal et import JSON.
Usage: python scripts/data.py generate  (écrase seulement les 7 fichiers de excel_bruts_v2)
       python scripts/data.py           (nettoie sans regénérer)
Les fichiers V1 excel_bruts sont laissés intacts.
"""
from pathlib import Path
import sys, csv, json, math, importlib.util
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from collections import defaultdict
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'excel_bruts_v2'
OUT=ROOT/'migration'/'v2'
RAW.mkdir(exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('validation',ROOT/'addons/ensiasd_school/models/validation.py')
V=importlib.util.module_from_spec(spec);spec.loader.exec_module(V)
YEAR='DEMO-2026-2027'
headers={
'01_etudiants':['code','name','email','phone','track','year','level'],
'02_professeurs':['code','name','email','phone','modules'],
'03_modules_filieres':['code','name','track','track_name','teacher','semester','element','element_name','element_weight','assessment','assessment_name','kind','assessment_weight'],
'04_horaires':['code','name','module','teacher','start','stop','room'],
'05_controles':['code','name','module','teacher','start','stop','room'],
'06_examens':['code','name','module','teacher','start','stop','room','session'],
'07_notes':['student','year','module','element','assessment','session','status','note','finale_normale_declaree']}
TRACKS={'F01':'MGSI','F02':'Filière Data (fictive)'}
NAMES=['ERP','Gouvernance SI','Bases de données','Réseaux','Gestion de projet',
       'Python','Statistiques','Machine Learning','Data Engineering','Visualisation',
       'Audit SI','ERP avancé','Urbanisation SI','Cybersécurité','Gestion des services IT',
       'Data Mining','Deep Learning','Cloud Data','Bases NoSQL','BI',
       'Gouvernance avancée','Architecture entreprise','Pilotage SI','Sécurité SI','Transformation digitale',
       'MLOps','Data Governance','IA générative','Big Data','Analytique avancée']
FIRST=['Amine','Salma','Yassine','Aya','Mehdi','Imane','Omar','Sara','Hamza','Nour','Anas','Lina','Adam','Meryem','Ilyas']
LAST=['Alaoui','Bennani','El Fassi','Amrani','Idrissi','Tazi','Berrada','Mansouri','Raji','Saidi','Kettani','Naciri','Ziani','Sabri','Jabri']
def catalog():
    mods=[]
    for i,name in enumerate(NAMES):
        block=i//5; tr='F01' if block%2==0 else 'F02'; sem=str([1,1,2,2,5,5][block])
        mods.append((f'M{i+1:02}',name,tr,sem,f'P{i%8+1:02}'))
    return mods
def levels(tr,lv):
    return [m for m in catalog() if m[2]==tr and m[3] in ({'1':('1','2'),'2':('3','4'),'3':('5',)}[lv])]
def generate():
    rr={k:[] for k in headers}
    for i in range(30):
        code=f'E{i+1:03}'; tr='F01' if i<15 else 'F02'; lv='3' if i%15>=12 else '1'
        rr['01_etudiants'].append([code,FIRST[i%15]+' '+LAST[(i+(i//15)*3)%15],code.lower()+'@example.com',f'060000{i+1:04}',tr,YEAR,lv])
    for i in range(8):
        code=f'P{i+1:02}'
        rr['02_professeurs'].append([code,'Pr. '+LAST[i],code.lower()+'@example.com',f'050000{i+1:04}',','.join(m[0] for m in catalog() if m[4]==code)])
    for i,(mod,name,tr,sem,teacher) in enumerate(catalog()):
        for e,w in [(1,50 if mod=='M01' else 60),(2,50 if mod=='M01' else 40)]:
            elem=f'{mod}-E{e}'
            for kind,short,aw in [('control','CC',40),('exam','EX',60)]:
                rr['03_modules_filieres'].append([mod,name,tr,TRACKS[tr],teacher,sem,elem,f'{name} / élément {e}',w,f'{elem}-{short}', 'Contrôle continu' if kind=='control' else 'Examen',kind,aw])
        # Calendar examples: semesters 1 and 5 share autumn term, 2 is spring.
        base=datetime(2026,9,14,9) if sem in ('1','5') else datetime(2027,2,1,9)
        offset_day=i//2
        for weeks,key,prefix,label,session in [(0,'04_horaires','H','Cours',None),(5,'05_controles','C','Contrôle',None),(14,'06_examens','X','Examen','normal'),(18,'06_examens','R','Rattrapage','retake')]:
            start=base+timedelta(weeks=weeks,days=offset_day,hours=(i%2)*3)
            row=[f'{prefix}{i+1:02}',f'{label} {name}',mod,teacher,start.strftime('%Y-%m-%d %H:%M'),(start+timedelta(hours=2)).strftime('%Y-%m-%d %H:%M'),f'S{(i%2)+1:02}']
            if session: row.append(session)
            rr[key].append(row)
    def note_case(student,mod):
        # Distinct reproducible scenarios; calculations performed by validation.py.
        i=int(student[1:]); j=int(mod[1:])
        a=14+((i+j)%3); b=15+((i+2*j)%3)
        statuses={}; ret={}
        if mod=='M01':
            special={1:(5,20,{1:13}),2:(9,10,{1:14,2:15}),3:(10,11,{1:8,2:9}),4:(6,18,{}),5:(14,10,{}),6:(12,14,{1:13}),7:(8,8,{}),8:(9,10,{})}
            if i in special:a,b,ret=special[i]
            if i==6:statuses[(1,'CC')]='excused'
            if i==7:statuses[(1,'CC')]='unexcused'
        if (i==9 and mod in ('M01','M02','M03')) or (i==10 and mod in ('M01','M02','M03','M04')) or (i==13 and mod in ('M21','M22')) or (i==14 and mod in ('M21','M22','M23')):
            a=b=10;ret={1:8,2:8}
        if (i==11 and mod=='M01') or (i==15 and mod=='M21'):
            a=b=7;ret={1:6,2:6}
        # high other notes to demonstrate compensation independent of minimum/count
        if i in (9,10,11,13,14,15) and not ret:a=b=17
        return (a,b,statuses,ret)
    for st in rr['01_etudiants']:
        student,tr,lv=st[0],st[4],st[6]
        for mod,*_ in levels(tr,lv):
            a,b,statuses,ret=note_case(student,mod)
            meta=[];norm={};out=[]
            for e,n,w in [(1,a,50 if mod=='M01' else 60),(2,b,50 if mod=='M01' else 40)]:
                el=f'{mod}-E{e}'; ats=[]
                for short,aw in [('CC',40),('EX',60)]:
                    ac=f'{el}-{short}';status=statuses.get((e,short),'present');value=n if status=='present' else None
                    ats.append((ac,aw));norm[ac]=(status,value)
                    out.append([student,YEAR,mod,el,ac,'normal',status,value,None])
                meta.append({'id':el,'weight':w,'assessments':ats})
            initial=V.calculate_module(meta,norm)['normal']
            for r in out:r[-1]=initial
            rr['07_notes']+=out
            for e,n in ret.items():rr['07_notes'].append([student,YEAR,mod,f'{mod}-E{e}',None,'retake','scored',n,None])
    # Controlled noise: duplicates, spaces/case, missing optional phone, format issues, incorrect declared mean, invalid grade/references.
    rr['01_etudiants'][0][2]=' E001@EXAMPLE.COM '
    rr['01_etudiants'][1][3]=None
    rr['01_etudiants'].append(rr['01_etudiants'][0].copy())
    rr['02_professeurs'].append(rr['02_professeurs'][0].copy())
    rr['04_horaires'][0][4]=datetime.strptime(rr['04_horaires'][0][4],'%Y-%m-%d %H:%M').strftime('%d/%m/%Y %H:%M')
    rr['07_notes'][0][7]=str(rr['07_notes'][0][7])+',0'
    rr['07_notes'][1][-1]=0
    rr['07_notes'].append(rr['07_notes'][0].copy())
    r=rr['07_notes'][0].copy();r[0]='E999';rr['07_notes'].append(r)
    r=rr['07_notes'][2].copy();r[7]=28;rr['07_notes'].append(r)
    for k,rows in rr.items():
        w=Workbook();s=w.active;s.title='Données';s.append(headers[k])
        for row in rows:s.append(row)
        s.freeze_panes='A2';s.auto_filter.ref=s.dimensions
        for cell in s[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='25465F')
        for col in s.columns:s.column_dimensions[col[0].column_letter].width=min(45,max(14,max(len(str(c.value or '')) for c in col)+2))
        w.save(RAW/(k+'.xlsx'))
def clean():
    cleaned={};sources={};journal=[];counts=[];students={};teachers={};modules={};elements={};assessments={};track_names={};calendar=[];notes=[];note_meta={}
    def log(k,n,status,msg):journal.append([k,n,status,msg])
    def date(v):
        dt=None
        for fmt in ('%Y-%m-%d %H:%M','%d/%m/%Y %H:%M'):
            try:dt=datetime.strptime(str(v),fmt);break
            except ValueError:pass
        if dt is None and isinstance(v,datetime):dt=v
        if dt is None:raise ValueError('Date invalide')
        return dt.replace(tzinfo=ZoneInfo('Africa/Casablanca')).astimezone(ZoneInfo('UTC')).strftime('%Y-%m-%d %H:%M:%S')
    def number(v):
        v=float(str(v).replace(',','.'))
        if not math.isfinite(v):raise ValueError('Nombre non fini')
        return v
    def required(r,*keys):
        if any(r[k] is None or str(r[k]).strip()=='' for k in keys):raise ValueError('Champ obligatoire manquant')
    for k,h in headers.items():
        file=RAW/(k+'.xlsx')
        if not file.exists():raise SystemExit(f'Fichier manquant : {file}. Exécuter data.py generate pour le jeu de démonstration V2.')
        w=load_workbook(file,read_only=True,data_only=True);it=w.active.values
        if list(next(it,[]))!=h:raise SystemExit(f'En-têtes incompatibles : {file}. Ne pas réutiliser le format V1.')
        seen=set();out=[];total=0
        for n,row in enumerate(it,2):
            if not any(x is not None for x in row):continue
            total+=1;r=dict(zip(h,row));orig=r.copy()
            try:
                if k in ('01_etudiants','02_professeurs'):
                    required(r,'code','name','email');key=r['code']
                    r['email']=str(r['email']).strip().lower()
                    if '@' not in r['email']: raise ValueError('Email invalide')
                    if not r['phone']:log(k,n,'AVERTISSEMENT','Téléphone facultatif vide')
                    if k=='01_etudiants':
                        r['level']=str(r['level'])
                        if r['track'] not in TRACKS or r['year']!=YEAR or r['level'] not in ('1','2','3'):raise ValueError('Filière/année/niveau invalide')
                elif k=='03_modules_filieres':
                    required(r,*h);key=r['assessment'];r['semester']=str(r['semester'])
                    r['element_weight']=number(r['element_weight']);r['assessment_weight']=number(r['assessment_weight'])
                    if r['track'] not in TRACKS or r['teacher'] not in teachers or r['semester'] not in ('1','2','3','4','5','6') or r['kind'] not in ('control','exam','project','other') or min(r['element_weight'],r['assessment_weight'])<=0:raise ValueError('Référentiel/coefficient invalide')
                    m={x:r[x] for x in ('code','name','track','teacher','semester')};e={x:r[x] for x in ('element','element_name','element_weight','code')}
                    if (r['code'] in modules and modules[r['code']]!=m) or (r['element'] in elements and elements[r['element']]!=e) or (r['track'] in track_names and track_names[r['track']]!=r['track_name']):raise ValueError('Référentiel contradictoire')
                elif k in ('04_horaires','05_controles','06_examens'):
                    required(r,*h);key=r['code']
                    r['start']=date(r['start']);r['stop']=date(r['stop'])
                    if r['module'] not in modules or r['teacher'] not in teachers:raise ValueError('Référence inconnue')
                    if r['stop']<=r['start']:raise ValueError('Créneau invalide')
                    if k=='06_examens' and r['session'] not in ('normal','retake'):raise ValueError('Session inconnue')
                    if any(r['code']==x['code'] for x in calendar):raise ValueError('Code planning en double')
                    if any(r['start']<x['stop'] and r['stop']>x['start'] and (r['teacher']==x['teacher'] or r['room']==x['room'] or (modules[r['module']]['track']==modules[x['module']]['track'] and modules[r['module']]['semester']==modules[x['module']]['semester'])) for x in calendar):raise ValueError('Conflit planning')
                else:
                    required(r,'student','year','module','element','session','status')
                    st=students.get(r['student']);mo=modules.get(r['module']);el=elements.get(r['element'])
                    if not st or not mo or not el:raise ValueError('Référence inconnue')
                    sems={'1':('1','2'),'2':('3','4'),'3':('5',)}
                    if r['year']!=st['year'] or st['track']!=mo['track'] or mo['semester'] not in sems[st['level']] or el['code']!=r['module']:raise ValueError('Année, filière, semestre ou élément incompatible')
                    if r['session']=='normal':
                        ac=assessments.get(r['assessment'])
                        if not ac or ac['element']!=r['element']:raise ValueError('Évaluation inconnue/étrangère')
                        if r['status'] not in ('present','excused','unexcused','pending'):raise ValueError('Présence invalide')
                        if r['status']=='present':
                            r['note']=number(r['note'])
                            if not 0<=r['note']<=20:raise ValueError('Note hors plage')
                        elif r['status']=='unexcused':r['note']=0
                        else:r['note']=None
                        key=(r['student'],r['year'],r['assessment'],'normal')
                        if r['finale_normale_declaree'] is not None:
                            try:r['finale_normale_declaree']=number(r['finale_normale_declaree'])
                            except (ValueError,TypeError):r['finale_normale_declaree']=None
                    elif r['session']=='retake':
                        if r['assessment'] not in (None,''):raise ValueError('Rattrapage par élément, pas par évaluation')
                        if r['status'] not in ('scored','not_taken','pending'):raise ValueError('Statut rattrapage invalide')
                        if r['status']=='scored':
                            r['note']=number(r['note'])
                            if not 0<=r['note']<=20:raise ValueError('Note hors plage')
                        else:r['note']=None
                        r['finale_normale_declaree']=None
                        key=(r['student'],r['year'],r['element'],'retake')
                    else:raise ValueError('Session inconnue')
                if key in seen:raise ValueError('Doublon')
                seen.add(key);out.append(r)
                if k=='01_etudiants':students[key]=r
                elif k=='02_professeurs':teachers[key]=r
                elif k=='03_modules_filieres':
                    modules[r['code']]=m;elements[r['element']]=e;assessments[r['assessment']]=r;track_names[r['track']]=r['track_name']
                elif k in ('04_horaires','05_controles','06_examens'):calendar.append(r)
                else:note_meta[id(r)]=n
                if r!=orig:log(k,n,'CORRIGÉ','Normalisation : '+', '.join(x for x in h if r[x]!=orig[x]))
            except (ValueError,TypeError,KeyError) as e:log(k,n,'REJETÉ',str(e))
        cleaned[k]=out;counts.append([k,total,len(out),total-len(out)]);w.close()
    # Recalculate module results from cleaned normal/retake sheets; then reject ineligible retakes.
    grouped=defaultdict(list)
    for r in cleaned['07_notes']:grouped[(r['student'],r['module'])].append(r)
    summaries=[];rejected=set()
    allmeta=defaultdict(list)
    for el,e in elements.items():
        allmeta[e['code']].append({'id':el,'weight':e['element_weight'],'assessments':[(a['assessment'],a['assessment_weight']) for a in assessments.values() if a['element']==el]})
    for st in students.values():
        for mod in modules.values():
            if mod['track']!=st['track'] or mod['semester'] not in {'1':('1','2'),'2':('3','4'),'3':('5',)}[st['level']]:continue
            rows=grouped[(st['code'],mod['code'])]
            normal={r['assessment']:(r['status'],r['note']) for r in rows if r['session']=='normal'}
            initial=V.calculate_module(allmeta[mod['code']],normal)
            ret={}
            for r in rows:
                n=note_meta[id(r)]
                if r['session']=='normal':
                    if r['finale_normale_declaree']!=initial['normal']:
                        log('07_notes',n,'CORRIGÉ','Moyenne normale recalculée depuis les évaluations')
                        r['finale_normale_declaree']=initial['normal']
                else:
                    if not initial['eligible'] or r['element'] not in initial['eligible_elements'] or (r['status']=='not_taken' and initial['elements_normal'].get(r['element']) is None):
                        log('07_notes',n,'REJETÉ','Rattrapage non autorisé ou élément non éligible');rejected.add(id(r))
                    else:ret[r['element']]=(r['status'],r['note'])
            s=V.calculate_module(allmeta[mod['code']],normal,ret)
            summaries.append({'student':st['code'],'module':mod['code'],'semester':mod['semester'],'normal':s['normal'],'recalculated':s['recalculated'],'final':s['final'],'status':s['status'],'eligible':s['eligible']})
    cleaned['07_notes']=[r for r in cleaned['07_notes'] if id(r) not in rejected]
    counts[-1][2]=len(cleaned['07_notes']);counts[-1][3]=counts[-1][1]-counts[-1][2]
    periods=[]
    for st in students.values():
        gs={r['module']:(r['status'],r['final']) for r in summaries if r['student']==st['code']}
        expected=list(gs);expected_sem={'1':('1','2'),'2':('3','4'),'3':('5',)}[st['level']]
        present_sem={modules[m]['semester'] for m in gs};expected += [f'MISSING-S{x}' for x in expected_sem if x not in present_sem]
        d=V.period_result(expected,gs,st['level']);periods.append({'student':st['code'],'level':st['level'],**d})
    def writecsv(name,head,rs):
        with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(head);w.writerows(rs)
    for k,rows in cleaned.items():
        writecsv(k+'.csv',headers[k],([r[c] for c in headers[k]] for r in rows))
    writecsv('journal.csv',['fichier','ligne_excel','statut','motif'],journal)
    writecsv('bilan.csv',['fichier','brut','valide','rejeté'],counts)
    for name,rs in [('resultats_modules.csv',summaries),('resultats_periodes.csv',periods)]:
        if rs:writecsv(name,list(rs[0]),([r[k] for k in rs[0]] for r in rs))
    payload={'schema':2,'academic_year':{'code':YEAR,'name':'2026-2027 (démo)','date_start':'2026-09-01','date_end':'2027-07-31'},
             'tracks':track_names,'sources':cleaned,'expected':{'students':len(students),'teachers':len(teachers),'modules':len(modules),'elements':len(elements),'assessments':len(assessments),'sessions':len(calendar),'results':len(summaries)},'module_results':summaries,'period_results':periods}
    (OUT/'data.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    for x in counts:print(*x)
    print('Objets attendus :',payload['expected'])
    print('Bilan écrit dans',OUT)
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='generate':generate()
    clean()
