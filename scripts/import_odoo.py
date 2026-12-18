# Run via odoo shell. No manual commit before all checks.
# The V2 import is for a clean demonstration dataset, not a conversion of real V1 data.
import json
from pathlib import Path
D=json.loads(Path('/migration/v2/data.json').read_text(encoding='utf-8'))
if D.get('schema')!=2: raise RuntimeError('Fichier V2 attendu.')
S=D['sources'];Y=D['academic_year'];E=D['expected']
YMODEL=env['school.academic.year']
year=YMODEL.search([('code','=',Y['code'])],limit=1)
if not year:
    occupied={m:env['school.'+m].search_count([]) for m in ('track','teacher','student','module','session','grade','course','enrollment')}
    if any(occupied.values()):
        raise RuntimeError('Import démo refusé : données antérieures présentes '+str(occupied)+'. Aucune suppression. Utiliser une base de démonstration vide ou prévoir une migration métier.')
    year=YMODEL.create(Y)
else:
    print('Base V2 déjà initialisée : contrôle et réexécution sans duplication. Les notes existantes différentes ne seront pas écrasées.')
def put(model,search,vals):
    M=env[model]; rec=M.search(search,limit=1)
    if not rec:return M.create(vals)
    diff={}
    for k,v in vals.items():
        f=M._fields[k]; old=rec[k]
        if f.type=='many2one':old=old.id or False
        if f.type in ('date','datetime'):old=str(old) if old else False
        if f.type=='char' and old is False and v in (None,''):continue
        if old!=v:diff[k]=v
    if diff:rec.write(diff)
    return rec
def up(model,code,vals): return put(model,[('code','=',code)],dict(vals,code=code))
T={};P={};ST={};EN={};M={};EL={};AS={};G={}
for code,name in D['tracks'].items():T[code]=up('school.track',code,{'name':name})
for r in S['02_professeurs']:
    p=up('school.teacher',r['code'],{k:r[k] or False for k in ('name','email','phone')})
    if not p.employee_id:p.employee_id=env['hr.employee'].create({'name':r['name'],'work_email':r['email'],'work_phone':r['phone'] or False})
    P[r['code']]=p
for r in S['01_etudiants']:
    st=up('school.student',r['code'],dict({k:r[k] or False for k in ('name','email','phone')},track_id=T[r['track']].id))
    if not st.partner_id:st.partner_id=env['res.partner'].create({k:r[k] or False for k in ('name','email','phone')})
    ST[r['code']]=st
    vals={'student_id':st.id,'year_id':year.id,'level':r['level']}
    EN[r['code']]=put('school.enrollment',[('student_id','=',st.id),('year_id','=',year.id)],vals)
for r in S['03_modules_filieres']:
    if r['code'] not in M:M[r['code']]=up('school.module',r['code'],{'name':r['name'],'track_id':T[r['track']].id,'teacher_id':P[r['teacher']].id,'semester':r['semester']})
    if r['element'] not in EL:EL[r['element']]=up('school.element',r['element'],{'name':r['element_name'],'weight':r['element_weight'],'module_id':M[r['code']].id})
    AS[r['assessment']]=up('school.assessment',r['assessment'],{'name':r['assessment_name'],'element_id':EL[r['element']].id,'kind':r['kind'],'weight':r['assessment_weight']})
for key,kind in [('04_horaires','lesson'),('05_controles','control'),('06_examens','exam')]:
    for r in S[key]:
        actual='retake' if r.get('session')=='retake' else kind
        v={k:r[k] for k in ('name','start','stop','room')}
        ss=up('school.session',r['code'],dict(v,kind=actual,module_id=M[r['module']].id,teacher_id=P[r['teacher']].id,year_id=year.id))
        ss.action_calendar()
for r in D['module_results']:
    en=EN[r['student']];mod=M[r['module']]
    g=env['school.grade'].search([('enrollment_id','=',en.id),('module_id','=',mod.id)],limit=1)
    if not g:
        g=env['school.grade'].create({'enrollment_id':en.id,'student_id':ST[r['student']].id,'module_id':mod.id})
    G[(r['student'],r['module'])]=g
# Normal evaluations first. Never change a previously entered note on replay.
for r in S['07_notes']:
    if r['session']!='normal':continue
    g=G[(r['student'],r['module'])];a=AS[r['assessment']]
    vals={'grade_id':g.id,'assessment_id':a.id,'presence':r['status'],'score':r['note'] if r['status']=='present' else 0}
    ev=env['school.evaluation'].search([('grade_id','=',g.id),('assessment_id','=',a.id)],limit=1)
    if not ev:env['school.evaluation'].create(vals)
    elif ev.presence!=vals['presence'] or abs(ev.score-vals['score'])>1e-8:
        raise RuntimeError('Note déjà différente : '+r['student']+' '+r['assessment']+'. Import annulé pour protéger la saisie.')
# Prepare missing assessments as pending before creating any retake.
for g in G.values():
    if not g.retake_ids:g.action_prepare_evaluations()
# Create one session for each module with retake data; prepare only eligible elements.
for r in S['07_notes']:
    if r['session']!='retake':continue
    g=G[(r['student'],r['module'])]
    rt=g.retake_ids
    if not rt:
        rt=env['school.retake'].create({'grade_id':g.id})
        rt.action_prepare_lines()
    line=rt.line_ids.filtered(lambda x:x.element_id.id==EL[r['element']].id)
    if len(line)!=1:raise RuntimeError('Rattrapage non préparé : '+str(r))
    state=r['status'];score=r['note'] if state=='scored' else 0
    if line.state=='pending' and (line.state!=state or abs(line.score-score)>1e-8):
        line.write({'state':state,'score':score})
    elif line.state!=state or abs(line.score-score)>1e-8:
        raise RuntimeError('Rattrapage existant différent : '+str(r))
# Cross-check Odoo against the same raw cleaned data, never against hardcoded totals.
env.flush_all();env.invalidate_all()
def eq(a,b):return (a is None and b is None) or (a is not None and b is not None and abs(a-b)<0.00001)
for r in D['module_results']:
    g=G[(r['student'],r['module'])]
    if g.status!=r['status'] or not eq(g.normal if g.normal_known else None,r['normal']) or not eq(g.final if g.final_known else None,r['final']) or not eq(g.recalculated if g.note_retake else None,r['recalculated']):
        raise RuntimeError('Écart calcul module '+str(r))
for r in D['period_results']:
    en=EN[r['student']]
    if en.decision!=r['decision'] or en.completed!=r['completed'] or en.expected!=r['expected'] or (r['decision']!='pending' and (not eq(en.average,r['average']) or en.failed!=r['failed'] or not eq(en.minimum,r['minimum']))):
        raise RuntimeError('Écart décision '+str(r))
print('Contrôle des résultats et décisions : OK (aucun écart).')
for name in ('track','teacher','student','academic.year','enrollment','module','element','assessment','session','grade','evaluation','retake','retake.line'):
    print('school.'+name,env['school.'+name].search_count([]))
env.cr.commit()
print('IMPORT V2 VALIDÉ ET COMMIT EFFECTUÉ')
