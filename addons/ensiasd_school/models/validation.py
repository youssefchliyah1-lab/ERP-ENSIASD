"""Independent business rules: no Odoo imports. All notes /20, positive coefficients.
Assumptions documented in README_V2. No hidden or fabricated results.
"""
from decimal import Decimal, ROUND_HALF_UP

def round2(value):
    return float(Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

def weighted(pairs):
    pairs = [(Decimal(str(v)), Decimal(str(w))) for v,w in pairs]
    if not pairs or any(w <= 0 or not 0 <= v <= 20 for v,w in pairs):
        raise ValueError('Notes ou coefficients invalides')
    return round2(sum(v*w for v,w in pairs)/sum(w for v,w in pairs))

def module_valid(note, elements):
    return note is not None and bool(elements) and note >= 12 and all(v is not None and v >= 6 for v in elements)

def retained(initial, recalculated):
    if recalculated is None:
        return None
    if initial is None:
        # Justified absence: no initial average available; prototype assumption.
        return min(12, recalculated)
    return initial if initial >= 12 else min(12, max(initial, recalculated))

def calculate_module(elements, normal, retakes=None):
    """elements: [{'id':..., 'weight':..., 'assessments':[(id,weight), ...]}].
    normal: assessment -> (status,score); retakes: element -> (status,score).
    A missing score is never interpreted as zero except an unjustified absence.
    """
    retakes = retakes or {}
    pending = not elements
    blocked = False
    normals = {}
    for e in elements:
        pairs = []
        unknown = False
        if not e['assessments']:
            pending = True
            unknown = True
        for a,w in e['assessments']:
            status,value = normal.get(a, ('pending',None))
            if status == 'unexcused':
                value = 0
                blocked = True
            elif status == 'excused':
                unknown = True
                continue
            elif status != 'present' or value is None:
                pending = True
                unknown = True
                continue
            pairs.append((value,w))
        normals[e['id']] = None if unknown else weighted(pairs)
    initial = weighted([(normals[e['id']],e['weight']) for e in elements]) if elements and all(v is not None for v in normals.values()) else None
    valid_initial = module_valid(initial,list(normals.values()))
    result = {'normal':initial,'elements_normal':normals,'elements_effective':dict(normals),
              'recalculated':None,'final':initial,'eligible':False,'eligible_elements':[],
              'status':'pending', 'blocked_absence':blocked}
    if pending:
        return result
    if valid_initial:
        result.update(status='validated')
        return result
    if blocked:
        result.update(status='failed' if initial is not None else 'review')
        return result
    eligible = [e['id'] for e in elements if normals[e['id']] is None or normals[e['id']] < 12]
    result.update(eligible=True, eligible_elements=eligible, status='retake_pending')
    effective = dict(normals)
    for e in eligible:
        status,value = retakes.get(e,('pending',None))
        if status == 'scored' and value is not None:
            effective[e]=value
        elif status == 'not_taken' and normals[e] is not None:
            effective[e]=normals[e]
        else:
            return result
    recalculated=weighted([(effective[e['id']],e['weight']) for e in elements])
    final=retained(initial,recalculated)
    result.update(elements_effective=effective,recalculated=recalculated,final=final,
                  status='validated' if module_valid(final,list(effective.values())) else 'failed')
    return result

def period_result(expected_ids, grades, level):
    """grades module -> (status, final). S1/2 and S3/4: max 3; S5: max 2."""
    expected=list(dict.fromkeys(expected_ids))
    records=[grades.get(i,('pending',None)) for i in expected]
    complete=bool(expected) and all(s in ('validated','failed') and v is not None for s,v in records)
    result={'expected':len(expected),'completed':sum(s in ('validated','failed') and v is not None for s,v in records),
            'average':None,'failed':None,'minimum':None,'decision':'pending'}
    if not complete: return result
    notes=[v for s,v in records]
    avg=round2(sum(map(lambda x:Decimal(str(x)),notes))/len(notes))
    failed=sum(s=='failed' for s,v in records)
    minimum=min(notes)
    result.update(average=avg,failed=failed,minimum=minimum,
                  decision='validated' if avg>=12 and failed<=(2 if str(level)=='3' else 3) and minimum>=8 else 'failed')
    return result
