from django.shortcuts import get_object_or_404
from django.views.generic import DetailView, ListView

from accounts.mixins import ApprovedProviderRequiredMixin

from ..services.matching import matching_requests_for


class MatchingRequestsListView(ApprovedProviderRequiredMixin, ListView):
    template_name = "marketplace/matching_requests.html"
    context_object_name = "service_requests"
    paginate_by = 10

    def get_queryset(self):
        return matching_requests_for(self.request.user.provider_profile)


class MatchingRequestDetailView(ApprovedProviderRequiredMixin, DetailView):
    template_name = "marketplace/matching_request_detail.html"
    context_object_name = "service_request"

    def get_object(self, queryset=None):
        # fetching through the matching queryset means a non-matching request is a 404
        return get_object_or_404(
            matching_requests_for(self.request.user.provider_profile), pk=self.kwargs["pk"]
        )