#!/usr/bin/env python3
import multiprocessing
import os
import sys
import unittest

from apostrophe.markup_parser import parse_markup
from apostrophe.stats_counter_worker import compute_stats

try:
    import gi
    gi.require_version("Adw", "1")
    gi.require_version("Gtk", "4.0")
    gi.require_version("GtkSource", "5")
    gi.require_version("WebKit", "6.0")
    from gi.repository import Adw, Gio, GLib, Gtk, GtkSource, WebKit
    HAS_GI = True
    HAS_DISPLAY = Gtk.init_check()
except (ImportError, ValueError):
    HAS_GI = False
    HAS_DISPLAY = False


def _ensure_test_resources():
    if not HAS_GI:
        return False
    build_dir = os.environ.get("APOSTROPHE_TEST_BUILD_DIR")
    if build_dir:
        if build_dir not in sys.path:
            sys.path.insert(0, build_dir)
        gresource_path = os.path.join(build_dir, "data", "apostrophe.gresource")
        if os.path.isfile(gresource_path):
            try:
                Gio.resources_get_info(
                    "/org/gnome/gitlab/somas/Apostrophe/ui/DetailedError.ui",
                    Gio.ResourceLookupFlags.NONE,
                )
            except GLib.Error:
                res = Gio.Resource.load(gresource_path)
                Gio.resources_register(res)
        schema_dir = os.path.join(build_dir, "data")
        if os.path.isfile(os.path.join(schema_dir, "gschemas.compiled")):
            os.environ.setdefault("GSETTINGS_SCHEMA_DIR", schema_dir)

    try:
        Gio.resources_get_info(
            "/org/gnome/gitlab/somas/Apostrophe/ui/DetailedError.ui",
            Gio.ResourceLookupFlags.NONE,
        )
        return True
    except GLib.Error:
        return False


HAS_RESOURCES = _ensure_test_resources()


class TestStatsCompute(unittest.TestCase):
    def test_empty_text_fast_path(self):
        self.assertEqual(compute_stats(""), (0, 0, 0, 0, (0, 0, 0)))

    def test_markdown_stats(self):
        chars, words, sentences, paragraphs, read_time = compute_stats(
            "# Heading\n\nHello **world**! Second sentence."
        )
        self.assertGreater(chars, 0)
        self.assertEqual(words, 5)
        self.assertEqual(sentences, 3)
        self.assertEqual(paragraphs, 2)
        self.assertEqual(len(read_time), 3)


class TestMarkupParser(unittest.TestCase):
    def test_empty_text(self):
        self.assertEqual(parse_markup(""), [])

    def test_parses_formatting_and_frontmatter(self):
        md = "---\ntitle: Test\n---\n\n# Header\n\n**bold** [link](https://example.com)\n"
        tags = parse_markup(md)
        tag_names = [t[0] for t in tags]
        self.assertIn("bold", tag_names)
        self.assertIn("link_color_text", tag_names)


@unittest.skipUnless(HAS_GI, "PyGObject is not installed")
class TestThreadedStatsWorker(unittest.TestCase):
    def test_stats_counter_uses_thread_not_subprocess(self):
        from apostrophe.stats_counter import StatsCounter

        results = []
        loop = GLib.MainLoop()

        def on_stats(stats):
            results.append(stats)
            loop.quit()

        before_children = len(multiprocessing.active_children())
        counter = StatsCounter(on_stats)
        counter.count("one two three")
        GLib.timeout_add(2000, loop.quit)
        loop.run()
        after_children = len(multiprocessing.active_children())
        counter.stop()

        self.assertEqual(after_children, before_children)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][1], 3)


@unittest.skipUnless(HAS_GI and HAS_DISPLAY and HAS_RESOURCES, "GTK4 display and compiled resources required")
class TestGtkIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Adw.init()

    def test_buffer_preview_debounce_timeout(self):
        from apostrophe.text_buffer import ApostropheTextBuffer

        buf = ApostropheTextBuffer()
        self.assertGreaterEqual(buf.changed_debounced_timeout, 200)

    def test_markup_handler_caches_marked_up_text(self):
        from apostrophe.text_view_markup_handler import MarkupHandler

        buf = GtkSource.Buffer()
        view = GtkSource.View.new_with_buffer(buf)
        view.focus_mode = False
        handler = MarkupHandler(view)
        try:
            text = "**bold** and [link](https://example.com)"
            buf.set_text(text)
            parsed = parse_markup(text)
            handler.do_apply(text, parsed)
            self.assertEqual(handler.marked_up_text, text)
            self.assertFalse(handler._focus_mode_applied)

            # Applying again with the same text should be a fast no-op
            handler.apply()
            self.assertEqual(handler._latest_seq, 0)
        finally:
            handler.stop()

    def test_preview_webview_lean_settings(self):
        from apostrophe.preview_web_view import PreviewWebView

        wv = PreviewWebView()
        settings = wv.get_settings()
        self.assertFalse(settings.get_enable_webgl())
        self.assertFalse(settings.get_enable_page_cache())
        self.assertFalse(settings.get_enable_offline_web_application_cache())
        self.assertFalse(settings.get_enable_media_stream())
        wv.terminate_web_process()
        wv.run_dispose()

    def test_text_view_lazy_inline_preview(self):
        from apostrophe.text_view import ApostropheTextView

        tv = ApostropheTextView()
        try:
            self.assertIsNone(tv._preview_popover)
            tv._on_size_allocate(800)
            self.assertIsNone(tv._preview_popover)
        finally:
            tv.markup.stop()

    def test_panels_hide_unrevealed_children(self):
        from apostrophe.panels import ApostrophePanels

        panels = ApostrophePanels()
        self.assertFalse(panels.panel_container.get_child_visible())
        self.assertFalse(panels.separator.get_child_visible())
        self.assertTrue(panels.content_container.get_child_visible())

        panels.panel_progress = 1.0
        self.assertTrue(panels.panel_container.get_child_visible())
        self.assertTrue(panels.separator.get_child_visible())


if __name__ == "__main__":
    unittest.main()
