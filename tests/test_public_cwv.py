"""Offline contract tests for OSR public CrUX field-data monitoring."""
import importlib.util
import io
import json
from pathlib import Path
import unittest
import urllib.error

PATH = Path(__file__).resolve().parent.parent / "tools/monitor-public-cwv.py"
spec = importlib.util.spec_from_file_location("osr_crux_monitor", PATH)
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)


def fake_record(lcp=2180, inp=132, cls=0.07):
    return {"record": {
        "metrics": {
            "largest_contentful_paint": {"percentiles": {"p75": lcp}},
            "interaction_to_next_paint": {"percentiles": {"p75": inp}},
            "cumulative_layout_shift": {"percentiles": {"p75": str(cls)}},
        },
        "collectionPeriod": {
            "firstDate": {"year": 2026, "month": 11, "day": 1},
            "lastDate": {"year": 2026, "month": 11, "day": 28},
        },
    }}


class Response:
    status = 200

    def __init__(self, data):
        self._buf = io.BytesIO(json.dumps(data).encode("utf-8"))

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self, size=-1):
        return self._buf.read(size)


class Tests(unittest.TestCase):
    def test_no_key_no_external_calls(self):
        def forbidden(*_args, **_kwargs):
            raise AssertionError("Must not call an external API without a key")
        report = monitor.collect("", query=forbidden)
        self.assertEqual(report["status"], "not_configured")
        self.assertEqual(report["records"], [])

    def test_normalized_aggregated_metrics(self):
        result = monitor.parse_record(fake_record(), "origin", "PHONE")
        self.assertEqual(result["metrics"]["LCP"]["p75"], 2180)
        self.assertEqual(result["metrics"]["INP"]["rating"], "good")
        self.assertEqual(result["metrics"]["CLS"]["p75"], 0.07)
        self.assertEqual(result["period"]["last"], "2026-11-28")

    def test_missing_metrics_are_not_zero(self):
        result = monitor.parse_record({"record": {"metrics": {}}}, "home", "DESKTOP")
        self.assertIsNone(result["metrics"]["LCP"]["p75"])
        self.assertEqual(result["metrics"]["LCP"]["rating"], "unavailable")

    def test_404_treated_as_no_data_not_success(self):
        def http_404(req, timeout=22):
            raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)
        result = monitor.fetch("not-a-real-key", "origin", "PHONE", opener=http_404)
        self.assertEqual(result["status"], "no_data")

    def test_http_errors_never_echo_secret(self):
        def http_403(req, timeout=22):
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)
        with self.assertRaises(monitor.MonitorError) as ex:
            monitor.fetch("confidential-test-key", "origin", "DESKTOP", opener=http_403)
        self.assertNotIn("confidential", str(ex.exception))
        self.assertEqual(str(ex.exception), "CrUX API HTTP 403")

    def test_only_allowlisted_url_and_api_endpoint(self):
        calls = []
        def opener(req, timeout=22):
            calls.append((req.get_method(), req.full_url.split("?")[0],
                          json.loads(req.data)))
            return Response(fake_record())
        result = monitor.fetch("fake-test-key", "library", "PHONE", opener=opener)
        self.assertEqual(result["status"], "available")
        self.assertEqual(calls[0], ("POST", monitor.API,
                                   {"formFactor": "PHONE", "url": "https://osr.co.kr/library/"}))

    def test_no_origin_samples_skips_page_requests(self):
        calls = []
        def no_data(_key, scope, device):
            calls.append((scope, device))
            return {"scope": scope, "device": device, "status": "no_data", "metrics": {}}
        report = monitor.collect("mock-key", query=no_data)
        self.assertEqual(report["status"], "no_data")
        self.assertEqual(calls, [("origin", "PHONE"), ("origin", "DESKTOP")])
        self.assertEqual(len(report["records"]), 8)

    def test_partial_samples_only_query_eligible_device(self):
        calls = []
        def query(_key, scope, device):
            calls.append((scope, device))
            status = "available" if device == "PHONE" else "no_data"
            return {"scope": scope, "device": device, "status": status, "metrics": {}}
        report = monitor.collect("mock-key", query=query)
        self.assertEqual(report["status"], "data_available")
        self.assertEqual(len(calls), 5)  # 2 origins + 3 phone-only pages
        self.assertEqual(len(report["records"]), 8)

    def test_optional_collection_period_is_safe(self):
        result = monitor.parse_record({"record": {"metrics": {}, "collectionPeriod": None}}, "home", "PHONE")
        self.assertIsNone(result["period"]["last"])

    def test_summary_shows_actual_collection_window(self):
        available = monitor.parse_record(fake_record(), "origin", "PHONE")
        report = {"status": "data_available", "checked_utc": "2026-12-06T00:00:00+00:00",
                  "records": [available]}
        summary = monitor.markdown(report)
        self.assertIn("2026-11-01 ~ 2026-11-28", summary)

    def test_compatible_enddate_collection_period(self):
        payload = fake_record()
        period = payload["record"]["collectionPeriod"]
        period["endDate"] = period.pop("lastDate")
        item = monitor.parse_record(payload, "origin", "PHONE")
        self.assertEqual(item["period"]["last"], "2026-11-28")

    def test_no_samples_never_marked_good(self):
        rows = [{"scope": "origin", "device": name, "status": "no_data", "metrics": {}}
                for name in monitor.DEVICES]
        decision = monitor.assess({"status": "no_data", "records": rows})
        self.assertEqual(decision["state"], "insufficient_sample")
        self.assertEqual(decision["available"], 0)

    def test_partial_samples_do_not_claim_global_success(self):
        good = monitor.parse_record(fake_record(), "origin", "PHONE")
        decision = monitor.assess({"status": "data_available", "records": [good, {"status": "no_data"}]})
        self.assertEqual(decision["state"], "partial_data")
        self.assertEqual(decision["attention"], [])

    def test_bad_lcp_gets_actionable_attention(self):
        poor = monitor.parse_record(fake_record(lcp=3300), "home", "PHONE")
        report = {"status": "data_available", "checked_utc": "2026-12-06T00:00:00Z",
                  "records": [poor]}
        decision = monitor.assess(report)
        self.assertEqual(decision["state"], "needs_attention")
        self.assertEqual(decision["attention"][0]["metric"], "LCP")
        self.assertIn("개선 검토", monitor.markdown(report))

    def test_all_reported_metrics_good(self):
        good = monitor.parse_record(fake_record(), "origin", "PHONE")
        decision = monitor.assess({"status": "data_available", "records": [good]})
        self.assertEqual(decision["state"], "good")

    def test_summary_does_not_confuse_lab_and_field(self):
        report = monitor.collect("")
        summary = monitor.markdown(report)
        self.assertIn("Lighthouse 실험실 점수 아님", summary)
        self.assertIn("API 키 미설정", summary)


if __name__ == "__main__":
    unittest.main()
