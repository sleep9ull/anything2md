# anything2md

[English](README.md) | [中文](README.zh-CN.md)

anything2md 是一个本地优先的文档转 Markdown 工具，用于把 PDF 等主流文档转换成
适合知识库入库、检索和后续 RAG 使用的 QMD 兼容 Markdown。

当前 Web 界面支持上传源文件、预览原始 PDF、选择转换器、查看 Markdown 源码或渲染预览，
并在转换成功后下载生成的 `.qmd` 文件。

## 功能

- `standard` 模式：使用 `pymupdf4llm`，优先服务 PDF 快速转换。
- `advanced` 模式：使用 `docling`，面向复杂版式和更多文档格式。
- FastAPI + NiceGUI Web 入口。
- QMD 兼容 YAML front matter。
- 稳定分页标记，例如 `<!-- page: 1 -->`，便于后续分块和检索。
- 转换后支持 Markdown 源码预览、渲染预览和 `.qmd` 下载。

## 开发

使用 `uv` 安装依赖并启动本地 Web 应用：

```bash
uv sync
uv run anything2md web
```

打开 <http://localhost:8080/> 使用。

开发 Web UI 时可以开启自动热更新：

```bash
uv run anything2md web --reload
```

常用检查：

```bash
uv run pytest
uv run ruff check .
uv run pyright
```

## 许可证

本仓库自己的源代码使用 GNU Affero General Public License v3.0 only 授权。详见
[LICENSE](LICENSE)。

这个选择是有意的保守方案，因为 `standard` 转换路径依赖 PyMuPDF4LLM 和 PyMuPDF，
它们采用 AGPL v3 或 Artifex 商业许可。如果你分发这个应用、对外提供托管服务，
或者基于它构建闭源/商业产品，请先审查 AGPL 义务，并在需要时向 Artifex 获取商业许可。

如果只是个人本地使用，仍然需要遵守上游依赖的许可证，但本项目默认不会把上传文档、
转换结果、模型权重或第三方包文件提交到仓库中。

## 第三方许可说明

本节不是法律意见，只记录截至 2026-05-05 与本项目关系最直接的上游许可信息。

- PyMuPDF4LLM：GNU AGPL v3 或 Artifex 商业许可。官方包页面：
  <https://pypi.org/project/pymupdf4llm/>。
- PyMuPDF / MuPDF：AGPL 或商业许可。MuPDF 文档说明，使用它构建的系统在 AGPL
  合规场景下可能需要发布源代码。官方许可页面：
  <https://mupdf.readthedocs.io/en/latest/license.html>。
- PyMuPDF Layout：当前 PyMuPDF4LLM 版本会安装 `pymupdf-layout` 作为依赖。其 PyPI
  元数据列出 PolyForm Noncommercial 或 Artifex Commercial License；这不是开源许可。
  官方包页面：<https://pypi.org/project/pymupdf-layout/>。
- Docling：MIT 许可。其 README 同时提示，具体模型的使用可能受原始模型或包许可证约束。
  官方包页面：<https://pypi.org/project/docling/>。

实践建议：

- GitHub 开源发布：保持本项目为 AGPL-3.0-only，包含 README 和 LICENSE，不要 vendor
  第三方 wheel、模型权重或受版权保护的示例文档。
- 个人/本地使用：只处理你有权使用的文档；如果源文档许可证不允许公开传播，不要公开发布
  转换后的 Markdown。
- 商业/闭源使用：不要默认认为当前依赖组合适合闭源产品。需要重新审查 PyMuPDF4LLM、
  PyMuPDF、MuPDF、PyMuPDF Layout、Docling 以及模型/OCR 相关依赖的许可证，并在需要时
  获取商业许可。

## 内容版权

anything2md 转换的是用户提供的文档。生成的 Markdown 可能仍然包含源文档中的受版权保护内容。
你需要自行确认自己有权上传、转换、存储、发布或索引这些文档。
