from io import StringIO
from types import SimpleNamespace
from unittest.mock import call, patch

from django.core.management.base import CommandError
from django.test import SimpleTestCase

from monitor.management.commands.check_sites import Command


def make_site(name, email, error_message='', status_code=None):
    log = SimpleNamespace(
        error_message=error_message,
        status_code=status_code,
    )
    return SimpleNamespace(
        name=name,
        url=f'https://{name.lower()}.example',
        owner=SimpleNamespace(email=email),
        logs=SimpleNamespace(first=lambda: log),
    )


class CheckSitesCommandTests(SimpleTestCase):
    @patch('monitor.management.commands.check_sites.send_site_down_alert')
    @patch('monitor.management.commands.check_sites.ping_single_site')
    @patch('monitor.management.commands.check_sites.TargetSite')
    def test_checks_sites_and_emails_owner_for_down_site(
        self,
        target_site_model,
        ping_single_site,
        send_site_down_alert,
    ):
        up_site = make_site('Healthy', 'healthy@example.com')
        down_site = make_site(
            'Unavailable',
            'owner@example.com',
            error_message='Connection timed out',
        )
        target_site_model.objects.filter.return_value.select_related.return_value = [
            up_site,
            down_site,
        ]
        ping_single_site.side_effect = [(True, 12.5), (False, 10000.0)]
        stdout = StringIO()

        Command(stdout=stdout, stderr=StringIO()).handle()

        self.assertEqual(
            ping_single_site.call_args_list,
            [call(up_site, send_alert=False), call(down_site, send_alert=False)],
        )
        send_site_down_alert.assert_called_once_with(
            down_site,
            'Connection timed out',
            fail_silently=False,
        )
        self.assertIn('2 checked, 1 up, 1 down', stdout.getvalue())

    @patch('monitor.management.commands.check_sites.send_site_down_alert')
    @patch('monitor.management.commands.check_sites.ping_single_site')
    @patch('monitor.management.commands.check_sites.TargetSite')
    def test_continues_checks_when_an_alert_email_fails(
        self,
        target_site_model,
        ping_single_site,
        send_site_down_alert,
    ):
        sites = [
            make_site('First', 'first@example.com', error_message='Timeout'),
            make_site('Second', 'second@example.com', status_code=503),
        ]
        target_site_model.objects.filter.return_value.select_related.return_value = sites
        ping_single_site.return_value = (False, 10000.0)
        send_site_down_alert.side_effect = [OSError('SMTP unavailable'), None]
        stdout = StringIO()

        with self.assertRaises(CommandError):
            Command(stdout=stdout, stderr=StringIO()).handle()

        self.assertEqual(ping_single_site.call_count, 2)
        self.assertEqual(send_site_down_alert.call_count, 2)
        self.assertIn('2 checked, 0 up, 2 down, 1 alert email(s) failed', stdout.getvalue())

    @patch('monitor.management.commands.check_sites.TargetSite')
    def test_reports_when_no_active_sites_exist(self, target_site_model):
        target_site_model.objects.filter.return_value.select_related.return_value = []
        stdout = StringIO()

        Command(stdout=stdout, stderr=StringIO()).handle()

        self.assertIn('No active websites to check.', stdout.getvalue())
