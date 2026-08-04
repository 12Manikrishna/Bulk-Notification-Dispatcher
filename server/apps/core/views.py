from rest_framework import status
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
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
    campaign_delivery_statistics,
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
    cancel_campaign_delivery,
    start_campaign_delivery,
)
from rest_framework.parsers import (
 FormParser,
 MultiPartParser,
)
from apps.core.serializer import (
 CampaignCreateSerializer,
 CampaignListQuerySerializer,
 CampaignReadSerializer,
 CampaignUpdateSerializer,
 RecipientImportListQuerySerializer,
 RecipientImportReadSerializer,
 RecipientImportUploadSerializer,
 RecipientListQuerySerializer,
 RecipientReadSerializer,
 RejectedRowListQuerySerializer,
 RejectedRowReadSerializer,
)
from apps.core.selectors import (
 campaign_get,
 campaign_list,
 recipient_import_get,
 recipient_import_list,
 recipient_list,
 rejected_row_list,
)
from apps.core.services import (
 create_campaign,
 create_recipient_import,
 delete_campaign,
 update_campaign,
)
from apps.core.serializer import (
 CampaignDeliveryStatisticsSerializer,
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
@ensure_csrf_cookie
def campaign_dashboard(request):
 """
 Render the browser dashboard.

 Campaign data is loaded through the REST API using JavaScript.
 This view does not contain campaign business logic.
 """

 return render(
 request,
 "core/dashboard.html",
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

class RecipientImportListCreateAPIView(APIView):
    """
    Upload recipient CSV files and list campaign imports.
    """

    permission_classes = [AllowAny]
    parser_classes = [
        MultiPartParser,
        FormParser,
    ]

    def get(self, request, campaign_id):
        campaign_get(campaign_id=campaign_id)

        query_serializer = (
            RecipientImportListQuerySerializer(
                data=request.query_params,
            )
        )
        query_serializer.is_valid(
            raise_exception=True,
        )

        queryset = recipient_import_list(
            campaign_id=campaign_id,
            status=(
                query_serializer
                .validated_data
                .get("status")
            ),
        )

        paginator = StandardPagination()
        page = paginator.paginate_queryset(
            queryset,
            request,
            view=self,
        )

        response_serializer = (
            RecipientImportReadSerializer(
                page,
                many=True,
            )
        )

        return paginator.get_paginated_response(
            response_serializer.data
        )

    def post(self, request, campaign_id):
        request_serializer = (
            RecipientImportUploadSerializer(
                data=request.data,
            )
        )
        request_serializer.is_valid(
            raise_exception=True,
        )

        recipient_import = create_recipient_import(
            campaign_id=campaign_id,
            uploaded_file=(
                request_serializer
                .validated_data["file"]
            ),
        )

        response_serializer = (
            RecipientImportReadSerializer(
                recipient_import,
            )
        )

        return Response(
            success_response(
                data=response_serializer.data,
            ),
            status=status.HTTP_202_ACCEPTED,
        )


class RecipientImportDetailAPIView(APIView):
    """Retrieve one recipient import operation."""

    permission_classes = [AllowAny]

    def get(
        self,
        request,
        campaign_id,
        import_id,
    ):
        campaign_get(campaign_id=campaign_id)

        recipient_import = recipient_import_get(
            campaign_id=campaign_id,
            import_id=import_id,
        )

        response_serializer = (
            RecipientImportReadSerializer(
                recipient_import,
            )
        )

        return Response(
            success_response(
                data=response_serializer.data,
            ),
            status=status.HTTP_200_OK,
        )


class RecipientListAPIView(APIView):
    """List accepted campaign recipients."""

    permission_classes = [AllowAny]

    def get(self, request, campaign_id):
        campaign_get(campaign_id=campaign_id)

        query_serializer = RecipientListQuerySerializer(
            data=request.query_params,
        )
        query_serializer.is_valid(
            raise_exception=True,
        )

        queryset = recipient_list(
            campaign_id=campaign_id,
            status=(
                query_serializer
                .validated_data
                .get("status")
            ),
            email=(
                query_serializer
                .validated_data
                .get("email")
            ),
        )

        paginator = StandardPagination()
        page = paginator.paginate_queryset(
            queryset,
            request,
            view=self,
        )

        response_serializer = RecipientReadSerializer(
            page,
            many=True,
        )

        return paginator.get_paginated_response(
            response_serializer.data
        )


class RejectedRowListAPIView(APIView):
    """List invalid CSV rows for one campaign."""

    permission_classes = [AllowAny]

    def get(self, request, campaign_id):
        campaign_get(campaign_id=campaign_id)

        query_serializer = (
            RejectedRowListQuerySerializer(
                data=request.query_params,
            )
        )
        query_serializer.is_valid(
            raise_exception=True,
        )

        import_id = (
            query_serializer
            .validated_data
            .get("import_id")
        )

        if import_id is not None:
            recipient_import_get(
                campaign_id=campaign_id,
                import_id=import_id,
            )

        queryset = rejected_row_list(
            campaign_id=campaign_id,
            import_id=import_id,
        )

        paginator = StandardPagination()
        page = paginator.paginate_queryset(
            queryset,
            request,
            view=self,
        )

        response_serializer = (
            RejectedRowReadSerializer(
                page,
                many=True,
            )
        )

        return paginator.get_paginated_response(
            response_serializer.data
        )

class CampaignSendAPIView(APIView):
    """Start asynchronous campaign delivery."""

    permission_classes = [AllowAny]

    def post(self, request, campaign_id):
        campaign = start_campaign_delivery(
            campaign_id=campaign_id,
        )

        response_serializer = CampaignReadSerializer(
            campaign,
        )

        return Response(
            success_response(
                data=response_serializer.data,
            ),
            status=status.HTTP_202_ACCEPTED,
        )


class CampaignCancelAPIView(APIView):
    """Cancel a campaign that is currently sending."""

    permission_classes = [AllowAny]

    def post(self, request, campaign_id):
        campaign = cancel_campaign_delivery(
            campaign_id=campaign_id,
        )

        response_serializer = CampaignReadSerializer(
            campaign,
        )

        return Response(
            success_response(
                data=response_serializer.data,
            ),
            status=status.HTTP_200_OK,
        )


class CampaignStatisticsAPIView(APIView):
    """Return current campaign delivery statistics."""

    permission_classes = [AllowAny]

    def get(self, request, campaign_id):
        statistics = campaign_delivery_statistics(
            campaign_id=campaign_id,
        )

        response_serializer = (
            CampaignDeliveryStatisticsSerializer(
                statistics,
            )
        )

        return Response(
            success_response(
                data=response_serializer.data,
            ),
            status=status.HTTP_200_OK,
        )