from django.contrib import admin
from .models import TargetSite, PingLog, Customer

@admin.register(TargetSite)
class TargetSiteAdmin(admin.ModelAdmin):
    list_display = ('name', 'url', 'owner', 'is_active', 'ssl_days_remaining')
    list_filter = ('is_active', 'owner')
    search_fields = ('name', 'url')

@admin.register(PingLog)
class PingLogAdmin(admin.ModelAdmin):
    list_display = ('site', 'is_up', 'status_code', 'latency_ms', 'checked_at',)
    list_filter = ('is_up', 'status_code', 'site')
    readonly_fields = ('checked_at',)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'is_active', 'password', 'created_at')
    search_fields = ('full_name', 'email')
    exclude = ('password',)