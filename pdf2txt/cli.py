#!/usr/bin/env python3
"""
PDF2TXT - PDF 转文本命令行工具
支持文字型 PDF 和扫描件 (OCR)
输出 txt / markdown / 终端预览
"""

import os
import sys
import glob
import tempfile
import click
import requests

from .extractor import extract_text_from_pdf, extract_with_structure, tables_to_markdown
from .ocr import ocr_pdf_page, ocr_specific_pages
from .formatter import format_as_txt, format_as_markdown, format_terminal, save_to_file


def download_pdf(url: str, dest_dir: str) -> str:
    """从 URL 下载 PDF 到临时文件"""
    click.echo(f"⬇️  正在下载: {url}")
    try:
        resp = requests.get(url, timeout=60, stream=True)
        resp.raise_for_status()
        
        content_type = resp.headers.get("content-type", "")
        if "pdf" not in content_type and not url.lower().endswith(".pdf"):
            click.echo("⚠️  警告: 响应可能不是 PDF 文件", err=True)
        
        filename = os.path.basename(url.split("?")[0]) or "downloaded.pdf"
        if not filename.endswith(".pdf"):
            filename += ".pdf"
        
        filepath = os.path.join(dest_dir, filename)
        total_written = 0
        with open(filepath, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
                total_written += len(chunk)
        
        if total_written == 0:
            os.unlink(filepath)
            click.echo("❌ 下载失败: 文件为空", err=True)
            sys.exit(1)
        
        size_mb = os.path.getsize(filepath) / (1024 * 1024)
        click.echo(f"✅ 下载完成: {filename} ({size_mb:.1f} MB)")
        return filepath
        
    except requests.ConnectionError:
        click.echo("❌ 下载失败: 无法连接到服务器，请检查网络或 URL", err=True)
        sys.exit(1)
    except requests.Timeout:
        click.echo("❌ 下载失败: 连接超时 (60s)", err=True)
        sys.exit(1)
    except requests.HTTPError as e:
        click.echo(f"❌ 下载失败: {e}", err=True)
        sys.exit(1)
    except requests.RequestException as e:
        click.echo(f"❌ 下载失败: {e}", err=True)
        sys.exit(1)
    except OSError as e:
        click.echo(f"❌ 文件写入失败: {e}", err=True)
        sys.exit(1)


@click.command()
@click.argument("sources", required=True, nargs=-1)
@click.option("--format", "-f", "output_format", 
              type=click.Choice(["txt", "md", "both", "preview"]),
              default="both", help="输出格式 (默认: both)")
@click.option("--output", "-o", default=None, 
              help="输出目录 (默认: PDF 所在目录)")
@click.option("--ocr", is_flag=True, default=False,
              help="强制对所有页面使用 OCR")
@click.option("--lang", default="chi_sim+eng",
              help="OCR 语言 (默认: chi_sim+eng 中文+英文)")
@click.option("--title", default=None,
              help="文档标题 (默认: 使用文件名)")
@click.option("--quiet", "-q", is_flag=True, default=False,
              help="静默模式，不输出预览")
def main(sources, output_format, output, ocr, lang, title, quiet):
    """
    PDF2TXT - PDF 转文本工具
    
    SOURCE: PDF 文件路径、URL 或通配符 (*.pdf)
    
    \b
    示例:
      pdf2txt input.pdf
      pdf2txt *.pdf
      pdf2txt ./docs/
      pdf2txt https://example.com/doc.pdf --format md
      pdf2txt input.pdf --ocr --lang eng
    """
    # 展开通配符和目录
    pdf_files = []
    urls = []
    
    for source in sources:
        if source.startswith("http://") or source.startswith("https://"):
            urls.append(source)
        elif os.path.isdir(source):
            for f in sorted(glob.glob(os.path.join(source, "*.pdf"))):
                pdf_files.append(f)
            for f in sorted(glob.glob(os.path.join(source, "*.PDF"))):
                pdf_files.append(f)
        else:
            expanded = glob.glob(source)
            if expanded:
                pdf_files.extend(sorted(expanded))
            elif os.path.isfile(source):
                pdf_files.append(source)
            else:
                click.echo(f"❌ 文件不存在: {source}", err=True)
                sys.exit(1)
    
    pdf_files = list(dict.fromkeys(pdf_files))
    all_sources = pdf_files + urls
    total = len(all_sources)
    
    if not all_sources:
        click.echo("❌ 未找到任何 PDF 文件", err=True)
        sys.exit(1)
    
    if total > 1:
        click.echo(f"📚 批量处理: {total} 个文件\n")
    
    # 处理每个文件
    with click.progressbar(
        all_sources,
        label="📄 处理进度",
        item_show_func=lambda x: os.path.basename(x.split("?")[0]) if x else "",
        show_eta=True,
        width=40,
    ) as bar:
        for i, source in enumerate(bar):
            if total > 1 and not quiet:
                click.echo(f"\n  → {os.path.basename(source.split('?')[0])}", nl=False)
            
            _process_single(source, output_format, output, ocr, lang, title, quiet)
    
    if total > 1:
        click.echo(f"\n✨ 批量完成: {total} 个文件已处理")
    elif not quiet:
        pass  # _process_single 已经输出了完成信息


def _process_single(source, output_format, output, ocr, lang, title, quiet=False):
    """处理单个 PDF 文件"""
    if title is None:
        doc_title = os.path.splitext(os.path.basename(source.split("?")[0]))[0]
    else:
        doc_title = title
    
    tmp_dir = None
    is_url = source.startswith("http://") or source.startswith("https://")
    if is_url:
        tmp_dir = tempfile.mkdtemp()
        pdf_path = download_pdf(source, tmp_dir)
    elif os.path.isfile(source):
        pdf_path = source
    else:
        click.echo(f"❌ 文件不存在: {source}", err=True)
        return
    
    if output is None:
        if is_url:
            out_dir = "."
        else:
            out_dir = os.path.dirname(os.path.abspath(pdf_path)) or "."
    else:
        out_dir = output
    os.makedirs(out_dir, exist_ok=True)
    
    if not quiet:
        click.echo(f"\n📖 正在分析: {os.path.basename(pdf_path)}")
    
    # 第一步：提取文本
    try:
        extraction = extract_text_from_pdf(pdf_path)
    except Exception as e:
        click.echo(f"❌ PDF 解析失败: 文件可能已损坏 - {e}", err=True)
        if tmp_dir:
            import shutil
            shutil.rmtree(tmp_dir, ignore_errors=True)
        return
    
    total_pages = extraction["total_pages"]
    needs_ocr = ocr or extraction["needs_ocr"]
    
    if not quiet:
        click.echo(f"   共 {total_pages} 页", nl=False)
        if needs_ocr:
            click.echo(f" (需 OCR)")
        else:
            click.echo()
    
    # OCR 处理（带进度条）
    if needs_ocr:
        try:
            import pytesseract
            available_langs = pytesseract.get_languages()
            for l in lang.split("+"):
                if l not in available_langs:
                    click.echo(f"❌ OCR 语言包缺失: '{l}'。请运行: sudo apt install tesseract-ocr-{l}", err=True)
                    if tmp_dir:
                        import shutil
                        shutil.rmtree(tmp_dir, ignore_errors=True)
                    return
        except pytesseract.TesseractNotFoundError:
            click.echo("❌ 未找到 Tesseract OCR。请安装: sudo apt install tesseract-ocr", err=True)
            if tmp_dir:
                import shutil
                shutil.rmtree(tmp_dir, ignore_errors=True)
            return
        
        if ocr:
            ocr_pages = list(range(1, total_pages + 1))
        else:
            ocr_pages = [p["page"] for p in extraction["pages"] if p["needs_ocr"]]
        
        if ocr_pages:
            if not quiet:
                click.echo(f"   🔍 OCR 识别中 ({lang})...")
            
            ocr_results = []
            with click.progressbar(
                ocr_pages,
                label="   识别进度",
                show_eta=True,
                width=30,
            ) as bar:
                for page_num in bar:
                    result = ocr_specific_pages(pdf_path, [page_num], lang)
                    ocr_results.extend(result)
            
            if ocr_results:
                ocr_map = {r["page"]: r["text"] for r in ocr_results}
                for page in extraction["pages"]:
                    if page["page"] in ocr_map:
                        page["text"] = ocr_map[page["page"]]
    
    pages = extraction["pages"]
    
    # 获取结构信息
    structure = None
    if not needs_ocr or not ocr:
        try:
            structure = extract_with_structure(pdf_path)
        except Exception:
            pass
    
    # 格式化输出
    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    
    with click.progressbar(
        length=2 if output_format == "both" else 1,
        label="📝 输出文件",
        show_eta=False,
        width=30,
    ) as bar:
        if output_format in ("txt", "both"):
            txt_content = format_as_txt(pages, doc_title)
            txt_path = os.path.join(out_dir, f"{base_name}.txt")
            save_to_file(txt_content, txt_path)
            bar.update(1)
            if not quiet:
                click.echo(f"\r   📄 {base_name}.txt", nl=False)
        
        if output_format in ("md", "both"):
            md_content = format_as_markdown(pages, doc_title, structure)
            md_path = os.path.join(out_dir, f"{base_name}.md")
            save_to_file(md_content, md_path)
            bar.update(1)
            if not quiet:
                click.echo(f"\r   📝 {base_name}.md", nl=False)
    
    if not quiet:
        click.echo()  # 换行
    
    # 终端预览（仅单文件或非批量模式）
    if output_format != "preview" and not quiet:
        pass  # 批量模式不显示详细预览
    elif output_format == "preview":
        preview = format_terminal(pages, doc_title)
        click.echo(preview)
    
    if tmp_dir:
        import shutil
        shutil.rmtree(tmp_dir, ignore_errors=True)
    
    if not quiet and total_pages <= 5:
        click.echo("✨ 完成!")


if __name__ == "__main__":
    main()
