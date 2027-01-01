"""Browser acceptance retries actual page-load timeouts, retaining strict content checks."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'distro'))
import firefox_acceptance as firefox


class PageProbe:
    def __init__(self, failures=(), title='Example Domain'):
        self.failures = iter(failures)
        self.title = title
        self.navigations = 0
        self.timeouts = None

    def __call__(self, name, arguments=None):
        if name == 'WebDriver:SetTimeouts':
            self.timeouts = arguments
            return {}
        if name == 'WebDriver:Navigate':
            self.navigations += 1
            outcome = next(self.failures, None)
            if outcome:
                raise outcome
            return {}
        return {'value': {'WebDriver:GetCurrentURL': 'https://example.com/',
                          'WebDriver:GetTitle': self.title,
                          'WebDriver:GetPageSource': '<title>Example Domain</title>'}[name]}


class FirefoxAcceptance(unittest.TestCase):
    def test_transient_navigation_timeout_still_requires_verified_page(self):
        probe = PageProbe([firefox.FirefoxOperationError({'error': 'timeout'})])
        result = firefox.verified_page(probe)
        self.assertEqual(probe.navigations, 2)
        self.assertLess(probe.timeouts['pageLoad'], 60000)
        self.assertEqual(result['title'], 'Example Domain')
        self.assertEqual([a['status'] for a in result['navigation_attempts']], ['FAIL', 'PASS'])
        self.assertEqual(result['navigation_attempts'][0]['error'], 'timeout')

    def test_persistent_timeout_fails_after_two_attempts(self):
        probe = PageProbe([firefox.FirefoxOperationError({'error': 'timeout'}) for _ in range(3)])
        with self.assertRaisesRegex(RuntimeError, 'HTTPS navigation failed'):
            firefox.verified_page(probe)
        self.assertEqual(probe.navigations, 2)

    def test_tls_failure_is_not_retried(self):
        probe = PageProbe([firefox.FirefoxOperationError({'error': 'insecure certificate'})])
        with self.assertRaisesRegex(RuntimeError, 'insecure certificate'):
            firefox.verified_page(probe)
        self.assertEqual(probe.navigations, 1)

    def test_unexpected_content_is_never_accepted_or_retried(self):
        probe = PageProbe(title='Certificate error')
        with self.assertRaisesRegex(RuntimeError, 'unexpected content'):
            firefox.verified_page(probe)
        self.assertEqual(probe.navigations, 1)

    def test_socket_timeout_is_not_retried_on_desynchronized_connection(self):
        probe = PageProbe([TimeoutError('socket timed out')])
        with self.assertRaises(TimeoutError):
            firefox.verified_page(probe)
        self.assertEqual(probe.navigations, 1)


if __name__ == '__main__':
    unittest.main()
