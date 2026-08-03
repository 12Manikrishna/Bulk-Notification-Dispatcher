from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.responses import success_response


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