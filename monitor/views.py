from urllib import response

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q, Avg, Count
from .models import Customer, TargetSite
from .decorators import customer_login_required
from django.views.decorators.http import require_POST
from .utils import ping_single_site
from .jwt_utils import create_jwt_token
from django.conf import settings


def _set_auth_cookie(response, customer_id):
    token = create_jwt_token(customer_id)
    response.set_cookie(
        key='access_token',
        value=token,
        max_age=7 * 24 * 60 * 60,  # 7 days in seconds
        httponly=True,             # Blocks JavaScript (XSS) from reading the token
        samesite='Lax',            # Protects against CSRF while allowing normal navigation
        secure=not settings.DEBUG, # Uses HTTPS only in production
    )
    return response



def signup_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        # Preserve typed values if validation fails
        context = {'username': username, 'email': email}

        if not username or not email or not password or not password2:
            messages.error(request, 'All fields are required.', extra_tags='customer')
            return render(request, 'monitor/signup.html', context)

        if password != password2:
            messages.error(request, 'Passwords do not match.', extra_tags='customer')
            return render(request, 'monitor/signup.html', context)

        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters.', extra_tags='customer')
            return render(request, 'monitor/signup.html', context)

        if Customer.objects.filter(email=email).exists():
            messages.error(request, 'An account with this email already exists.', extra_tags='customer')
            return render(request, 'monitor/signup.html', context)

        # Maps form's `username` to Customer's `full_name` field
        customer = Customer(full_name=username, email=email)
        customer.set_password(password)
        customer.save()

        response = redirect('dashboard')
        return _set_auth_cookie(response, customer.id)

    return render(request, 'monitor/signup.html')


def login_view(request):
    if request.method == 'POST':
        # Works whether login.html input is named "email" or "username"
        identifier = (
            request.POST.get('email') or request.POST.get('username') or ''
        ).strip().lower()
        password = request.POST.get('password', '')

        customer = Customer.objects.filter(
            Q(email=identifier) | Q(full_name__iexact=identifier),
            is_active=True
        ).first()

        if customer and customer.verify_password(password):
            request.session.cycle_key()  # Rotate session ID on login
            response = redirect('dashboard')
            return _set_auth_cookie(response, customer.id)

        messages.error(request, 'Invalid credentials.', extra_tags='customer')

    return render(request, 'monitor/login.html')


def logout_view(request):
    response = redirect('login')
    if request.method == 'POST':
        response.delete_cookie('access_token')
    return response


@customer_login_required
def dashboard(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        url = request.POST.get('url', '').strip()

        if name and url:
            TargetSite.objects.create(
                owner=request.customer,
                name=name,
                url=url,
            )
            messages.success(request, f'{name} added successfully.', extra_tags='customer')
        else:
            messages.error(request, 'Both name and URL are required.', extra_tags='customer')

        return redirect('dashboard')

    # sites = TargetSite.objects.filter(owner=request.customer).prefetch_related('logs')
    
    # Single optimized query calculating avg latency and uptime stats per site
    sites = TargetSite.objects.filter(owner=request.customer).annotate(
        avg_latency=Avg('logs__latency_ms'),
        total_pings=Count('logs'),
        up_pings=Count('logs', filter=Q(logs__is_up=True))
    )
    
    # Calculate uptime % cleanly for template rendering
    for site in sites:
        site.uptime_pct = round((site.up_pings / site.total_pings) * 100, 1) if site.total_pings > 0 else 100.0
        site.latest_log = site.logs.first()

    return render(request, 'monitor/dashboard.html', {
        'customer': request.customer,
        'sites': sites,
    })

@customer_login_required
@require_POST
def ping_user_sites(request):
    sites = TargetSite.objects.filter(owner=request.customer, is_active=True)
    for site in sites:
        ping_single_site(site)
    messages.success(request, f"Checked {sites.count()} website(s) and updated dashboard!")
    return redirect('dashboard')

@customer_login_required
@require_POST
def ping_one_site(request, pk):
    site = get_object_or_404(TargetSite, pk=pk, owner=request.customer)
    is_up, latency = ping_single_site(site)
    status_text = f"UP ({latency}ms)" if is_up else "DOWN"
    messages.success(request, f"{site.name} checked: {status_text}")
    return redirect('dashboard')