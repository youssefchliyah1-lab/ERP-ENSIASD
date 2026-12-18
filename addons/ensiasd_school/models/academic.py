from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError, UserError
from .validation import calculate_module, period_result, round2

ADMIN='ensiasd_school.group_school_admin'
TEACHER='ensiasd_school.group_school_teacher'
STUDENT='ensiasd_school.group_school_student'
PERIOD_GROUPS=ADMIN+','+STUDENT
STATUS=[('pending','En attente'),('validated','Validé'),('failed','Non validé'),
        ('retake_pending','Rattrapage à traiter'),('review','À arbitrer'),('legacy','Ancienne note V1')]
PRESENCE=[('pending','Non saisi'),('present','Présent'),('excused','Absence justifiée'),('unexcused','Absence non justifiée')]
RETAKE_STATUS=[('pending','À saisir'),('scored','Note saisie'),('not_taken','Non repassé (note initiale conservée)')]
def is_admin(env):
    return env.su or env.user.has_group(ADMIN)
def check_teacher(env,module):
    if not is_admin(env) and (not env.user.has_group(TEACHER) or module.teacher_id.user_id != env.user):
        raise AccessError('Ce module ne vous est pas attribué.')
def semesters(level):
    return {'1':('1','2'), '2':('3','4'), '3':('5',)}.get(level,())

class AcademicYear(models.Model):
    _name='school.academic.year'
    _description='Année universitaire'
    name=fields.Char(required=True)
    code=fields.Char(required=True)
    date_start=fields.Date(required=True)
    date_end=fields.Date(required=True)
    enrollment_ids=fields.One2many('school.enrollment','year_id')
    _sql_constraints=[('code_unique','unique(code)','Année déjà existante.')]
    @api.constrains('date_start','date_end')
    def _check_dates(self):
        for r in self:
            if r.date_end<r.date_start: raise ValidationError('Dates de l’année incohérentes.')

class Enrollment(models.Model):
    _name='school.enrollment'
    _description='Inscription annuelle et décision'
    _rec_name='name'
    student_id=fields.Many2one('school.student',required=True,ondelete='restrict')
    year_id=fields.Many2one('school.academic.year',required=True,ondelete='restrict')
    level=fields.Selection([('1','1re année (S1/S2)'),('2','2e année (S3/S4)'),('3','3e année (S5 uniquement)')],required=True)
    track_id=fields.Many2one(related='student_id.track_id',store=True)
    name=fields.Char(compute='_compute_name',store=True)
    grade_ids=fields.One2many('school.grade','enrollment_id',string='Résultats par module')
    expected=fields.Integer(compute='_compute_result',groups=PERIOD_GROUPS,string='Modules attendus')
    completed=fields.Integer(compute='_compute_result',groups=PERIOD_GROUPS,string='Modules clôturés')
    average=fields.Float(compute='_compute_result',groups=PERIOD_GROUPS,string='Moyenne')
    failed=fields.Integer(compute='_compute_result',groups=PERIOD_GROUPS,string='Modules non validés')
    minimum=fields.Float(compute='_compute_result',groups=PERIOD_GROUPS,string='Note minimale')
    decision=fields.Selection([('pending','En attente'),('validated','Validé'),('failed','Non validé')],compute='_compute_result',groups=PERIOD_GROUPS,string='Décision')
    _sql_constraints=[('student_year_unique','unique(student_id,year_id)','Une inscription par étudiant et année.')]
    @api.depends('student_id.name','year_id.name','level')
    def _compute_name(self):
        for r in self:
            r.name='%s / %s / A%s'%(r.student_id.name or '',r.year_id.name or '',r.level or '')
    def _expected_modules(self):
        self.ensure_one()
        return self.track_id.module_ids.filtered(lambda m: m.semester in semesters(self.level))
    @api.depends('level','track_id.module_ids.semester','grade_ids.status','grade_ids.final','grade_ids.final_known')
    def _compute_result(self):
        for r in self:
            mods=r._expected_modules()
            # Avoid declaring completion if a semester is not represented at all.
            expected=mods.ids
            if set(mods.mapped('semester'))!=set(semesters(r.level)):
                expected += [-i for i in range(1,1+len(set(semesters(r.level))-set(mods.mapped('semester'))))]
            grades={g.module_id.id:(g.status,g.final if g.final_known else None) for g in r.grade_ids}
            out=period_result(expected,grades,r.level)
            r.expected=out['expected']; r.completed=out['completed']; r.average=out['average'] or 0
            r.failed=out['failed'] or 0; r.minimum=out['minimum'] or 0; r.decision=out['decision']
    def action_prepare_grades(self):
        self.ensure_one(); self.check_access('write')
        if not is_admin(self.env): raise AccessError('Réservé à la scolarité.')
        G=self.env['school.grade']
        for m in self._expected_modules():
            if not G.search_count([('enrollment_id','=',self.id),('module_id','=',m.id)]):
                g=G.create({'enrollment_id':self.id,'student_id':self.student_id.id,'module_id':m.id})
                g.action_prepare_evaluations()
    def write(self, vals):
        if {'student_id','year_id','level'} & vals.keys() and self.filtered('grade_ids'):
            raise ValidationError('Inscription déjà utilisée : ne pas modifier ses références.')
        return super().write(vals)
    def action_report(self):
        self.ensure_one(); self.check_access('read')
        if not (is_admin(self.env) or self.env.user.has_group(STUDENT)):
            raise AccessError('Relevé réservé à la scolarité et à l’étudiant concerné.')
        return self.env.ref('ensiasd_school.action_school_transcript').report_action(self)

class Element(models.Model):
    _name='school.element'
    _description='Élément de module'
    name=fields.Char(required=True)
    code=fields.Char(required=True)
    module_id=fields.Many2one('school.module',required=True,ondelete='restrict')
    weight=fields.Float(required=True,default=1,string='Coefficient')
    assessment_ids=fields.One2many('school.assessment','element_id',string='Évaluations configurées')
    _sql_constraints=[('code_unique','unique(code)','Code élément déjà utilisé.'),('weight_positive','check(weight > 0)','Coefficient strictement positif.')]
    def write(self, vals):
        for r in self:
            if r.module_id.grade_ids.filtered('enrollment_id') and (('weight' in vals and vals['weight']!=r.weight) or ('module_id' in vals and vals['module_id']!=r.module_id.id)):
                raise ValidationError('Structure/coefficients verrouillés après création des résultats.')
            if 'module_id' in vals and vals['module_id']!=r.module_id.id and self.env['school.module'].browse(vals['module_id']).grade_ids.filtered('enrollment_id'):
                raise ValidationError('Le module cible comporte déjà des résultats.')
        return super().write(vals)
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if self.env['school.module'].browse(vals.get('module_id')).grade_ids.filtered('enrollment_id'):
                raise ValidationError('Configurer tous les éléments avant création des résultats.')
        return super().create(vals)

class Assessment(models.Model):
    _name='school.assessment'
    _description='Configuration d’une évaluation'
    name=fields.Char(required=True)
    code=fields.Char(required=True)
    element_id=fields.Many2one('school.element',required=True,ondelete='restrict')
    module_id=fields.Many2one(related='element_id.module_id',store=True)
    kind=fields.Selection([('control','Contrôle'),('exam','Examen'),('project','Projet / exposé'),('other','Autre')],required=True)
    weight=fields.Float(required=True,default=1,string='Coefficient')
    _sql_constraints=[('code_unique','unique(code)','Code évaluation déjà utilisé.'),('weight_positive','check(weight > 0)','Coefficient strictement positif.')]
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if self.env['school.element'].browse(vals.get('element_id')).module_id.grade_ids.filtered('enrollment_id'):
                raise ValidationError('Configurer les évaluations avant création des résultats.')
        return super().create(vals)
    def write(self, vals):
        for r in self:
            if r.module_id.grade_ids.filtered('enrollment_id') and (('weight' in vals and vals['weight']!=r.weight) or ('element_id' in vals and vals['element_id']!=r.element_id.id)):
                raise ValidationError('Coefficient/élément verrouillé après création des résultats.')
        return super().write(vals)

class Grade(models.Model):
    _name='school.grade'
    _description='Résultat module'
    _rec_name='name'
    name=fields.Char(compute='_compute_name',store=True)
    student_id=fields.Many2one('school.student',required=True,ondelete='restrict')
    module_id=fields.Many2one('school.module',required=True,ondelete='restrict')
    enrollment_id=fields.Many2one('school.enrollment',ondelete='restrict',string='Inscription')
    year_id=fields.Many2one(related='enrollment_id.year_id',store=True)
    semester=fields.Selection(related='module_id.semester',store=True)
    # Preserved for legacy V1 rows; not used in V2 results.
    control=fields.Float(string='Contrôle V1 (historique)',readonly=True)
    exam=fields.Float(string='Examen V1 (historique)',readonly=True)
    evaluation_ids=fields.One2many('school.evaluation','grade_id',string='Notes normales')
    retake_ids=fields.One2many('school.retake','grade_id',string='Session de rattrapage')
    normal=fields.Float(compute='_compute_scores',string='Note1 (normale)')
    normal_known=fields.Boolean(compute='_compute_scores',string='Note1 disponible')
    recalculated=fields.Float(compute='_compute_scores',string='Note2 (recalculée)')
    final=fields.Float(compute='_compute_scores',string='Note retenue')
    final_known=fields.Boolean(compute='_compute_scores',string='Note retenue disponible')
    status=fields.Selection(STATUS,compute='_compute_scores',string='Statut')
    eligible=fields.Boolean(compute='_compute_scores',string='Éligible selon session normale')
    blocked_absence=fields.Boolean(compute='_compute_scores',string='Absence non justifiée')
    element_details=fields.Text(compute='_compute_scores',string='Notes par élément')
    note_retake=fields.Boolean(compute='_compute_scores',string='Rattrapage calculé')
    _sql_constraints=[('enrollment_module_unique','unique(enrollment_id,module_id)','Ce module existe déjà pour cette inscription.')]
    @api.depends('student_id.code','module_id.name','year_id.name')
    def _compute_name(self):
        for r in self:r.name='%s / %s / %s'%(r.student_id.code or '',r.module_id.name or '',r.year_id.name or 'V1')
    @api.model_create_multi
    def create(self, vals_list):
        for v in vals_list:
            if not v.get('enrollment_id'): raise ValidationError('L’inscription annuelle est obligatoire en V2.')
        rs=super().create(vals_list)
        return rs
    def write(self, vals):
        if {'student_id','module_id','enrollment_id'} & vals.keys() and self.filtered(lambda r:r.evaluation_ids or r.retake_ids):
            if any(any(k in vals and vals[k]!=r[k].id for k in ('student_id','module_id','enrollment_id')) for r in self):
                raise ValidationError('Impossible de déplacer un résultat comportant des évaluations.')
        return super().write(vals)
    @api.constrains('student_id','module_id','enrollment_id')
    def _check_grade(self):
        for r in self:
            if r.student_id.track_id != r.module_id.track_id: raise ValidationError('Étudiant et module de filières différentes.')
            if r.enrollment_id and (r.enrollment_id.student_id!=r.student_id or r.module_id.semester not in semesters(r.enrollment_id.level)):
                raise ValidationError('Inscription, étudiant ou semestre incompatible.')
    def _snapshot(self):
        self.ensure_one()
        elems=[{'id':e.id,'weight':e.weight,'assessments':[(a.id,a.weight) for a in e.assessment_ids]} for e in self.module_id.element_ids]
        ns={ev.assessment_id.id:(ev.presence,ev.score if ev.presence=='present' else None) for ev in self.evaluation_ids}
        rt={l.element_id.id:(l.state,l.score if l.state=='scored' else None) for l in self.retake_ids.line_ids}
        return calculate_module(elems,ns,rt)
    @api.depends('control','exam','enrollment_id','module_id.element_ids.weight','module_id.element_ids.assessment_ids.weight',
                 'evaluation_ids.assessment_id','evaluation_ids.presence','evaluation_ids.score','retake_ids.line_ids.state','retake_ids.line_ids.score','retake_ids.line_ids.element_id')
    def _compute_scores(self):
        for r in self:
            if not r.enrollment_id:
                n=round2(.4*r.control+.6*r.exam)
                r.normal=n;r.normal_known=True;r.final=n;r.final_known=True;r.recalculated=0;r.status='legacy';r.eligible=False;r.blocked_absence=False;r.element_details='Ancienne note V1 : non incluse dans la validation V2.';r.note_retake=False
                continue
            s=r._snapshot()
            r.normal=s['normal'] if s['normal'] is not None else 0;r.normal_known=s['normal'] is not None
            r.recalculated=s['recalculated'] if s['recalculated'] is not None else 0;r.note_retake=s['recalculated'] is not None
            r.final=s['final'] if s['final'] is not None else 0;r.final_known=s['final'] is not None
            r.status=s['status'];r.eligible=s['eligible'];r.blocked_absence=s['blocked_absence']
            r.element_details='\n'.join('%s : normal %s / retenu %s'%(e.name, s['elements_normal'].get(e.id) if s['elements_normal'].get(e.id) is not None else '—', s['elements_effective'].get(e.id) if s['elements_effective'].get(e.id) is not None else '—') for e in r.module_id.element_ids)
    def action_prepare_evaluations(self):
        self.ensure_one();self.check_access('read');check_teacher(self.env,self.module_id)
        if not self.enrollment_id: raise UserError('Ancienne note V1 : créer une inscription avant la reprise.')
        E=self.env['school.evaluation']
        for a in self.module_id.element_ids.assessment_ids:
            if not E.search_count([('grade_id','=',self.id),('assessment_id','=',a.id)]):
                E.create({'grade_id':self.id,'assessment_id':a.id,'presence':'pending'})
    def action_prepare_retake(self):
        self.ensure_one();self.check_access('read')
        if not is_admin(self.env): raise AccessError('Réservé à la scolarité.')
        if self.retake_ids:
            rt=self.retake_ids
        else:
            rt=self.env['school.retake'].create({'grade_id':self.id})
        rt.action_prepare_lines()
        return {'type':'ir.actions.act_window','res_model':'school.retake','res_id':rt.id,'view_mode':'form','target':'current'}

class Evaluation(models.Model):
    _name='school.evaluation'
    _description='Note individuelle en session normale'
    _rec_name='assessment_id'
    grade_id=fields.Many2one('school.grade',required=True,ondelete='cascade')
    assessment_id=fields.Many2one('school.assessment',required=True,ondelete='restrict')
    student_id=fields.Many2one(related='grade_id.student_id',store=True)
    module_id=fields.Many2one(related='grade_id.module_id',store=True)
    element_id=fields.Many2one(related='assessment_id.element_id',store=True)
    presence=fields.Selection(PRESENCE,required=True,default='pending',string='Présence')
    score=fields.Float(string='Note normale')
    absence_reason=fields.Char(string='Motif (sans données sensibles)',groups=ADMIN+','+TEACHER)
    _sql_constraints=[('grade_assessment_unique','unique(grade_id,assessment_id)','Évaluation déjà saisie.'),('score_range','check(score >= 0 and score <= 20)','La note doit être entre 0 et 20.')]
    @api.model_create_multi
    def create(self, vals_list):
        for v in vals_list:
            g=self.env['school.grade'].browse(v.get('grade_id'))
            check_teacher(self.env,g.module_id)
            if not g.enrollment_id or g.retake_ids: raise ValidationError('Dossier normal non modifiable après ouverture du rattrapage.')
            if v.get('presence')!='present': v['score']=0
            elif 'score' not in v: raise ValidationError('Renseigner la note.')
        return super().create(vals_list)
    def write(self, vals):
        for r in self:
            check_teacher(self.env,r.module_id)
            if r.grade_id.retake_ids: raise ValidationError('Session normale verrouillée après ouverture du rattrapage.')
            if any(k in vals and vals[k]!=r[k].id for k in ('grade_id','assessment_id')): raise ValidationError('Références non modifiables.')
        if 'presence' in vals and vals['presence']!='present': vals=dict(vals,score=0)
        return super().write(vals)
    def unlink(self):
        if self.filtered(lambda r:r.grade_id.retake_ids): raise ValidationError('Session normale verrouillée.')
        return super().unlink()
    @api.constrains('grade_id','assessment_id','presence','score')
    def _check_eval(self):
        for r in self:
            if r.assessment_id.module_id!=r.grade_id.module_id: raise ValidationError('Évaluation étrangère au module.')
            if not 0<=r.score<=20: raise ValidationError('Note hors [0,20].')
            if r.presence!='present' and r.score!=0: raise ValidationError('Une absence ou note non saisie ne peut pas porter de note positive.')

class Retake(models.Model):
    _name='school.retake'
    _description='Rattrapage unique par module et année'
    _rec_name='grade_id'
    grade_id=fields.Many2one('school.grade',required=True,ondelete='restrict')
    student_id=fields.Many2one(related='grade_id.student_id',store=True)
    module_id=fields.Many2one(related='grade_id.module_id',store=True)
    year_id=fields.Many2one(related='grade_id.year_id',store=True)
    line_ids=fields.One2many('school.retake.line','retake_id',string='Éléments à repasser')
    _sql_constraints=[('grade_unique','unique(grade_id)','Un seul rattrapage par module et inscription.')]
    @api.model_create_multi
    def create(self, vals_list):
        for v in vals_list:
            g=self.env['school.grade'].browse(v.get('grade_id'))
            if not is_admin(self.env) or not g.enrollment_id or not g._snapshot()['eligible']:
                raise ValidationError('Rattrapage non autorisé pour ce dossier.')
        return super().create(vals_list)
    def write(self, vals):
        if 'grade_id' in vals and any(r.grade_id.id!=vals['grade_id'] for r in self): raise ValidationError('Dossier de rattrapage non déplaçable.')
        return super().write(vals)
    def action_prepare_lines(self):
        self.ensure_one();self.check_access('write')
        ids=self.grade_id._snapshot()['eligible_elements']
        for eid in ids:
            if eid not in self.line_ids.mapped('element_id').ids:
                self.env['school.retake.line'].create({'retake_id':self.id,'element_id':eid})

class RetakeLine(models.Model):
    _name='school.retake.line'
    _description='Note de rattrapage par élément'
    _rec_name='element_id'
    retake_id=fields.Many2one('school.retake',required=True,ondelete='cascade')
    element_id=fields.Many2one('school.element',required=True,ondelete='restrict')
    score=fields.Float(string='Note rattrapage')
    state=fields.Selection(RETAKE_STATUS,required=True,default='pending',string='Statut')
    _sql_constraints=[('retake_element_unique','unique(retake_id,element_id)','Élément déjà enregistré.'),('score_range','check(score >= 0 and score <= 20)','Note hors [0,20].')]
    @api.model_create_multi
    def create(self, vals_list):
        if not is_admin(self.env): raise AccessError('Les lignes sont préparées par la scolarité.')
        return super().create(vals_list)
    def write(self, vals):
        for r in self:
            check_teacher(self.env,r.retake_id.module_id)
            if any(k in vals and vals[k]!=r[k].id for k in ('retake_id','element_id')): raise ValidationError('Références non modifiables.')
        if 'state' in vals and vals['state']!='scored': vals=dict(vals,score=0)
        return super().write(vals)
    @api.constrains('retake_id','element_id','state','score')
    def _check_line(self):
        for r in self:
            g=r.retake_id.grade_id
            s=g._snapshot()
            if r.element_id.id not in s['eligible_elements']: raise ValidationError('Cet élément ne doit pas être repassé.')
            if r.state=='not_taken' and s['elements_normal'].get(r.element_id.id) is None:
                raise ValidationError('Note normale absente : la scolarité doit saisir une décision/une note autorisée.')
            if r.state!='scored' and r.score!=0: raise ValidationError('Note uniquement si rattrapage saisi.')
