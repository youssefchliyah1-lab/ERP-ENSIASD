{
    'name': 'ENSIASD - Scolarité et IA', 'version': '18.0.2.0.0',
    'category': 'Education', 'license': 'LGPL-3', 'application': True,
    'depends': ['base', 'contacts', 'hr', 'calendar'],
    'external_dependencies': {'python': ['pypdf', 'requests']},
    'data': ['security/groups.xml', 'security/ir.model.access.csv', 'security/rules.xml', 'views/views.xml', 'views/academic_views.xml', 'report/report.xml'],
    'installable': True,
}
