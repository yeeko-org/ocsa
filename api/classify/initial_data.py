from work_flux.models import StatusControl
from classify.models import (
    ParticipantType, Belong, SectorGroup, Sector, ParticipantGroup)


class InitParticipantGroups:

    def __init__(self):

        init_participant_groups = {
            "oppose": {
                "icon": "record_voice_over", "color": "lime", "order": 1,
                "name": "En contra"
            },
            "neutral": {
                "icon": "gavel", "color": "blue-grey", "order": 2,
                "name": "Neutral"
            },
            "support": {
                "icon": "thumb_up", "color": "teal", "order": 3,
                "name": "A favor"
            },
            "other": {
                "icon": "help", "color": "black", "order": 5,
                "name": "Otro"
            }
        }

        for position, data in init_participant_groups.items():
            ParticipantGroup.objects.get_or_create(
                short_name=position,
                name=data["name"],
                defaults={
                    "description": "",
                    "icon": data["icon"],
                    "order": data["order"],
                    "color": data["color"]
                }
            )


class InitParticipantTypes:
    def __init__(self):

        # Estos se generan al inicio, con los campos:
        # (name, position, order, status_validation)
        init_participant_types = [
            ('Financiador', 'support', 31, 'proposed'),
            ('Partidario', 'support', 32, 'yk_proposed'),
            ('Represor', 'support', 34, 'proposed'),
            ('Promotor', 'support', 36, 'proposed'),
            ('Mediador', 'neutral', 20, 'yk_proposed'),
            ('Analista', 'neutral', 25, 'yk_proposed'),
            ('Atención a reclamos', 'neutral', 22, 'yk_proposed'),
            # Los GruposApoyo que tengan "Opositor" u "Opositores" en tipo_grupo_apoyo
            # Acompañamiento-apoyo (representante) con los afectados u opositores
            ('Acompañante solidario', 'oppose', 3, 'yk_proposed'),
            ('Opositor', 'oppose', 1, 'original'),
            ('Otro', 'other', 51, 'proposed'),

            # RICK: Parece una categoría distinta:
            ('Ejecutor del Proyecto', 'support', 38, 'proposed'),
            # RICK: Parece que es lo mismo que el campo "is_affected"
            ('Beneficiario', 'support', 39, 'proposed'),
            # ("Por definir (de violencias)", 'oppose'),
        ]
        for data in init_participant_types:
            name, position, order, st_validation = data
            participant_group = ParticipantGroup.objects.get(
                short_name=position)
            pt, created = ParticipantType.objects.get_or_create(
                name=name, position=position)
            pt.order = order
            pt.participant_group = participant_group
            pt.status_validation_id = st_validation
            pt.save()


class TemporalParticipantTypes:
    def __init__(self):
        # estos se deben agregar también, pero con is_temporal = True
        # Los grupos Opositores y PoblacionesAfectadas deben ir directo en su grupo
        # Estado tiene su filtro específico y se agregan otros_opositores de Opositores
        temporal_participant_types = [
            ('Capital', 'support', 41, ''),
            # ('Opositores', 'oppose', 10),
            ('PoblacionesAfectadas', 'oppose', 11, ''),
            ('Estado', 'support', 42, ''),
            ("Responsable (de violencias)", 'other', 50, ''),
            # Estos se van a sacar de la tabla Opositores.otros_opositores, pero no
            # se le van a asignar todos los campos (solo su relación con nota y proyecto)
            ("otros_opositores", 'oppose', 12, ''),
        ]

        for data in temporal_participant_types:
            name, position, order, description = data
            participant_group = ParticipantGroup.objects.get(
                short_name=position)
            # comments = ("YEEKO: Es una categoría previa (v.1) pero"
            #             "deberíamos reclasificar estos actores")
            pt, _ = ParticipantType.objects.get_or_create(
                name=name,
                position=position,
                status_validation_id="need_reclassify",
                description=description,
                # comments=comments
            )
            pt.order = order
            pt.participant_group = participant_group
            pt.save()


init_sector_groups = [
    ('Individuos', False, None, 'face', 8, 'yk_proposed'),
    ('Empresas privadas', True, 'private', 'business', 1, 'yk_proposed'),
    ('Empresas estatales', True, 'public', 'assured_workload', 2, 'yk_proposed'),
    ('Estado', True, 'public', 'account_balance', 3, 'yk_proposed'),
    ('Sociedad Civil', True, None, 'groups', 4, 'proposed'),
    ('Organizaciones Internacionales', True, None, 'public', 6, 'proposed'),
    ('Grupos no organizados', True, None, 'groups', 7, 'proposed'),
    ('Universidades', True, None, 'school', 5, 'proposed'),
    ('Grupos Delictivos', True, None, 'groups', 9, 'proposed'),
    ('Otros', None, None, 'groups_3', 15, 'yk_proposed'),
    # ('Contradictorio', True, 'conflict', 'report', 31),
    # ('Varios', True, None, 'report_problem', 26),
    ('Otros por identificar', None, None, 'report_problem', 36, 'need_reclassify'),
    # ('Individuos (Varios)', False, None, 'groups', 37),
]


class InitSectorGroups:

    def __init__(self):
        for data in init_sector_groups:
            name, is_collective, capital_type, icon, order, st_validation_id = data
            SectorGroup.objects.get_or_create(
                name=name,
                capital_type=capital_type,
                defaults={
                    'is_collective': is_collective,
                    'icon': icon,
                    'order': order,
                    'status_validation_id': st_validation_id
                }
            )


init_sectors = [
    ('Empresariado', 'Individuos', 'yk_proposed'),
    ('Empresa privada nacional', 'Empresas privadas', 'yk_proposed'),
    ('Empresa privada extranjera', 'Empresas privadas', 'yk_proposed'),
    ('Empresa privada', 'Empresas privadas', 'could_reclassify'),
    ('Empresa estatal', 'Empresas estatales', 'yk_proposed'),
    ('Poder Ejecutivo Federal', 'Estado', 'proposed'),
    ('Poder Ejecutivo Estatal', 'Estado', 'proposed'),
    ('Poder Ejecutivo Municipal', 'Estado', 'proposed'),
    ('Poder Judicial', 'Estado', 'proposed'),
    ('Poder Legislativo', 'Estado', 'proposed'),
    ('Institución del Estado', 'Estado', 'could_reclassify'),
    # ('Responsable No Estatal', 'Varios', 'could_reclassify'),
    ('Responsable No Estatal', 'Otros por identificar', 'could_reclassify'),
    ('Contradictorio', 'Otros por identificar', 'need_reclassify'),
    # ('Varios', 'Varios', 'need_reclassify'),
    ('No identificado', 'Otros por identificar', 'need_reclassify'),
    ('No identificado (individuos)', 'Otros por identificar', 'need_reclassify'),
]


class InitSector:
    def __init__(self):
        for data in init_sectors:
            name, sector_group_name, st_validation_id = data
            sector_group, _ = SectorGroup.objects.get_or_create(
                name=sector_group_name)

            if Sector.objects.filter(name=name).exists():
                continue

            if st_validation_id:
                try:
                    status_validation = StatusControl.objects.get(
                        name=st_validation_id)
                except StatusControl.DoesNotExist:
                    status_validation = StatusControl.objects.create(
                        name=st_validation_id,
                        group_id="validation",
                        public_name=st_validation_id
                    )
            else:
                status_validation = None

            Sector.objects.create(
                name=name,
                sector_group=sector_group,
                status_validation=status_validation
            )


class InitBelongs:
    def __init__(self):
        init_belongs = [
            ('is_worker', 'Trabajador', 'engineering'),
            ('is_affected', 'Afectado', 'affected'),
            ('is_habitant', 'Habitante', 'cottage'),
            ('is_indigena', 'Indígena', 'groups_2'),
            ('is_farmer', 'Campesino', 'agriculture'),
            ('is_urban', 'Urbano', 'location_city'),
            ('is_leader', 'Líder', 'admin_panel_settings'),
            ('is_women_special', 'Participación sobresaliente de mujeres', 'woman'),
            ('is_woman_organization', 'Organización de mujeres', 'diversity_1'),
            ('has_protection', 'Tiene Protección', 'security'),
        ]
        for short_name, value, icon in init_belongs:
            if Belong.objects.filter(short_name=short_name).exists():
                continue
            Belong.objects.get_or_create(
                short_name=short_name,
                name=value,
                icon=icon
            )
