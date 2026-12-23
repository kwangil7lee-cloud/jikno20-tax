"""생성 HTML의 인라인 스크립트 문법 검사.

Python 템플릿 문자열 안의 "\\n" 같은 이스케이프가 실제 줄바꿈으로
풀려 JS 문자열 리터럴을 깨뜨리면, 인라인 스크립트 전체가
SyntaxError로 실행되지 않는다. 렌더링 결과의 인라인 스크립트를
node --check로 검사해 재발을 막는다.
"""
import re
import shutil
import subprocess
import tempfile
import unittest

from build_tax_site import (
    calc_salary_metrics,
    render_detail_html,
    render_index_html,
    render_salary_html,
    render_year_end_html,
)

INLINE_SCRIPT_RE = re.compile(
    r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.DOTALL
)


def inline_scripts(html):
    return INLINE_SCRIPT_RE.findall(html)


@unittest.skipUnless(shutil.which("node"), "node가 없어 인라인 스크립트 검사를 건너뜀")
class InlineScriptSyntaxTest(unittest.TestCase):
    def assert_scripts_valid(self, name, html):
        scripts = inline_scripts(html)
        self.assertTrue(scripts, f"{name}: 인라인 스크립트가 없음")
        for idx, script in enumerate(scripts):
            with tempfile.NamedTemporaryFile(
                "w", suffix=".js", encoding="utf-8", delete=False
            ) as f:
                f.write(script)
                path = f.name
            result = subprocess.run(
                ["node", "--check", path], capture_output=True, text=True
            )
            self.assertEqual(
                result.returncode,
                0,
                f"{name} 인라인 스크립트 #{idx} 문법 오류:\n{result.stderr}",
            )

    def test_year_end_inline_script_valid(self):
        self.assert_scripts_valid("year-end", render_year_end_html())

    def test_index_inline_script_valid(self):
        metrics = [calc_salary_metrics(s) for s in range(3000, 15001, 100)]
        self.assert_scripts_valid("index", render_index_html(metrics))

    def test_detail_inline_script_valid_if_present(self):
        html = render_detail_html(calc_salary_metrics(5000))
        if inline_scripts(html):
            self.assert_scripts_valid("detail", html)

    def test_salary_inline_script_valid(self):
        self.assert_scripts_valid("salary", render_salary_html())


if __name__ == "__main__":
    unittest.main()
