"""Unit tests for vestaboard helpers.

Run with: python -m unittest test_vestaboard
"""
import json
import logging
import sys
import types
import unittest
from datetime import datetime
from unittest import mock

# Stub out config so vestaboard can be imported without a real config.py
_fake_config = types.ModuleType("config")
_fake_config.VESTABOARD_API_KEY = "test"
_fake_config.WEATHER_API_KEY = "test"
_fake_config.WEATHER_LAT = 0.0
_fake_config.WEATHER_LON = 0.0
_fake_config.COUNTER_START_DATE = "2025-01-01"
_fake_config.COUNTER_LABEL = "Test"
_fake_config.COUNTER_USE_MONTHS = True
sys.modules.setdefault("config", _fake_config)

import vestaboard  # noqa: E402


class TestParseTimeToSeconds(unittest.TestCase):
    def test_hms(self):
        self.assertEqual(vestaboard.parse_time_to_seconds("1:22:25"), 4945)

    def test_ms(self):
        self.assertEqual(vestaboard.parse_time_to_seconds("20:00"), 1200)

    def test_zero(self):
        self.assertEqual(vestaboard.parse_time_to_seconds("0:00:00"), 0)

    def test_malformed(self):
        self.assertEqual(vestaboard.parse_time_to_seconds("--"), 0)
        self.assertEqual(vestaboard.parse_time_to_seconds(""), 0)
        self.assertEqual(vestaboard.parse_time_to_seconds(None), 0)

    def test_invalid_component_count(self):
        self.assertEqual(vestaboard.parse_time_to_seconds("42"), 0)
        self.assertEqual(vestaboard.parse_time_to_seconds("1:02:03:04"), 0)


class TestWorkTimeLabel(unittest.TestCase):
    def test_dominant_checo(self):
        # 1:22:25 total, all Checo -> Checo
        total = vestaboard.parse_time_to_seconds("1:22:25")
        self.assertEqual(vestaboard.get_work_time_label(total, 0, total), "Checo")

    def test_dominant_tuni(self):
        self.assertEqual(vestaboard.get_work_time_label(3600, 3000, 600), "Tuni")

    def test_under_threshold(self):
        # 20 min all Checo -> still "Cats" (under 30 min)
        total = vestaboard.parse_time_to_seconds("0:20:00")
        self.assertEqual(vestaboard.get_work_time_label(total, 0, total), "Cats")

    def test_split_over_threshold(self):
        # Over 30 min but 50/50 -> "Cats"
        self.assertEqual(vestaboard.get_work_time_label(3600, 1800, 1800), "Cats")

    def test_zero(self):
        self.assertEqual(vestaboard.get_work_time_label(0, 0, 0), "Cats")

    def test_exactly_80_percent(self):
        # 80% share at the boundary should credit the cat
        self.assertEqual(vestaboard.get_work_time_label(3600, 2880, 720), "Tuni")

    def test_exactly_30_minutes_keeps_cats_label(self):
        self.assertEqual(vestaboard.get_work_time_label(1800, 1800, 0), "Cats")

    def test_checo_exactly_80_percent(self):
        self.assertEqual(vestaboard.get_work_time_label(3600, 720, 2880), "Checo")


class TestDaysSince(unittest.TestCase):
    def test_before_start_returns_zero(self):
        future = datetime.now().strftime("%Y-%m-%d").replace(
            datetime.now().strftime("%Y"), str(datetime.now().year + 1)
        )
        self.assertEqual(vestaboard.days_since(future, use_months=True), "0m 0d")

    def test_weeks_format(self):
        # A fixed past date in weeks format should be "Nw Md"
        result = vestaboard.days_since("2025-01-01", use_months=False)
        self.assertRegex(result, r"^\d+w \d+d$")

    def test_months_format(self):
        result = vestaboard.days_since("2025-01-01", use_months=True)
        self.assertRegex(result, r"^-?\d+m -?\d+d$")

    def test_invalid_format(self):
        self.assertEqual(vestaboard.days_since("not-a-date", use_months=True), "0m 0d")
        self.assertEqual(vestaboard.days_since("not-a-date", use_months=False), "0w 0d")

    def test_defaults_to_configured_months(self):
        with mock.patch.object(vestaboard, "COUNTER_USE_MONTHS", True), \
                mock.patch.object(vestaboard, "datetime", wraps=datetime) as mock_datetime:
            mock_datetime.now.return_value = datetime(2025, 2, 1)
            self.assertEqual(vestaboard.days_since("2025-01-01"), "1m 0d")

    def test_before_start_returns_zero_weeks(self):
        with mock.patch.object(vestaboard, "datetime", wraps=datetime) as mock_datetime:
            mock_datetime.now.return_value = datetime(2025, 1, 1)
            result = vestaboard.days_since("2025-01-02", use_months=False)
            self.assertEqual(result, "0w 0d")

    def test_months_across_year_boundary(self):
        with mock.patch.object(vestaboard, "datetime", wraps=datetime) as mock_datetime:
            mock_datetime.now.return_value = datetime(2025, 1, 1)
            result = vestaboard.days_since("2024-12-01", use_months=True)
            self.assertEqual(result, "1m 0d")

    def test_exactly_five_days_before_monthly_anniversary(self):
        with mock.patch.object(vestaboard, "datetime", wraps=datetime) as mock_datetime:
            mock_datetime.now.return_value = datetime(2025, 3, 10)
            result = vestaboard.days_since("2025-01-15", use_months=True)
            self.assertEqual(result, "2m -5d")

    def test_exactly_six_days_before_monthly_anniversary(self):
        with mock.patch.object(vestaboard, "datetime", wraps=datetime) as mock_datetime:
            mock_datetime.now.return_value = datetime(2025, 3, 10)
            self.assertEqual(vestaboard.days_since("2025-01-16", use_months=True), "1m 22d")

    def test_months_decrement_before_third_anniversary(self):
        with mock.patch.object(vestaboard, "datetime", wraps=datetime) as mock_datetime:
            mock_datetime.now.return_value = datetime(2025, 4, 10)
            self.assertEqual(vestaboard.days_since("2025-01-20", use_months=True), "2m 21d")

    def test_january_borrows_days_from_previous_december(self):
        with mock.patch("vestaboard.datetime", wraps=datetime) as mock_datetime:
            mock_datetime.now.return_value = datetime(2025, 1, 10)
            result = vestaboard.days_since("2024-11-20", use_months=True)
            self.assertEqual(result, "1m 21d")

    def test_exactly_seven_days_is_one_week(self):
        with mock.patch("vestaboard.datetime", wraps=datetime) as mock_datetime:
            mock_datetime.now.return_value = datetime(2025, 1, 8)
            result = vestaboard.days_since("2025-01-01", use_months=False)
            self.assertEqual(result, "1w 0d")

    def test_get_counter_uses_configured_start_date(self):
        with mock.patch.object(vestaboard, "days_since", return_value=42) as days_since:
            self.assertEqual(vestaboard.get_counter(), "Test: 42")
            days_since.assert_called_once_with("2025-01-01")


class TestRedactSecretsFilter(unittest.TestCase):
    def _redact(self, msg, args=None):
        record = logging.LogRecord("t", logging.ERROR, __file__, 0, msg, args, None)
        vestaboard.RedactSecretsFilter().filter(record)
        return record.getMessage()

    def test_masks_appid_in_url(self):
        msg = "Failed: /data/2.5/weather?lat=1&appid=abc123def&units=imperial"
        out = self._redact(msg)
        self.assertNotIn("abc123def", out)
        self.assertIn("appid=REDACTED&units=imperial", out)

    def test_masks_appid_in_args(self):
        out = self._redact("Failed: %s", ("url?appid=secret')",))
        self.assertNotIn("secret", out)

    def test_leaves_other_messages_alone(self):
        self.assertEqual(self._redact("all good"), "all good")

    def test_allows_redacted_record_through(self):
        record = logging.LogRecord("test", logging.INFO, "", 0, "appid=secret", (), None)
        self.assertTrue(vestaboard.RedactSecretsFilter().filter(record))


class TestGetWorkTime(unittest.TestCase):
    def _work_time_for(self, payload):
        response = mock.Mock()
        response.json.return_value = payload
        response.raise_for_status.return_value = None
        with mock.patch.object(vestaboard.requests, "get", return_value=response):
            return vestaboard.get_work_time()

    def test_body_as_json_string(self):
        body = json.dumps({"work_time": "1:05:00", "tuni_time": "1:05:00", "checo_time": "0:00:00"})
        self.assertEqual(self._work_time_for({"body": body}), "Tuni: 1:05")

    def test_body_as_object(self):
        body = {"work_time": "0:10:00"}
        self.assertEqual(self._work_time_for({"body": body}), "Cats: 0:10")

    def test_body_unexpected_type(self):
        self.assertEqual(self._work_time_for({"body": 42}), "Cats: Parse Error")

    def test_body_invalid_json(self):
        self.assertEqual(self._work_time_for({"body": "not json"}), "Cats: Parse Error")

    def test_requests_configured_endpoint_with_timeout(self):
        with mock.patch("vestaboard.requests.get") as mock_get:
            mock_get.return_value.json.return_value = {"body": {"work_time": "1:05"}}
            self.assertEqual(vestaboard.get_work_time(), "Cats: 1:05")
            mock_get.assert_called_once_with(vestaboard.ENDPOINT_URL, timeout=10)

    def test_missing_body_defaults_to_zero_work_time(self):
        with mock.patch("vestaboard.requests.get") as mock_get:
            mock_get.return_value.json.return_value = {}
            self.assertEqual(vestaboard.get_work_time(), "Cats: 00:00")

    def test_work_time_without_colon_defaults_to_zero(self):
        with mock.patch.object(vestaboard.requests, "get") as get:
            get.return_value.json.return_value = {"body": {"work_time": "invalid"}}
            with mock.patch.object(vestaboard, "parse_time_to_seconds", return_value=0):
                self.assertEqual(vestaboard.get_work_time(), "Cats: 00:00")

    def test_checo_credited_for_all_work_time(self):
        body = {"work_time": "1:05:00", "tuni_time": "0:00:00", "checo_time": "1:05:00"}
        with mock.patch.object(vestaboard.requests, "get") as mock_get:
            mock_get.return_value.json.return_value = {"body": body}
            self.assertEqual(vestaboard.get_work_time(), "Checo: 1:05")


class TestRunOnce(unittest.TestCase):
    def test_skips_display_during_quiet_hours(self):
        with mock.patch.object(vestaboard, "is_quiet_hours", return_value=True), \
                mock.patch.object(vestaboard, "display_message") as mock_display:
            self.assertIsNone(vestaboard.run_once())
            vestaboard.main(["--once"])
            mock_display.assert_not_called()

    def test_displays_message_outside_quiet_hours(self):
        with mock.patch.object(vestaboard, "is_quiet_hours", return_value=False), \
                mock.patch.object(vestaboard, "get_realtime_display", return_value="hello"), \
                mock.patch.object(vestaboard, "display_message", return_value=True) as mock_display:
            self.assertTrue(vestaboard.run_once())
            mock_display.assert_called_once_with("hello")

    def test_once_reports_failed_request_to_systemd(self):
        with mock.patch.object(vestaboard, "is_quiet_hours", return_value=False), \
                mock.patch.object(vestaboard, "get_realtime_display", return_value="hello"), \
                mock.patch.object(vestaboard.requests, "post") as post:
            post.return_value.raise_for_status.side_effect = vestaboard.requests.HTTPError("409")
            with self.assertRaises(SystemExit) as error:
                vestaboard.main(["--once"])
            self.assertEqual(error.exception.code, 1)

    def test_once_exits_normally_on_cloud_acceptance(self):
        with mock.patch.object(vestaboard, "is_quiet_hours", return_value=False), \
                mock.patch.object(vestaboard, "get_realtime_display", return_value="hello"), \
                mock.patch.object(vestaboard.requests, "post") as post:
            vestaboard.main(["--once"])
            post.return_value.raise_for_status.assert_called_once()

    def test_display_message_posts_json_text(self):
        with mock.patch.object(vestaboard.requests, "post") as post:
            self.assertTrue(vestaboard.display_message("hello"))
            post.assert_called_once_with(
                vestaboard.VESTABOARD_URL, data=json.dumps({"text": "hello"}),
                headers=vestaboard.HEADERS, timeout=10
            )

    def test_get_realtime_display_joins_lines_in_order(self):
        with mock.patch.object(vestaboard, "get_weather", return_value="Weather"), \
                mock.patch.object(vestaboard, "get_work_time", return_value="Work"), \
                mock.patch.object(vestaboard, "get_counter", return_value="Counter"):
            self.assertEqual(vestaboard.get_realtime_display(), "Weather\nWork\nCounter")

    def test_get_weather_temperature_failure_preserves_uv(self):
        uv_response = mock.Mock()
        uv_response.json.return_value = {"current": {"uv_index": 3.2}}
        with mock.patch("vestaboard.requests.get", side_effect=[TimeoutError(), uv_response]):
            self.assertEqual(vestaboard.get_weather(), "Temp: N/A\nUV: 3.2")

    def test_get_weather_uv_failure_preserves_temperature(self):
        current = mock.Mock()
        current.json.return_value = {"cod": 200, "main": {"temp": 72.5}}
        with mock.patch("vestaboard.requests.get", side_effect=[current, TimeoutError()]):
            self.assertEqual(vestaboard.get_weather(), "Temp: 72.5F\nUV: N/A")

    @mock.patch("vestaboard.requests.get")
    def test_get_weather_sends_configured_temperature_params(self, mock_get):
        mock_get.return_value.json.side_effect = [
            {"cod": 200, "main": {"temp": 72.34}},
            {"current": {"uv_index": 3.2}},
        ]
        self.assertEqual(vestaboard.get_weather(), "Temp: 72.3F\nUV: 3.2")
        self.assertEqual(
            mock_get.call_args_list[0],
            mock.call(
                vestaboard.WEATHER_CURRENT_URL,
                params={"lat": 0.0, "lon": 0.0, "appid": "test", "units": "imperial"},
                timeout=10,
            ),
        )

    def test_get_weather_sends_configured_uv_params(self):
        with mock.patch.multiple(vestaboard, WEATHER_LAT=10.5, WEATHER_LON=-20.25), \
                mock.patch.object(vestaboard.requests, "get") as get:
            get.return_value.json.side_effect = [
                {"cod": 200, "main": {"temp": 72.0}},
                {"current": {"uv_index": 3.76}},
            ]
            weather = vestaboard.get_weather()

        get.assert_any_call(
            vestaboard.WEATHER_UV_URL,
            params={"latitude": 10.5, "longitude": -20.25, "current": "uv_index"},
            timeout=10,
        )
        self.assertEqual(weather, "Temp: 72.0F\nUV: 3.8")

    def test_get_weather_missing_uv_current_without_error(self):
        with mock.patch('vestaboard.requests.get') as get, mock.patch('vestaboard.logger.error') as error:
            get.return_value.json.side_effect = [{'cod': 200, 'main': {'temp': 72.5}}, {}]
            self.assertEqual(vestaboard.get_weather(), 'Temp: 72.5F\nUV: N/A')
            error.assert_not_called()

    @mock.patch.object(vestaboard, "QUIET_HOURS_START", 22)
    @mock.patch.object(vestaboard, "QUIET_HOURS_END", 7)
    @mock.patch.object(vestaboard, "datetime")
    def test_quiet_hours_include_start_exclude_end(self, mock_datetime):
        mock_datetime.now.return_value = datetime(2025, 1, 1, 22)
        self.assertTrue(vestaboard.is_quiet_hours())
        mock_datetime.now.return_value = datetime(2025, 1, 2, 7)
        self.assertFalse(vestaboard.is_quiet_hours())

    def test_main_runs_update_until_interrupted(self):
        with mock.patch.object(vestaboard, "run_once", return_value=True) as run_once, \
                mock.patch.object(vestaboard.time, "sleep", side_effect=KeyboardInterrupt) as sleep:
            vestaboard.main([])
            run_once.assert_called_once_with()
            sleep.assert_called_once_with(vestaboard.UPDATE_INTERVAL)

    def test_main_uses_sleep_duration_when_update_skipped(self):
        with mock.patch.object(vestaboard, "SLEEP_DURATION", 300), \
                mock.patch.object(vestaboard, "UPDATE_INTERVAL", 30), \
                mock.patch.object(vestaboard, "run_once", side_effect=[None, True, False, KeyboardInterrupt]), \
                mock.patch.object(vestaboard.time, "sleep") as sleep:
            vestaboard.main([])
            self.assertEqual(sleep.call_args_list, [mock.call(300), mock.call(30), mock.call(30)])

    def test_main_retries_after_60_seconds_on_unexpected_error(self):
        with mock.patch.object(vestaboard, "run_once", side_effect=[RuntimeError("failure"), KeyboardInterrupt]) as run_once, \
                mock.patch.object(vestaboard.time, "sleep") as sleep:
            vestaboard.main([])
            sleep.assert_called_once_with(60)
            self.assertEqual(run_once.call_count, 2)


if __name__ == "__main__":
    unittest.main()
