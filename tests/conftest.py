"""测试辅助工具：生成测试用 PDF"""
import fitz
import os
import tempfile


def create_text_pdf(path: str, pages_content: list) -> str:
    """创建文字型测试 PDF"""
    doc = fitz.open()
    for content in pages_content:
        page = doc.new_page()
        tw = fitz.TextWriter(page.rect)
        y = 80
        for item in content:
            text = item["text"]
            size = item.get("size", 11)
            tw.append((50, y), text, fontsize=size)
            y += size + 15
        tw.write_text(page)
    doc.save(path)
    doc.close()
    return path


def create_simple_pdf(path: str, text: str = "Hello World") -> str:
    """创建单页简单 PDF"""
    return create_text_pdf(path, [[{"text": text, "size": 12}]])


def create_multilingual_pdf(path: str) -> str:
    """创建中英文混合 PDF"""
    return create_text_pdf(path, [[
        {"text": "Test Document 测试文档", "size": 18},
        {"text": "This is a paragraph. 这是一个段落。", "size": 11},
        {"text": "Chapter 1 第一章", "size": 14},
        {"text": "Mixed content 混合内容 testing 测试", "size": 11},
    ]])


def create_structured_pdf(path: str) -> str:
    """创建带标题结构的 PDF"""
    return create_text_pdf(path, [
        [
            {"text": "Main Title 主标题", "size": 22},
            {"text": "Subtitle 副标题", "size": 10},
            {"text": "Chapter One 第一章", "size": 16},
            {"text": "This is body text. 这是正文内容。", "size": 11},
            {"text": "1.1 Section 小节", "size": 14},
            {"text": "More body text. 更多正文。", "size": 11},
        ],
        [
            {"text": "Chapter Two 第二章", "size": 16},
            {"text": "Second page content. 第二页内容。", "size": 11},
        ]
    ])


def get_temp_pdf(func, **kwargs) -> str:
    """创建临时 PDF 并返回路径"""
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    func(path, **kwargs)
    return path
