# Copyright (C) 2026, Apostrophium contributors
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License version 3, as published
# by the Free Software Foundation.

from functools import lru_cache
from html import escape

try:
    from markdown_it import MarkdownIt
    HAS_MARKDOWN_IT = True
except ImportError:
    MarkdownIt = None
    HAS_MARKDOWN_IT = False

try:
    from mdit_py_plugins.deflist import deflist_plugin
    from mdit_py_plugins.dollarmath import dollarmath_plugin
    from mdit_py_plugins.footnote import footnote_plugin
    from mdit_py_plugins.tasklists import tasklists_plugin
    HAS_MDIT_PLUGINS = True
except ImportError:
    HAS_MDIT_PLUGINS = False

try:
    from pygments import highlight as pygments_highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import get_lexer_by_name
    from pygments.util import ClassNotFound
    HAS_PYGMENTS = True
except ImportError:
    HAS_PYGMENTS = False


_EXTERNAL_OR_ABS_PREFIXES = ("/", "www.", "http://", "https://", "file://", "#", "mailto:", "data:")
_MATHJAX_SCRIPT = (
    '<script defer '
    'src="https://cdn.jsdelivr.net/npm/mathjax@2/MathJax.js?config=TeX-AMS_CHTML-full">'
    '</script>'
)


def fix_relative_path(path, base_path):
    if not path or not base_path or base_path == "/":
        return path
    if path.startswith(_EXTERNAL_OR_ABS_PREFIXES):
        return path
    return f"{base_path.rstrip('/')}/{path}"


def _rewrite_tokens_and_detect_features(tokens, base_path):
    """Rewrite relative link/image URLs in-place and detect math/code features."""
    has_math = False
    has_code = False

    for token in tokens:
        if token.type in ("math_inline", "math_block", "math_inline_double"):
            has_math = True
        elif token.type in ("fence", "code_block"):
            has_code = True
        elif token.type == "link_open":
            href = token.attrGet("href")
            if href:
                token.attrSet("href", fix_relative_path(href, base_path))
        elif token.type == "image":
            src = token.attrGet("src")
            if src:
                token.attrSet("src", fix_relative_path(src, base_path))

        if token.children:
            child_math, child_code = _rewrite_tokens_and_detect_features(token.children, base_path)
            has_math = has_math or child_math
            has_code = has_code or child_code

    return has_math, has_code


def _pygments_style_for_theme(theme_name):
    return "native" if theme_name == "dark" else "default"


def _make_highlighter(theme_name):
    if not HAS_PYGMENTS:
        return None

    style_name = _pygments_style_for_theme(theme_name)
    formatter = HtmlFormatter(nowrap=True, style=style_name)

    def _highlight(code, lang, _attrs):
        if not lang:
            return ""
        try:
            lexer = get_lexer_by_name(lang, stripall=False)
        except ClassNotFound:
            return ""
        return pygments_highlight(code, lexer, formatter)

    return _highlight


@lru_cache(maxsize=16)
def _get_pygments_css(theme_name):
    if not HAS_PYGMENTS:
        return ""
    return HtmlFormatter(style=_pygments_style_for_theme(theme_name)).get_style_defs("pre code")


@lru_cache(maxsize=16)
def _get_parser(input_format, secure_preview, theme_name):
    if not HAS_MARKDOWN_IT:
        raise RuntimeError("markdown-it-py is not installed")

    highlighter = _make_highlighter(theme_name)
    md = MarkdownIt("commonmark", {"html": not secure_preview, "highlight": highlighter})

    if input_format not in ("commonmark", "markdown_strict"):
        md.enable(["table", "strikethrough"])
        if HAS_MDIT_PLUGINS:
            md.use(tasklists_plugin, enabled=True)
            if input_format != "gfm":
                md.use(footnote_plugin)
                md.use(deflist_plugin)
                md.use(dollarmath_plugin, allow_space=True, allow_digits=True, double_inline=True)

    return md


def fast_markdown_to_html(
    text,
    input_format="markdown",
    secure_preview=False,
    base_path="/",
    theme_name="light",
    web_css=None,
    standalone=True,
):
    """Convert Markdown to HTML in-memory using markdown-it-py."""
    md = _get_parser(input_format, secure_preview, theme_name)
    env = {}
    tokens = md.parse(text or "", env)
    has_math, has_code = _rewrite_tokens_and_detect_features(tokens, base_path)
    body_html = md.renderer.render(tokens, md.options, env)

    if not standalone:
        return body_html

    head_parts = ['<meta charset="utf-8">', '<title></title>']
    if web_css:
        css_href = web_css if web_css.startswith("file://") else f"file://{web_css}"
        head_parts.append(f'<link rel="stylesheet" href="{escape(css_href, quote=True)}">')

    if has_code:
        pygments_css = _get_pygments_css(theme_name)
        if pygments_css:
            head_parts.append(f"<style>{pygments_css}</style>")

    if has_math:
        head_parts.append(_MATHJAX_SCRIPT)

    head_html = "\n".join(head_parts)
    return (
        "<!DOCTYPE html>\n"
        "<html>\n"
        "<head>\n"
        f"{head_html}\n"
        "</head>\n"
        "<body>\n"
        f"{body_html}\n"
        "</body>\n"
        "</html>\n"
    )
