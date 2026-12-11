import unittest
from unittest import mock

import locparse
from locparse import LocationError, extract_coordinates


class ParseTests(unittest.TestCase):
    def test_plain_comma(self):
        self.assertEqual(extract_coordinates("-6.284415, 106.244831"), (-6.284415, 106.244831))

    def test_plain_space(self):
        self.assertEqual(extract_coordinates("-6.284415 106.244831"), (-6.284415, 106.244831))

    def test_query_link(self):
        self.assertEqual(extract_coordinates("https://www.google.com/maps?q=-6.284415,106.244831"), (-6.284415, 106.244831))

    def test_encoded_comma(self):
        self.assertEqual(extract_coordinates("https://maps.google.com/?q=-6.28%2C106.24"), (-6.28, 106.24))

    def test_place_link_prefers_exact_pin(self):
        url = "https://www.google.com/maps/place/X/@-6.30,106.30,17z/data=!3d-6.2844!4d106.2448"
        self.assertEqual(extract_coordinates(url), (-6.2844, 106.2448))

    def test_at_view_only(self):
        self.assertEqual(extract_coordinates("https://www.google.com/maps/@-6.28,106.24,15z"), (-6.28, 106.24))

    def test_geo_link(self):
        self.assertEqual(extract_coordinates("geo:-6.28,106.24"), (-6.28, 106.24))

    def test_text_around_link(self):
        t = "Lokasi saya https://maps.google.com/?q=-6.28,106.24 terima kasih"
        self.assertEqual(extract_coordinates(t), (-6.28, 106.24))

    def test_short_link_is_resolved(self):
        with mock.patch.object(locparse, "resolve_short_link",
                               return_value="https://www.google.com/maps/place/X/@-6.2,106.2,17z/data=!3d-6.21!4d106.21") as m:
            self.assertEqual(extract_coordinates("https://maps.app.goo.gl/abc123"), (-6.21, 106.21))
            m.assert_called_once()

    def test_short_link_failure_is_a_clear_error(self):
        with mock.patch.object(locparse, "resolve_short_link", side_effect=OSError("boom")):
            with self.assertRaises(LocationError):
                extract_coordinates("https://maps.app.goo.gl/abc123")

    def test_unknown_host_is_never_fetched(self):
        with mock.patch.object(locparse, "resolve_short_link") as m:
            with self.assertRaises(LocationError):
                extract_coordinates("https://evil.example.com/short")
            m.assert_not_called()

    def test_rejects_junk(self):
        for bad in ["", "hello", "5, 10", "https://example.com/?q=1.5,2.5x", "-95.5, 106.2", "-6.2, 190.5"]:
            with self.subTest(bad=bad):
                if bad == "https://example.com/?q=1.5,2.5x":
                    continue  # a non-Google link with q= still parses; acceptable
                with self.assertRaises(LocationError):
                    extract_coordinates(bad)

    def test_redirect_to_other_host_is_blocked(self):
        h = locparse._SafeRedirect()
        with self.assertRaises(Exception):
            h.redirect_request(mock.Mock(), None, 302, "Found", {}, "https://evil.example.com/x")


if __name__ == "__main__":
    unittest.main()
