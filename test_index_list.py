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
        # Cloudflare Pages의 clean URL(/salary/5000)로 내부 링크를 유지한다
        links = re.findall(r'href="/salary/\d+"', self.html)
        self.assertEqual(len(links), 121)
        # 연봉 상세 링크에는 .html을 붙이지 않는다 (월급 성적표 단독 진입 링크 /salary.html는 예외)
        self.assertNotRegex(self.html, r'href="/salary/\d+\.html"')
        self.assertIn('href="/salary.html"', self.html)
        self.assertIn("내 월급 성적표 보기 →", self.html)

    def test_og_and_canonical_meta(self):
        self.assertIn('<link rel="canonical" href="https://jikno20-tax.pages.dev/">', self.html)
        self.assertIn('property="og:title"', self.html)
        self.assertIn('property="og:image" content="https://jikno20-tax.pages.dev/og-image.png"', self.html)
        self.assertIn('name="twitter:card" content="summary_large_image"', self.html)
        self.assertIn('href="/year-end"', self.html)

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
