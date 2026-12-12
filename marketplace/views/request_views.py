from django.contrib import messages
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView

from accounts.mixins import CustomerRequiredMixin

from ..forms.request_forms import ServiceRequestForm
from ..models import ServiceRequest
from ..services.offers import offers_for_request    

class RequestCreateView(CustomerRequiredMixin, CreateView):
    form_class = ServiceRequestForm
    template_name = "marketplace/request_form.html"
    success_url = reverse_lazy("my_requests")

    def form_valid(self, form):
        form.instance.customer = self.request.user  # always the logged-in customer
        with transaction.atomic():  # request and its images are saved together or not at all
            response = super().form_valid(form)
        messages.success(self.request, "Your request has been posted.")
        return response


class MyRequestsListView(CustomerRequiredMixin, ListView):
    template_name = "marketplace/my_requests.html"
    context_object_name = "service_requests"
    paginate_by = 10

    def get_queryset(self):
        return (
            ServiceRequest.objects.filter(customer=self.request.user)  # only my own
            .select_related("category")
            .annotate(offer_count=Count("offers"))
            .order_by("-id")
        )


class RequestDetailView(CustomerRequiredMixin, DetailView):
    template_name = "marketplace/request_detail.html"
    # NOT "request": that name already holds the HttpRequest inside templates
    context_object_name = "service_request"

    def get_object(self, queryset=None):
        # owner check: another customer's request is a 404, not a 403 (it must not even be confirmed to exist)
        return get_object_or_404(
            ServiceRequest.objects.select_related("category"),
            pk=self.kwargs["pk"], customer=self.request.user,
        )
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["offers"] = offers_for_request(self.object)
        return context