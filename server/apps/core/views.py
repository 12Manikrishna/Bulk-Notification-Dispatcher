from rest_framework import status
from rest_framework.decorators import (
    api_view,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.pagination import StandardPagination
from apps.core.responses import success_response
from apps.core.selectors import (
    campaign_get,
    campaign_list,
)
from apps.core.serializer import (
    CampaignCreateSerializer,
    CampaignListQuerySerializer,
    CampaignReadSerializer,
    CampaignUpdateSerializer,
)
from apps.core.services import (
    create_campaign,
    delete_campaign,
    update_campaign,
)


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response(
        success_response(
            data={
                "status": "healthy",
                "service": "bulk-notification-dispatcher",
            }
        )
    )


class CampaignListCreateAPIView(APIView):
    """
    Create campaigns and return a paginated campaign list.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        query_serializer = CampaignListQuerySerializer(
            data=request.query_params
        )
        query_serializer.is_valid(raise_exception=True)

        queryset = campaign_list(
            status=query_serializer.validated_data.get("status"),
        )

        paginator = StandardPagination()
        page = paginator.paginate_queryset(
            queryset,
            request,
            view=self,
        )

        response_serializer = CampaignReadSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(
            response_serializer.data
        )

    def post(self, request):
        request_serializer = CampaignCreateSerializer(
            data=request.data
        )
        request_serializer.is_valid(raise_exception=True)

        campaign = create_campaign(
            validated_data=request_serializer.validated_data,
        )

        response_serializer = CampaignReadSerializer(
            campaign
        )

        return Response(
            success_response(
                data=response_serializer.data,
            ),
            status=status.HTTP_201_CREATED,
        )


class CampaignDetailAPIView(APIView):
    """
    Retrieve, update, or delete one campaign.
    """

    permission_classes = [AllowAny]

    def get(self, request, campaign_id):
        campaign = campaign_get(
            campaign_id=campaign_id,
        )

        response_serializer = CampaignReadSerializer(
            campaign
        )

        return Response(
            success_response(
                data=response_serializer.data,
            ),
            status=status.HTTP_200_OK,
        )

    def patch(self, request, campaign_id):
        campaign = campaign_get(
            campaign_id=campaign_id,
        )

        request_serializer = CampaignUpdateSerializer(
            instance=campaign,
            data=request.data,
            partial=True,
        )
        request_serializer.is_valid(raise_exception=True)

        updated_campaign = update_campaign(
            campaign_id=campaign_id,
            validated_data=request_serializer.validated_data,
        )

        response_serializer = CampaignReadSerializer(
            updated_campaign
        )

        return Response(
            success_response(
                data=response_serializer.data,
            ),
            status=status.HTTP_200_OK,
        )

    def delete(self, request, campaign_id):
        deleted_campaign_id = delete_campaign(
            campaign_id=campaign_id,
        )

        return Response(
            success_response(
                data={
                    "id": deleted_campaign_id,
                    "deleted": True,
                }
            ),
            status=status.HTTP_200_OK,
        )