import ssl
import socket
import time
import requests
from datetime import datetime, timezone
from urllib.parse import urlparse
from django.core.mail import send_mail
from .models import PingLog

def get_ssl_expiry(url):
    hostname = urlparse(url).hostname
    if not hostname:
        return None
    context = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, 443), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                if not cert:
                    return None
                expiry_str = cert.get('notAfter')
                if not isinstance(expiry_str, str):
                    return None
                expiry_dt = datetime.strptime(expiry_str, '%b %d %H:%M:%S %Y %Z')
                return expiry_dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None

def ping_single_site(site):
    start_time = time.perf_counter()
    is_up = False
    status_code = None
    error_msg = ""

    try:
        response = requests.get(site.url, timeout=10)
        status_code = response.status_code
        is_up = 200 <= status_code < 400
    except requests.RequestException as e:
        error_msg = str(e)[:250]

    latency = round((time.perf_counter() - start_time) * 1000, 2)

    PingLog.objects.create(
        site=site,
        status_code=status_code,
        latency_ms=latency,
        is_up=is_up,
        error_message=error_msg
    )

    if site.url.startswith("https://"):
        expiry = get_ssl_expiry(site.url)
        if expiry:
            site.ssl_expiry_date = expiry
            site.save(update_fields=['ssl_expiry_date'])

    if not is_up and site.owner.email:
        send_mail(
            subject=f"ALERT: {site.name} is DOWN",
            message=f"{site.url} failed health check. Error: {error_msg or status_code}",
            from_email="monitor@localhost",
            recipient_list=[site.owner.email],
            fail_silently=True,
        )

    return is_up, latency
