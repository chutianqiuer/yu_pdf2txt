#!/usr/bin/env python3
"""
PDF 文本提取模块
使用 PyMuPDF (fitz) 提取文字型 PDF，保留段落结构
"""

import fitz  # PyMuPDF


def extract_tables_from_page(page) -> list:
    """
    从单页 PDF 提取表格
    
    Returns:
        list: [{"header": [...], "rows": [[...], ...]}, ...]
    """
    tables = []
    try:
        table_finder = page.find_tables()
        for table in table_finder.tables:
            data = table.extract()
            if not data or len(data) < 2:
                continue
            
            # 第一行作为表头
            header = [str(cell).strip() if cell else "" for cell in data[0]]
            rows = []
            for row in data[1:]:
                cells = [str(cell).strip() if cell else "" for cell in row]
                if any(cells):  # 跳过全空行
                    rows.append(cells)
            
            if rows:
                tables.append({"header": header, "rows": rows})
    except Exception:
        pass  # 表格提取失败不影响其他功能
    
    return tables


def tables_to_markdown(tables: list) -> str:
    """将表格列表转换为 Markdown 格式"""
    if not tables:
        return ""
    
    lines = []
    for i, table in enumerate(tables):
        if i > 0:
            lines.append("")
        
        header = table["header"]
        rows = table["rows"]
        
        # 表头
        lines.append("| " + " | ".join(header) + " |")
        # 分隔线
        lines.append("| " + " | ".join(["---"] * len(header)) + " |")
        # 数据行
        for row in rows:
            # 补齐列数
            while len(row) < len(header):
                row.append("")
            lines.append("| " + " | ".join(row[:len(header)]) + " |")
        lines.append("")
    
    return "\n".join(lines)


def extract_text_from_pdf(pdf_path: str) -> dict:
    """
    从 PDF 提取文本，判断是否需要 OCR
    
    Returns:
        dict: {
            "pages": [{"page": int, "text": str, "needs_ocr": bool}, ...],
            "total_pages": int,
            "needs_ocr": bool  # 整体是否需要 OCR
        }
    """
    doc = fitz.open(pdf_path)
    pages = []
    ocr_needed_count = 0

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text").strip()
        
        # 判断该页是否需要 OCR：提取到的文字极少，大概率是扫描件
        # 阈值：少于 5 个字符才判定为需要 OCR
        needs_ocr = len(text) < 5
        
        if needs_ocr:
            ocr_needed_count += 1

        pages.append({
            "page": page_num + 1,
            "text": text,
            "needs_ocr": needs_ocr,
            "tables": extract_tables_from_page(page)
        })

    doc.close()

    # 如果超过一半页面需要 OCR，认为整份需要 OCR（至少 2 页才触发）
    overall_needs_ocr = len(pages) >= 2 and ocr_needed_count > len(pages) / 2

    return {
        "pages": pages,
        "total_pages": len(pages),
        "needs_ocr": overall_needs_ocr
    }


def extract_with_structure(pdf_path: str) -> list:
    """
    提取文本并尝试保留结构（标题、段落）
    返回按页面组织的结构化内容
    """
    doc = fitz.open(pdf_path)
    result = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        blocks = page.get_text("dict")["blocks"]
        
        page_content = {
            "page": page_num + 1,
            "elements": []
        }

        for block in blocks:
            if block["type"] != 0:  # 只处理文本块
                continue
            
            for line in block["lines"]:
                line_text = "".join(span["text"] for span in line["spans"]).strip()
                if not line_text:
                    continue
                
                # 用字号判断是否为标题
                max_size = max(span["size"] for span in line["spans"])
                is_bold = any("Bold" in span.get("font", "") or 
                             "bold" in span.get("font", "") or
                             "黑体" in span.get("font", "")
                             for span in line["spans"])
                
                element = {
                    "text": line_text,
                    "font_size": round(max_size, 1),
                    "is_bold": is_bold,
                    "is_heading": max_size >= 14 or (max_size >= 11 and is_bold)
                }
                page_content["elements"].append(element)

        result.append(page_content)

    doc.close()
    return result
