from django.conf import settings
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from apps.core.responses import success_response


class StandardPagination(PageNumberPagination):
    """
    Standard page-number pagination for API list endpoints.

    Clients may specify page_size, but it cannot exceed the configured
    API_MAX_PAGE_SIZE value.
    """

    page_size = settings.API_PAGE_SIZE
    page_size_query_param = "page_size"
    max_page_size = settings.API_MAX_PAGE_SIZE

    def get_paginated_response(self, data):
        return Response(
        success_response(
        data=data,
        meta={
        "count": self.page.paginator.count,
        "page": self.page.number,
        "page_size": self.page.paginator.per_page,
        "total_pages": self.page.paginator.num_pages,
        "next": self.get_next_link(),
        "previous": self.get_previous_link(),
        },
        )
        )