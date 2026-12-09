from rest_framework import viewsets, permissions, status
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from django_filters import FilterSet, CharFilter
from api.pagination import CustomPagination
from api.views.confirm_delete import CustomDeleteMixin


class AdvancedConditionalFieldsViewMixin(viewsets.ModelViewSet):
    """
    Advanced mixin that supports multiple permission levels
    """

    field_permissions = {
        'anonymous': [
            'status_register', 'comments', 'status_validation',
            'status_location'],
        'authenticated': [],  # Fields to exclude for authenticated users
        'staff': [],  # Fields to exclude for staff users
    }

    def get_excluded_fields(self):
        """
        Determine which fields to exclude based on user permissions
        """
        if self.request.user.is_staff:
            return self.field_permissions.get('staff', [])
        elif self.request.user.is_authenticated:
            return self.field_permissions.get('authenticated', [])
        else:
            return self.field_permissions.get('anonymous', [])

    def get_serializer(self, *args, **kwargs):
        serializer_class = self.get_serializer_class()
        excluded_fields = self.get_excluded_fields()
        # print("get_serializer, excluded_fields: ", excluded_fields)
        if excluded_fields:
            kwargs['exclude_fields'] = excluded_fields

        kwargs.setdefault('context', self.get_serializer_context())
        return serializer_class(*args, **kwargs)


class UnaccentSearchFilter(SearchFilter):

    def construct_search(self, field_name, queryset):
        from django.db.models.constants import LOOKUP_SEP
        if not field_name:
            return None
        lookup = self.lookup_prefixes.get(field_name[0])
        if lookup:
            field_name = field_name[1:]
            return LOOKUP_SEP.join([field_name, lookup])
        else:
            return LOOKUP_SEP.join([field_name, 'unaccent', 'icontains'])


class ClickHistoryMixin(viewsets.ModelViewSet):
    click_actions = []
    is_mention_child = False

    def save_click_action(
            self, request, instance, action_name="updated", force=False):

        from task.models import ClickHistory
        if self.is_mention_child and action_name == 'created':
            action_name = 'mention_child'
            force = True
        has_action = force or action_name in self.click_actions
        if has_action and request.user.is_authenticated:
            if self.is_mention_child:
                model_name = 'note'
                final_instance = instance.mention.note
            else:
                # model_name = self.queryset.model.__name__.lower()
                model_name = instance._meta.model_name
                final_instance = instance
            ClickHistory.objects.create(
                user=request.user,
                action=action_name,
                **{model_name: final_instance},
            )

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        self.save_click_action(request, instance, 'opened')
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        self.save_click_action(request, serializer.instance, 'created')
        return Response(
            serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        self.save_click_action(request, instance, 'updated')
        return super().update(request, *args, **kwargs)


class BaseViewSet(CustomDeleteMixin, viewsets.ModelViewSet):

    pagination_class = CustomPagination
    filter_backends = [SearchFilter, DjangoFilterBackend, OrderingFilter]
    search_fields = ['name']
    ordering_fields = ['name']


class OrderingAutoFilter(OrderingFilter):

    def get_valid_fields(self, queryset, view, context={}):
        from work_flux.models import StatusControl
        valid_fields = getattr(view, 'ordering_fields', self.ordering_fields)

        if valid_fields is None:
            return super().get_valid_fields(queryset, view, context)

        final_valid_fields = super().get_valid_fields(queryset, view, context)

        if '__auto__' in valid_fields:
            all_fields = queryset.model._meta.fields
            for field in all_fields:
                if field.many_to_one:
                    if issubclass(field.related_model, StatusControl):
                        field_str = f'{field.name}__order'
                        final_valid_fields.append((field_str, field_str))
                elif field.primary_key:
                    final_valid_fields.append((field.name, field.name))
                elif field.name in ['name', 'title', 'order']:
                    final_valid_fields.append((field.name, field.name))
        return final_valid_fields


class BaseGenericViewSet(BaseViewSet):
    filterset_fields = []
    ordering_fields = ['__auto__']
    filter_backends = [
        UnaccentSearchFilter, DjangoFilterBackend, OrderingAutoFilter]


class BaseStatusViewSet(BaseGenericViewSet):
    filterset_fields = ['status_validation']


class MassiveEdit(viewsets.ModelViewSet):

    # Status que cierra la edición del registro, si el modelo tiene uno.
    # El lote no llama a get_object(), así que has_object_permission no
    # corre y el candado hay que aplicarlo al queryset (task-99).
    lock_status_field = None

    def editable_ids(self, request, elements_ids) -> list:
        """Los ids del lote que este usuario podría editar uno por uno.

        Los que no pasan se omiten en silencio: la respuesta trae lo
        que sí cambió y no se distingue de un lote completo.
        """
        elements = self.get_queryset().filter(id__in=elements_ids)
        is_admin = getattr(request.user, "is_admin", False)
        if self.lock_status_field and not is_admin:
            elements = elements.exclude(
                **{f"{self.lock_status_field}__open_editor": False})
        return list(elements.values_list("id", flat=True))

    def after_massive_update(self, ids: list, update_data: dict) -> None:
        """Gancho para lo que `.update()` se salta al no llamar save()."""
        return None

    def apply_massive(self, request):
        elements_ids = request.data.pop('elems_ids')
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        model = self.get_queryset().model
        m2m_names = {f.name for f in model._meta.many_to_many}
        update_data = {}
        m2m_data = {}
        for field in data:
            if field in m2m_names:
                m2m_data[field] = data[field]
            else:
                update_data[field] = data[field]

        # Se congelan los ids: si el lote mueve el status, volver a
        # evaluar el queryset filtrado dejaría fuera lo recién guardado.
        ids = self.editable_ids(request, elements_ids)
        with transaction.atomic():
            if update_data:
                self.get_queryset().filter(id__in=ids).update(**update_data)
            # `.update()` rechaza los M2M: se reemplazan registro por
            # registro, igual que un FK queda con el valor elegido.
            for element in model.objects.filter(id__in=ids):
                for field, values in m2m_data.items():
                    getattr(element, field).set(values)
        self.after_massive_update(ids, {**update_data, **m2m_data})

        elements = self.get_queryset().filter(id__in=ids)
        list_serializer = self.get_serializer(elements, many=True)
        return Response(list_serializer.data)

    @action(detail=False, methods=['post'])
    def massive_edit(self, request):
        return self.apply_massive(request)

    @action(detail=True, methods=['patch'])
    def massive_patch(self, request, pk=None):
        return self.apply_massive(request)


class OnlyByFilterMixin(FilterSet):

    only_by = CharFilter(method='filter_only_by')
    only_options = ["project", "event", "impact"]

    def filter_only_by(self, queryset, name, value):
        if value not in self.only_options:
            return queryset

        filter_kwargs = {f"{value}__isnull": False}
        return queryset.filter(**filter_kwargs)


# class UnaccentMixin(viewsets.GenericViewSet):
#
#     search_fields = ['name']
#
#     def filter_queryset(self, queryset):
#         from django.db.models import Q
#         queryset = super().filter_queryset(queryset)
#         search_query = self.request.query_params.get('q', '')
#         print('filter_queryset, search_query: ', search_query)
#         print('search_fields: ', self.search_fields)
#         if search_query:
#             filter_query = Q()
#             for field in self.search_fields:
#                 filter_query |= Q(**{f'{field}__unaccent__icontains': search_query})
#                 # filter_query |= Q(**{f'{field}__icontains': search_query})
#                 print('filter_query: ', filter_query)
#             queryset = queryset.filter(filter_query)
#
#         return queryset
