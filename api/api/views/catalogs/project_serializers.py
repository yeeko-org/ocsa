from rest_framework import serializers

from project.models import MegaprojectType, ExtractivismType

from api.views.project.list_serializers import ProjectBasicSerializer
from api.views.common_serializers import CommonCount


class MegaprojectTypeCountSerializer(CommonCount):

    class Meta:
        model = MegaprojectType
        fields = "__all__"


class MegaprojectTypeFullSerializer(serializers.ModelSerializer):
    projects = ProjectBasicSerializer(many=True)

    class Meta:
        model = MegaprojectType
        fields = "__all__"
