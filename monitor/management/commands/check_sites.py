from smtplib import SMTPException

from django.core.management.base import BaseCommand, CommandError
from django.core.mail.message import BadHeaderError

from monitor.models import TargetSite
from monitor.utils import ping_single_site, send_site_down_alert


class Command(BaseCommand):
    help = 'Check all active websites and email their owners when a site is down.'

    def handle(self, *args, **options):
        sites = list(
            TargetSite.objects.filter(is_active=True).select_related('owner')
        )
        if not sites:
            self.stdout.write(self.style.WARNING('No active websites to check.'))
            return

        checked = 0
        up_count = 0
        down_count = 0
        failed_alerts = 0

        for site in sites:
            is_up, latency = ping_single_site(site, send_alert=False)
            checked += 1

            if is_up:
                up_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'UP: {site.name} ({site.url}) - {latency} ms'
                    )
                )
                continue

            down_count += 1
            latest_log = site.logs.first()
            error_detail = (
                latest_log.error_message
                or latest_log.status_code
                or 'No response'
            )
            self.stdout.write(
                self.style.ERROR(
                    f'DOWN: {site.name} ({site.url}) - {error_detail}'
                )
            )

            try:
                send_site_down_alert(
                    site,
                    error_detail,
                    fail_silently=False,
                )
            except (BadHeaderError, SMTPException, OSError) as exc:
                failed_alerts += 1
                self.stderr.write(
                    self.style.ERROR(
                        f'Could not email {site.owner.email} about '
                        f'{site.name}: {exc}'
                    )
                )
            else:
                if site.owner.email:
                    self.stdout.write(
                        f'Alert email sent to {site.owner.email}.'
                    )

        self.stdout.write(
            f'Finished: {checked} checked, {up_count} up, '
            f'{down_count} down, {failed_alerts} alert email(s) failed.'
        )
        if failed_alerts:
            raise CommandError(
                f'{failed_alerts} down-site alert email(s) could not be sent.'
            )
