#!/usr/bin/env python3
"""
OCR 模块
使用 PyMuPDF 将 PDF 页面渲染为图片，再用 Tesseract OCR 识别
"""

import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
import tempfile
import os


def ocr_pdf_page(pdf_path: str, page_num: int, lang: str = "chi_sim+eng") -> str:
    """
    对 PDF 的单页进行 OCR
    
    Args:
        pdf_path: PDF 文件路径
        page_num: 页码 (1-based)
        lang: tesseract 语言包，默认中文+英文
    
    Returns:
        识别出的文本
    """
    doc = fitz.open(pdf_path)
    page = doc[page_num - 1]
    
    # 渲染页面为图片（2x 缩放提高 OCR 精度）
    zoom = 2.0
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    
    # 转为 PIL Image
    img_data = pix.tobytes("png")
    img = Image.open(io.BytesIO(img_data))
    
    doc.close()
    
    # OCR 识别
    text = pytesseract.image_to_string(img, lang=lang)
    return text.strip()


def ocr_full_pdf(pdf_path: str, lang: str = "chi_sim+eng", 
                 progress_callback=None) -> list:
    """
    对整份 PDF 进行 OCR
    
    Args:
        pdf_path: PDF 文件路径
        lang: 语言
        progress_callback: 进度回调 fn(current, total)
    
    Returns:
        [{"page": int, "text": str}, ...]
    """
    doc = fitz.open(pdf_path)
    total = len(doc)
    results = []
    
    for page_num in range(total):
        if progress_callback:
            progress_callback(page_num + 1, total)
        
        page = doc[page_num]
        zoom = 2.0
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))
        
        text = pytesseract.image_to_string(img, lang=lang)
        
        results.append({
            "page": page_num + 1,
            "text": text.strip()
        })
    
    doc.close()
    return results


def ocr_specific_pages(pdf_path: str, page_numbers: list, 
                       lang: str = "chi_sim+eng") -> list:
    """
    只对指定页面进行 OCR（用于混合型 PDF）
    """
    doc = fitz.open(pdf_path)
    results = []
    
    for page_num in page_numbers:
        page = doc[page_num - 1]
        zoom = 2.0
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))
        
        text = pytesseract.image_to_string(img, lang=lang)
        
        results.append({
            "page": page_num,
            "text": text.strip()
        })
    
    doc.close()
    return results
