from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password


class Customer(models.Model):
    full_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def verify_password(self, raw_password):
        return check_password(raw_password, self.password)

    def __str__(self):
        return self.email


class TargetSite(models.Model):
    owner = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='sites')
    name = models.CharField(max_length=100, help_text="e.g., My Portfolio")
    url = models.URLField(help_text="Include https://")
    is_active = models.BooleanField(default=True)
    ssl_expiry_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.url})"

    @property
    def ssl_days_remaining(self):
        if not self.ssl_expiry_date:
            return None
        return (self.ssl_expiry_date - timezone.now()).days



class PingLog(models.Model):
    site = models.ForeignKey(TargetSite, on_delete=models.CASCADE, related_name='logs')
    status_code = models.IntegerField(null=True, blank=True)
    latency_ms = models.FloatField(null=True, blank=True, help_text="Response time in milliseconds")
    is_up = models.BooleanField(default=False)
    error_message = models.CharField(max_length=255, blank=True)
    checked_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-checked_at']

    def __str__(self):
        status = "UP" if self.is_up else "DOWN"
        return f"{self.site.name} - {status} ({self.latency_ms}ms)"
