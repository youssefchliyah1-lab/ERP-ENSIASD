"""Read-only acceptance report to run in odoo shell after V2 import.
Expected baseline is recalculated from migration/v2/data.json.
No create/write/commit; report any discrepancy (e.g. manual edits afterwards).
"""
import json
from pathlib import Path
from collections import Counter
D=json.loads(Path('/migration/v2/data.json').read_text(encoding='utf-8'))
year=env['school.academic.year'].search([('code','=',D['academic_year']['code'])],limit=1)
if not year:raise RuntimeError('Année démo non importée.')
enroll=env['school.enrollment'].search([('year_id','=',year.id)])
grades=env['school.grade'].search([('enrollment_id','in',enroll.ids)])
gm={(g.student_id.code,g.module_id.code):g for g in grades}
em={e.student_id.code:e for e in enroll}
diff=[]
def same(a,b):return a==b or (isinstance(a,(float,int)) and isinstance(b,(float,int)) and abs(a-b)<0.00001)
for r in D['module_results']:
    g=gm.get((r['student'],r['module']))
    if not g or g.status!=r['status'] or not same(g.final if g.final_known else None,r['final']):
        diff.append(('module',r))
for r in D['period_results']:
    e=em.get(r['student'])
    if not e or e.decision!=r['decision'] or e.expected!=r['expected'] or e.completed!=r['completed'] or not same(e.average if e.decision!='pending' else None,r['average']):
        diff.append(('periode',r))
print('Résultats modules :',dict(Counter(grades.mapped('status'))))
print('Décisions périodes :',dict(Counter(enroll.mapped('decision'))))
print('Étudiant | module | normale | recalculée | retenue | statut')
for code in ('E001','E002','E003','E004','E006','E007','E008'):
    g=gm.get((code,'M01'))
    if g:print(code,'M01',g.normal if g.normal_known else '—',g.recalculated if g.note_retake else '—',g.final if g.final_known else '—',g.status)
print('Étudiant | niveau | moyenne | non-validés | minimum | décision')
for code in ('E007','E008','E009','E010','E011','E013','E014','E015'):
    e=em.get(code)
    if e:print(code,e.level,e.average if e.decision!='pending' else '—',e.failed if e.decision!='pending' else '—',e.minimum if e.decision!='pending' else '—',e.decision)
if diff:raise RuntimeError('Écarts avec la référence (ou modifications manuelles) : '+str(diff[:6]))
print('RECETTE DE BASE : 270 résultats + 30 décisions comparés, aucun écart.' if len(grades)==270 and len(enroll)==30 else 'RECETTE DE BASE : aucun écart.')
