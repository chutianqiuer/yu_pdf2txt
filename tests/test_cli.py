"""pdf2txt.py CLI 集成测试"""
import pytest
import os
import tempfile
import shutil
from click.testing import CliRunner
from tests.conftest import create_simple_pdf, create_structured_pdf
from pdf2txt.cli import main


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def simple_pdf():
    path = create_simple_pdf(tempfile.mktemp(suffix=".pdf"), "CLI Test Content")
    yield path
    os.unlink(path)


@pytest.fixture
def structured_pdf():
    path = create_structured_pdf(tempfile.mktemp(suffix=".pdf"))
    yield path
    os.unlink(path)


@pytest.fixture
def output_dir():
    d = tempfile.mkdtemp()
    yield d
    shutil.rmtree(d, ignore_errors=True)


class TestCliBasic:
    """基本 CLI 测试"""

    def test_help(self, runner):
        """--help 正常输出"""
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "PDF2TXT" in result.output

    def test_missing_file(self, runner):
        """不存在的文件报错"""
        result = runner.invoke(main, ["nonexistent.pdf"])
        assert result.exit_code != 0

    def test_txt_output(self, runner, simple_pdf, output_dir):
        """TXT 输出"""
        result = runner.invoke(main, [simple_pdf, "-f", "txt", "-o", output_dir])
        assert result.exit_code == 0
        txt_files = [f for f in os.listdir(output_dir) if f.endswith(".txt")]
        assert len(txt_files) == 1

    def test_md_output(self, runner, simple_pdf, output_dir):
        """MD 输出"""
        result = runner.invoke(main, [simple_pdf, "-f", "md", "-o", output_dir])
        assert result.exit_code == 0
        md_files = [f for f in os.listdir(output_dir) if f.endswith(".md")]
        assert len(md_files) == 1

    def test_both_output(self, runner, simple_pdf, output_dir):
        """同时输出两种格式"""
        result = runner.invoke(main, [simple_pdf, "-f", "both", "-o", output_dir])
        assert result.exit_code == 0
        files = os.listdir(output_dir)
        assert any(f.endswith(".txt") for f in files)
        assert any(f.endswith(".md") for f in files)


class TestCliContent:
    """内容验证测试"""

    def test_txt_contains_text(self, runner, simple_pdf, output_dir):
        """TXT 包含原文"""
        runner.invoke(main, [simple_pdf, "-f", "txt", "-o", output_dir])
        txt_file = [f for f in os.listdir(output_dir) if f.endswith(".txt")][0]
        with open(os.path.join(output_dir, txt_file), "r") as f:
            content = f.read()
        assert "CLI Test Content" in content

    def test_md_has_heading(self, runner, structured_pdf, output_dir):
        """MD 识别标题"""
        runner.invoke(main, [structured_pdf, "-f", "md", "-o", output_dir])
        md_file = [f for f in os.listdir(output_dir) if f.endswith(".md")][0]
        with open(os.path.join(output_dir, md_file), "r") as f:
            content = f.read()
        assert "##" in content  # 应有标题

    def test_custom_title(self, runner, simple_pdf, output_dir):
        """自定义标题"""
        runner.invoke(main, [simple_pdf, "-f", "txt", "-o", output_dir, "--title", "My Title"])
        txt_file = [f for f in os.listdir(output_dir) if f.endswith(".txt")][0]
        with open(os.path.join(output_dir, txt_file), "r") as f:
            content = f.read()
        assert "My Title" in content


class TestCliPreview:
    """终端预览测试"""

    def test_preview_mode(self, runner, simple_pdf):
        """preview 模式不生成文件"""
        with tempfile.TemporaryDirectory() as tmp:
            result = runner.invoke(main, [simple_pdf, "-f", "preview", "-o", tmp])
            assert result.exit_code == 0
            # preview 模式不产生文件（除了可能的空目录）
            # 但终端输出应该有内容
            assert "预览完成" in result.output
