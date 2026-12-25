"""Do not turn an empty City response into disappearance events."""
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import refresh


def example(n=10):
    return BytesIO(''.join(
        f'<button class="accordion__trigger" id="b{i}" aria-controls="p{i}">Project {i}</button>'
        f'<div id="p{i}"><p>Current status: Open</p><p>Description: Homes</p></div>'
        for i in range(n)).encode())


class RetryTests(unittest.TestCase):
    def test_single_retry_validates_the_new_response(self):
        for first in (BytesIO(b'<html><p>Service temporarily offline</p></html>'),
                      HTTPError(refresh.CITY, 503, '', {}, None), URLError(TimeoutError())):
            with self.subTest(case=type(first).__name__), patch.object(refresh.time, 'sleep') as sleep, \
                    patch.object(refresh, 'urlopen', side_effect=[first, example()]) as read:
                rows=refresh.city()
                self.assertEqual(len(rows), 10)
                self.assertEqual(read.call_count, 2)
                self.assertTrue(all(call.args[0].full_url == refresh.CITY for call in read.call_args_list))
                sleep.assert_called_once_with(5)

    def test_no_retries_for_rate_limits_partial_records_or_markup_changes(self):
        deferred = BytesIO(b'')
        deferred.headers = {'Retry-After':'300'}
        for first in (deferred, HTTPError(refresh.CITY, 503, '', {'Retry-After':'300'}, None),
                      HTTPError(refresh.CITY, 429, '', {}, None), HTTPError(refresh.CITY, 403, '', {}, None),
                      example(9), BytesIO(b'<h3>DP 51-26</h3>'), BytesIO(b'<p>Access denied</p>')):
            with self.subTest(case=type(first).__name__), patch.object(refresh.time, 'sleep') as sleep, \
                    patch.object(refresh, 'urlopen', side_effect=[first]) as read:
                with self.assertRaises((HTTPError, ValueError)):
                    refresh.city()
                read.assert_called_once()
                sleep.assert_not_called()

    def test_repeated_empty_page_remains_a_failure(self):
        with patch.object(refresh.time, 'sleep') as sleep, \
                patch.object(refresh, 'urlopen', side_effect=[BytesIO(b''), BytesIO(b'')]) as read:
            with self.assertRaisesRegex(ValueError, 'City source unexpectedly small'):
                refresh.city()
            self.assertEqual(read.call_count, 2)
            sleep.assert_called_once_with(5)
