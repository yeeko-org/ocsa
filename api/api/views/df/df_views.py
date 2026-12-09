
from api.views.common_views import (
    OnlyByFilterMixin, BaseStatusViewSet)
from api.views.df.serializers import (
    DisplacementListSerializer, DisplacementFullSerializer)

from df.models import Displacement


class DisplacementFilter(OnlyByFilterMixin):
    only_options = ["event", "impact"]

    class Meta:
        model = Displacement
        fields = ['only_by', 'dimension', 'population_size']


class DisplacementViewSet(BaseStatusViewSet):
    queryset = Displacement.objects.all()
    serializer_class = DisplacementFullSerializer
    filterset_class = DisplacementFilter
    search_fields = [
        'event__description', 'impact__description',
        'origin_state__name', 'origin_municipality__name',
        'destination_state__name', 'destination_municipality__name',
    ]

    def get_serializer_class(self):
        action_serializer = {
            'list': DisplacementListSerializer,
        }
        return action_serializer.get(self.action, self.serializer_class)
