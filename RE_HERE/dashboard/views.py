from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .services import get_dashboard_context


@login_required
def dashboard(request):
    context = get_dashboard_context(request.user)

    return render(
        request,
        "dashboard/dashboard.html",
        context,
    )