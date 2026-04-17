#!/usr/bin/env python3
"""
格式化输出模块
支持 txt 纯文本、markdown、终端彩色预览
"""

import os
import re


# 行内代码检测：技术术语、文件名、命令等
_CODE_PATTERNS = [
    # 数据库类型（含可选参数如 VARCHAR(50), DECIMAL(10,2)）
    (r'\b(UUID|VARCHAR|INTEGER|TEXT|BOOLEAN|TIMESTAMP|DECIMAL|ENUM|BIGINT|FLOAT|DOUBLE|SERIAL|CHAR)(\([^)]*\))?(?=[\s,;:）)]|$)', r'`\1\2`'),
    # 文件扩展名
    (r'\b\w+\.(py|js|ts|java|go|rs|c|cpp|h|json|yaml|yml|toml|md|txt|csv|sql|html|css|sh|bat)\b', r'`\0`'),
    # CLI 命令
    (r'\b(pip|npm|git|docker|kubectl|apt|brew|yarn|cargo|make)\s+\w+', r'`\0`'),
    # 编程关键词
    (r'\b(True|False|None|NULL|null|undefined|self|this)\b', r'`\1`'),
    # 代码符号
    (r'\b\w+\(\)', r'`\0`'),
    # HTTP 状态码
    (r'\b[2345]\d{2}\b(?=\s|$)', r'`\0`'),
]


def _inline_code(text: str) -> str:
    """为技术术语添加行内代码标记"""
    result = text
    for pattern, replacement in _CODE_PATTERNS:
        result = re.sub(pattern, replacement, result)
    return result


def _clean_markdown(text: str) -> str:
    """清理并优化 Markdown 文本"""
    # 替换 bullet 符号为标准 Markdown 列表
    text = re.sub(r'^[•·▪●○◦‣]\s*', '- ', text, flags=re.MULTILINE)
    # 替换中文项目符号
    text = re.sub(r'^[▸▹►▻➤➥➧]\s*', '- ', text, flags=re.MULTILINE)
    # 压缩连续空行为最多一个
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def format_as_txt(pages: list, title: str = "") -> str:
    """
    输出纯文本格式
    
    Args:
        pages: [{"page": int, "text": str}, ...]
        title: 文档标题
    """
    lines = []
    if title:
        lines.append(f"=== {title} ===")
        lines.append("")
    
    for i, page in enumerate(pages):
        if len(pages) > 1:
            lines.append(f"--- 第 {page['page']} 页 ---")
        lines.append(page["text"])
        if i < len(pages) - 1:
            lines.append("")
    
    return "\n".join(lines)


def format_as_markdown(pages: list, title: str = "", 
                       structure: list = None) -> str:
    """
    输出 markdown 格式
    如果有结构信息，尝试识别标题层级
    
    Args:
        pages: [{"page": int, "text": str, "tables": [...]}, ...]
        title: 文档标题
        structure: 可选的结构化信息 from extractor.extract_with_structure
    """
    lines = []
    
    if title:
        lines.append(f"# {title}")
        lines.append("")
    
    if structure:
        for page_data in structure:
            if len(structure) > 1:
                lines.append(f"<!-- 第 {page_data['page']} 页 -->")
                lines.append("")
            
            # 插入该页的表格（在文本之后）
            page_tables = []
            for p in pages:
                if p["page"] == page_data["page"]:
                    page_tables = p.get("tables", [])
                    break
            
            for elem in page_data["elements"]:
                text = _clean_markdown(elem["text"])
                if elem.get("is_heading"):
                    size = elem["font_size"]
                    if size >= 20:
                        lines.append(f"## {text}")
                    elif size >= 16:
                        lines.append(f"### {text}")
                    elif size >= 14:
                        lines.append(f"#### {text}")
                    else:
                        lines.append(f"**{text}**")
                else:
                    if text.startswith("- "):
                        lines.append(text)
                    else:
                        lines.append(_inline_code(text))
                lines.append("")
            
            # 添加表格
            if page_tables:
                from .extractor import tables_to_markdown
                md_tables = tables_to_markdown(page_tables)
                if md_tables:
                    lines.append(md_tables)
    else:
        for i, page in enumerate(pages):
            if len(pages) > 1:
                lines.append(f"<!-- 第 {page['page']} 页 -->")
                lines.append("")
            
            text = page["text"]
            for line in text.split("\n"):
                stripped = _clean_markdown(line.strip())
                if not stripped:
                    lines.append("")
                    continue
                
                if (len(stripped) < 40 and 
                    (stripped.isupper() or 
                     re.match(r'^[一二三四五六七八九十]+[、.．]', stripped) or
                     re.match(r'^第.+[章节篇]', stripped) or
                     re.match(r'^\d+[.．、]\s*\S', stripped))):
                    lines.append(f"### {stripped}")
                elif stripped.startswith("- "):
                    lines.append(_inline_code(stripped))
                else:
                    lines.append(_inline_code(stripped))
            
            # 添加表格
            tables = page.get("tables", [])
            if tables:
                from .extractor import tables_to_markdown
                md_tables = tables_to_markdown(tables)
                if md_tables:
                    lines.append("")
                    lines.append(md_tables)
            
            if i < len(pages) - 1:
                lines.append("")
                lines.append("---")
                lines.append("")
    
    result = "\n".join(lines)
    # 最终清理
    result = re.sub(r'\n{3,}', '\n\n', result)
    return result.strip() + "\n"


def format_terminal(pages: list, title: str = "") -> str:
    """
    终端彩色预览输出
    使用 ANSI 转义序列
    """
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[36m"
    YELLOW = "\033[33m"
    GREEN = "\033[32m"
    RESET = "\033[0m"
    SEPARATOR = f"{DIM}{'─' * 60}{RESET}"
    
    lines = []
    
    if title:
        lines.append(f"\n{BOLD}{CYAN}📄 {title}{RESET}")
        lines.append(SEPARATOR)
    
    total_chars = sum(len(p["text"]) for p in pages)
    lines.append(f"{DIM}共 {len(pages)} 页 | {total_chars} 字符{RESET}")
    lines.append("")
    
    for page in pages:
        if len(pages) > 1:
            lines.append(f"{YELLOW}── 第 {page['page']} 页 ──{RESET}")
        
        text = page["text"]
        for line in text.split("\n"):
            stripped = line.strip()
            if not stripped:
                lines.append("")
                continue
            
            # 高亮可能的标题
            if len(stripped) < 40 and (
                stripped.isupper() or
                re.match(r'^[一二三四五六七八九十]+[、.．]', stripped) or
                re.match(r'^第.+[章节篇]', stripped)):
                lines.append(f"  {BOLD}{GREEN}{stripped}{RESET}")
            else:
                lines.append(f"  {stripped}")
        
        lines.append("")
    
    lines.append(SEPARATOR)
    lines.append(f"{GREEN}✓ 预览完成{RESET}\n")
    
    return "\n".join(lines)


def save_to_file(content: str, output_path: str):
    """保存内容到文件"""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
