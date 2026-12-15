from rest_framework import serializers

from impact.models import Impact
from project.models import (
    IS_ACTIVE_LOCKED_MSG, Project, Conflict, MegaprojectType)
from space_time.models import Location
from source.models import Mention
from api.views.common_serializers import ParticipantSerializer, EventSerializer
from api.views.common_serializers import (
    ConditionalFieldsMixin, ParentProjectMixin)


class ImpactSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Impact
        fields = '__all__'
        read_only_fields = ['mention']


class ImpactSerializer(serializers.ModelSerializer):

    class Meta:
        model = Impact
        fields = '__all__'


class MentionSerializer(serializers.ModelSerializer):
    impacts = ImpactSerializer(many=True)
    participants = ParticipantSerializer(many=True)
    events = EventSerializer(many=True)

    class Meta:
        model = Mention
        exclude = ['project']


class LocationBasicSerializer(serializers.ModelSerializer):

    class Meta:
        model = Location
        fields = ['id', 'state']


class ProjectMiniSerializer(serializers.ModelSerializer):

    class Meta:
        model = Project
        # status_log solo viaja en el detalle: aquí iría anidado en listas
        exclude = ['status_log']


class ConflictSimpleSerializer(serializers.ModelSerializer):

    class Meta:
        model = Conflict
        fields = '__all__'


class ProjectBasicSerializer(ParentProjectMixin, serializers.ModelSerializer):
    mentions = MentionSerializer(many=True, read_only=True)
    locations = LocationBasicSerializer(many=True, read_only=True)
    conflict_full = ConflictSimpleSerializer(read_only=True, source='conflict')
    children_projects = serializers.PrimaryKeyRelatedField(
        many=True, read_only=True)
    parent_project_full = ProjectMiniSerializer(
        read_only=True, source='parent_project')

    def validate_is_active(self, value: bool | None) -> bool | None:
        if self.instance and self.instance.clears_is_active(value):
            raise serializers.ValidationError(IS_ACTIVE_LOCKED_MSG)
        return value

    class Meta:
        model = Project
        # fields = "__all__"
        fields = [
            "id",
            "proyecto_id_ref",
            "name",
            "alternative_names",
            "description",
            "comments",
            "parent_project",
            # "other_parents",
            "conflict",
            "conflict_full",
            "megaproject_type",
            "is_grouper",
            "status_validation",
            "is_active",
            "status_updated_at",
            "status_location",
            "mentions",
            "locations",
            "children_projects",
            "parent_project_full"
        ]
        # status_location se deriva de las ubicaciones (adr-0027)
        read_only_fields = ["status_location"]


class ProjectMiniBasicSerializer(serializers.ModelSerializer):
    locations = LocationBasicSerializer(many=True, read_only=True)
    parent_project_full = ProjectMiniSerializer(
        read_only=True, source='parent_project')

    class Meta:
        model = Project
        # fields = "__all__"
        fields = [
            "id",
            "proyecto_id_ref",
            "name",
            "alternative_names",
            "description",
            "comments",
            "parent_project",
            # "other_parents",
            "conflict",
            "megaproject_type",
            "is_grouper",
            "status_validation",
            "is_active",
            "status_updated_at",
            "status_location",
            "locations",
            "parent_project_full"
        ]
        read_only_fields = ["status_location"]


class ExtractivismTypesSerializer(serializers.RelatedField):

    def to_representation(self, value):
        return ", ".join(value.extractivism_types.values_list('name', flat=True))


class MegaprojectTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MegaprojectType
        fields = "__all__"


class ConflictSerializer(ConflictSimpleSerializer):
    projects = ProjectMiniSerializer(many=True, read_only=True)


class ConflictFullSerializer(ConflictSimpleSerializer):
    projects = ProjectBasicSerializer(many=True, read_only=True)
    parent_project_full = ProjectMiniSerializer(
        read_only=True, source='parent_project')


class ProjectLocationVizSerializer(ConditionalFieldsMixin):
    # extractivism_types = ExtractivismTypesIdsSerializer(
    #     source='megaproject_type', read_only=True)

    # extractivism_types2 = serializers.SerializerMethodField()
    #
    # def get_extractivism_types2(self, obj):
    #     if obj.megaproject_type:
    #         return obj.megaproject_type.extractivism_types.values_list(
    #             'id', flat=True)
    #     return []

    class Meta:
        model = Project
        fields = [
            'id', 'name', 'alternative_names', 'description',
            'megaproject_type', 'is_grouper', 'parent_project', 'is_active'
        ]


class LocationVizSerializer(serializers.ModelSerializer):
    project = ProjectLocationVizSerializer(read_only=True)

    class Meta:
        model = Location
        fields = [
            'id', 'state', 'municipality', 'locality',
            'latitude', 'longitude', 'type_location', 'geojson',
            'project']

