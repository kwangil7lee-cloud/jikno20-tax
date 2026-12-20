import re
import unittest

from build_tax_site import FEATURED_SALARIES, render_index_html


def fake_metrics():
    return [
        {"salary": s, "rate_label": "13.2%", "net_monthly": 300, "max_total_refund": 118.8}
        for s in range(3000, 15001, 100)
    ]


class IndexListTest(unittest.TestCase):
    def setUp(self):
        self.html = render_index_html(fake_metrics())

    def test_all_121_links_stay_in_html_for_seo(self):
        links = re.findall(r'href="/salary/\d+\.html"', self.html)
        self.assertEqual(len(links), 121)

    def test_only_featured_marked(self):
        featured = re.findall(r'class="card featured" data-salary="(\d+)"', self.html)
        self.assertEqual({int(x) for x in featured}, FEATURED_SALARIES)
        self.assertEqual(len(featured), 8)

    def test_search_filter_present(self):
        self.assertIn("oninput=\"filterCards()\"", self.html)
        self.assertIn("검색하면 전체 121개 구간이 나와요", self.html)
        self.assertIn('q === ""', self.html)


if __name__ == "__main__":
    unittest.main()
