from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import DEFERRED
from django.utils import timezone
# from space_time.models import Location
from core.storages import select_docs_storage
from work_flux.models import StatusControl, CommentsMixin
from profile_auth.models import User
from utils.mix_models import CatalogGroup, CatalogType
from utils.parent_chain import ancestor_ids
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from space_time.models import Location


class ExtractivismType(CatalogGroup):
    short_name = models.CharField(max_length=100, blank=True, null=True)
    ai_name = models.CharField(
        max_length=255, blank=True, null=True,
        help_text='Nombre para IA, si es diferente al nombre')
    icon_image = models.ImageField(
        upload_to='icons/', blank=True, null=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Tipo de Extractivismo'
        verbose_name_plural = 'Tipos de Extractivismo'


class MegaprojectType(CatalogType):
    extractivism_types = models.ManyToManyField(
        ExtractivismType, blank=True, related_name='megaproject_types')
    has_many_dct = models.BooleanField(
        default=False, verbose_name='Difiere en Tipo de Extractivismo')

    class Meta:
        ordering = ['order']
        verbose_name = 'Tipo de Megaproyecto'
        verbose_name_plural = 'Tipos de Megaproyecto'


class Conflict(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    status_validation = models.ForeignKey(
        StatusControl, on_delete=models.CASCADE, blank=True, null=True)
    comments = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Conflicto Socioambiental'
        verbose_name_plural = 'Conflictos Socioambientales'


IS_ACTIVE_LOCKED_MSG = (
    'El estatus del proyecto ya está definido: puede cambiar entre activo '
    'e inactivo, pero no volver a quedar sin estatus.')
PARENT_SELF_MSG = 'Un proyecto no puede agruparse en sí mismo.'


class Project(CommentsMixin):
    proyecto_id_ref = models.IntegerField(blank=True, null=True)
    legacy_id_mp = models.IntegerField(blank=True, null=True)
    name = models.CharField(
        max_length=255, verbose_name='Nombre común', blank=True, null=True)
    alternative_names = models.TextField(
        blank=True, null=True, verbose_name='Nombres alternativos')
    description = models.TextField(blank=True, null=True)
    parent_project = models.ForeignKey(
        'self', on_delete=models.CASCADE,
        verbose_name='Proyecto en el que se agrupa',
        blank=True, null=True, related_name='children_projects')
    others_parents = models.ManyToManyField(
        'self', blank=True,
        verbose_name='Otros proyectos en los que se agrupa',
        related_name='others_children_projects')
    conflict = models.ForeignKey(
        Conflict, on_delete=models.CASCADE, blank=True, null=True,
        related_name='projects')
    megaproject_type = models.ForeignKey(
        MegaprojectType, on_delete=models.CASCADE, blank=True, null=True,
        related_name='projects')
    is_grouper = models.BooleanField(default=False)
    # Nulo = nadie lo ha revisado todavía.
    is_active = models.BooleanField(
        blank=True, null=True, verbose_name='Está activo')
    status_updated_at = models.DateField(
        blank=True, null=True, editable=False,
        verbose_name='Última actualización del estatus')
    # Volcado único del estatus anterior a `is_active`, solo como referencia
    # para la primera revisión manual; nunca se le agrega nada.
    status_log = models.JSONField(
        default=dict, blank=True, editable=False,
        verbose_name='Estatus anteriores (referencia)')
    status_validation = models.ForeignKey(
        StatusControl, on_delete=models.CASCADE, blank=True, null=True,
        related_name='project_register')
    status_location = models.ForeignKey(
        StatusControl, on_delete=models.CASCADE, blank=True, null=True,
        related_name='project_location')
    editors = models.ManyToManyField(
        User, blank=True, related_name='projects')

    files: models.QuerySet["ProjectFile"]
    status_location_id: str | None
    locations: models.QuerySet["Location"]

    @classmethod
    def from_db(cls, db, field_names, values):
        instance = super().from_db(db, field_names, values)
        instance._loaded_is_active = instance.__dict__.get(
            'is_active', DEFERRED)
        return instance

    def loaded_is_active(self) -> bool | None:
        previous = getattr(self, '_loaded_is_active', None)
        if previous is DEFERRED:
            previous = Project.objects.filter(pk=self.pk)\
                .values_list('is_active', flat=True).first()
        return previous

    def clears_is_active(self, value: bool | None) -> bool:
        """Una vez revisado, el proyecto ya no vuelve a «sin estatus»: la
        UI no lo permite y el servidor lo rechaza por cualquier camino."""
        return value is None and self.loaded_is_active() is not None

    def parent_cycle_error(self, parent_id: int | None) -> str | None:
        """Mensaje para el editor si agrupar este proyecto en `parent_id`
        cerraría un ciclo; agrupar en varios niveles sí se permite."""
        if self.pk is None or parent_id is None:
            return None
        if parent_id == self.pk:
            return PARENT_SELF_MSG
        chain = ancestor_ids(Project, parent_id, 'parent_project')
        if self.pk not in chain:
            return None
        names = Project.objects.in_bulk(chain)
        parent, *via = [names[pk] for pk in chain[:chain.index(self.pk)]]
        msg = (f'«{self}» no puede agruparse en «{parent}», porque '
               f'«{parent}» ya está agrupado dentro de «{self}»')
        if via:
            msg += ' a través de ' + ', '.join(f'«{p}»' for p in via)
        return msg + '.'

    def clean(self):
        super().clean()
        if self.clears_is_active(self.is_active):
            raise ValidationError({'is_active': IS_ACTIVE_LOCKED_MSG})
        if error := self.parent_cycle_error(self.parent_project_id):
            raise ValidationError({'parent_project': error})

    def touch_status_date(self, update_fields=None):
        """La fecha del estatus la pone el servidor cuando cambia
        `is_active`; nadie la edita a mano. Un `.update()` (la edición
        masiva) se lo salta: por eso `is_active` no es editable en lote."""
        if update_fields is not None and 'is_active' not in update_fields:
            return update_fields
        if self.is_active == self.loaded_is_active():
            return update_fields
        self.status_updated_at = timezone.localdate()
        if update_fields is not None:
            update_fields = {*update_fields, 'status_updated_at'}
        return update_fields

    def save(self, *args, **kwargs):
        update_fields = self.touch_status_date(kwargs.get('update_fields'))
        if update_fields is not None:
            kwargs['update_fields'] = update_fields
        super().save(*args, **kwargs)
        self._loaded_is_active = self.is_active

    @property
    def first_location(self):
        if hasattr(self, 'ordered_locations'):
            return self.ordered_locations[0] if self.ordered_locations else None
        return self.locations.select_related('state', 'municipality', 'locality').order_by(
            '-status_location__priority').first()

    def __str__(self):
        return self.name or "Proyecto sin nombre"

    class Meta:
        verbose_name = 'Proyecto'
        verbose_name_plural = 'Proyectos'
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(parent_project=models.F('id')),
                name='project_not_own_parent'),
        ]


def upload_to_project_file(instance, filename):
    return f'project_file/{instance.project.pk}/{filename}'


class ProjectFile(models.Model):
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name='files')
    file = models.FileField(
        upload_to=upload_to_project_file, max_length=255,
        storage=select_docs_storage)
    old_ref = models.CharField(max_length=255, blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file.name if self.file else 'Archivo sin nombre'

    class Meta:
        verbose_name = 'Archivo de proyecto'
        verbose_name_plural = 'Archivos de proyecto'


# class ProjectLocation(models.Model):
#     project = models.ForeignKey(
#         Project, on_delete=models.CASCADE, related_name='locations')
#     location = models.ForeignKey(
#         Location, on_delete=models.CASCADE, related_name='projects')
#     # location = models.OneToOneField(
#     #     Location, on_delete=models.CASCADE, related_name='project_location')
#     status_location = models.ForeignKey(
#         StatusControl, on_delete=models.CASCADE, blank=True, null=True)
#
#     def __str__(self):
#         return f"{self.project} - {self.location}"
#
#     class Meta:
#         verbose_name = 'Ubicación de proyecto'
#         verbose_name_plural = 'Ubicaciones de proyectos'


# def identify_projects_with_many_project_locations():
#     from project.models import ProjectLocation
#     from django.db.models import Count
#
#     projects = ProjectLocation.objects.values('project').annotate(
#         count=Count('project')).filter(count__gt=1)
#     print(projects)
