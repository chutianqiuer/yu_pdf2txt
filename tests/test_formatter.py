"""formatter.py 测试"""
import pytest
from pdf2txt.formatter import format_as_txt, format_as_markdown, format_terminal


SAMPLE_PAGES = [
    {"page": 1, "text": "Title\n\nBody paragraph one.\nBody paragraph two."},
    {"page": 2, "text": "Chapter 1\nSecond page content."},
]


class TestFormatAsTxt:
    """TXT 格式测试"""

    def test_basic_output(self):
        """基本输出"""
        result = format_as_txt(SAMPLE_PAGES, "Test")
        assert "=== Test ===" in result
        assert "Title" in result

    def test_page_markers(self):
        """分页标记"""
        result = format_as_txt(SAMPLE_PAGES, "Test")
        assert "第 1 页" in result
        assert "第 2 页" in result

    def test_single_page_no_marker(self):
        """单页不加分页标记"""
        result = format_as_txt([{"page": 1, "text": "Only page"}], "Test")
        assert "第 1 页" not in result

    def test_no_title(self):
        """无标题"""
        result = format_as_txt(SAMPLE_PAGES)
        assert "===" not in result


class TestFormatAsMarkdown:
    """Markdown 格式测试"""

    def test_title_as_h1(self):
        """标题为 H1"""
        result = format_as_markdown(SAMPLE_PAGES, "Test Doc")
        assert result.startswith("# Test Doc")

    def test_page_comments(self):
        """多页 HTML 注释"""
        result = format_as_markdown(SAMPLE_PAGES, "Test")
        assert "<!-- 第 1 页 -->" in result
        assert "<!-- 第 2 页 -->" in result

    def test_heading_detection(self):
        """启发式标题识别"""
        pages = [{"page": 1, "text": "第一章 概述\n这是正文内容。"}]
        result = format_as_markdown(pages, "Test")
        assert "### 第一章 概述" in result

    def test_structure_input(self):
        """结构化输入"""
        structure = [{
            "page": 1,
            "elements": [
                {"text": "Big Title", "font_size": 20, "is_heading": True},
                {"text": "Body text", "font_size": 11, "is_heading": False},
            ]
        }]
        result = format_as_markdown([], "Test", structure=structure)
        assert "## Big Title" in result
        assert "Body text" in result


class TestFormatTerminal:
    """终端预览测试"""

    def test_ansi_codes(self):
        """包含 ANSI 颜色码"""
        result = format_terminal(SAMPLE_PAGES, "Test")
        assert "\033[" in result

    def test_page_count(self):
        """显示页数"""
        result = format_terminal(SAMPLE_PAGES, "Test")
        assert "共 2 页" in result

    def test_char_count(self):
        """显示字符数"""
        result = format_terminal(SAMPLE_PAGES, "Test")
        assert "字符" in result

    def test_completion_marker(self):
        """完成标记"""
        result = format_terminal(SAMPLE_PAGES, "Test")
        assert "预览完成" in result
