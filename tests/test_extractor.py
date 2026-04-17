"""extractor.py 测试"""
import os
import pytest
import tempfile
from tests.conftest import create_simple_pdf, create_structured_pdf, create_multilingual_pdf
from pdf2txt.extractor import extract_text_from_pdf, extract_with_structure


class TestExtractTextFromPdf:
    """文字提取测试"""

    def test_single_page_text(self):
        """单页 PDF 文字提取"""
        path = create_simple_pdf(tempfile.mktemp(suffix=".pdf"), "Hello World Test")
        result = extract_text_from_pdf(path)
        os.unlink(path)

        assert result["total_pages"] == 1
        assert "Hello World Test" in result["pages"][0]["text"]
        assert result["needs_ocr"] is False

    def test_multi_page_extraction(self):
        """多页 PDF 提取"""
        path = create_structured_pdf(tempfile.mktemp(suffix=".pdf"))
        result = extract_text_from_pdf(path)
        os.unlink(path)

        assert result["total_pages"] == 2
        assert len(result["pages"]) == 2

    def test_chinese_text(self):
        """中文文本提取"""
        path = create_multilingual_pdf(tempfile.mktemp(suffix=".pdf"))
        result = extract_text_from_pdf(path)
        os.unlink(path)

        text = result["pages"][0]["text"]
        assert "测试文档" in text
        assert "段落" in text

    def test_needs_ocr_detection(self):
        """OCR 需求检测：文字型 PDF 不需要 OCR"""
        path = create_simple_pdf(tempfile.mktemp(suffix=".pdf"), "Sufficient text content for detection")
        result = extract_text_from_pdf(path)
        os.unlink(path)

        assert result["needs_ocr"] is False

    def test_page_numbering(self):
        """页码从 1 开始"""
        path = create_structured_pdf(tempfile.mktemp(suffix=".pdf"))
        result = extract_text_from_pdf(path)
        os.unlink(path)

        assert result["pages"][0]["page"] == 1
        assert result["pages"][1]["page"] == 2


class TestExtractWithStructure:
    """结构提取测试"""

    def test_heading_detection(self):
        """标题识别"""
        path = create_structured_pdf(tempfile.mktemp(suffix=".pdf"))
        result = extract_with_structure(path)
        os.unlink(path)

        # 第一页应该有标题
        elements = result[0]["elements"]
        headings = [e for e in elements if e["is_heading"]]
        assert len(headings) > 0

    def test_font_size_preserved(self):
        """字号保留"""
        path = create_structured_pdf(tempfile.mktemp(suffix=".pdf"))
        result = extract_with_structure(path)
        os.unlink(path)

        elements = result[0]["elements"]
        sizes = [e["font_size"] for e in elements]
        assert 22.0 in sizes  # 主标题
        assert 11.0 in sizes  # 正文

    def test_multi_page_structure(self):
        """多页结构提取"""
        path = create_structured_pdf(tempfile.mktemp(suffix=".pdf"))
        result = extract_with_structure(path)
        os.unlink(path)

        assert len(result) == 2
        assert result[0]["page"] == 1
        assert result[1]["page"] == 2
