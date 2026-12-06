import logging
import os
from queue import Queue
from threading import Thread

from gi.repository import GLib

from apostrophe import helpers
from apostrophe.fast_markdown import HAS_MARKDOWN_IT, fast_markdown_to_html
from apostrophe.settings import Settings
from apostrophe.theme_switcher import Theme

logger = logging.getLogger('apostrophe')


def _should_use_pandoc():
    return os.environ.get("APOSTROPHE_PREVIEW_ENGINE", "").lower() == "pandoc" or not HAS_MARKDOWN_IT


class PreviewConverter:
    """Converts markdown to html using a background thread."""

    def __init__(self):
        super().__init__()

        self.queue = Queue()
        worker = Thread(target=self.__do_convert, name="preview-converter")
        worker.daemon = True
        worker.start()

    def convert(self, text, secure_preview, base_path, callback, *user_data):
        """Converts text to html, calling callback when done.

        The callback argument contains the result."""

        self.queue.put((text, secure_preview, base_path, callback, user_data))

    def stop(self):
        """Stops the background worker.
        PreviewConverter shouldn't be used after this."""

        self.queue.put((None, None, None, None, None))

    def __do_convert(self):
        while True:
            while True:
                (text, secure_preview, base_path, callback, user_data) = self.queue.get()
                if text is None and callback is None:
                    return
                if self.queue.empty():
                    break

            input_format = Settings.new().get_value('input-format').get_string() or "markdown"
            theme = Theme.get_current()

            if not _should_use_pandoc():
                try:
                    html = fast_markdown_to_html(
                        text,
                        input_format=input_format,
                        secure_preview=secure_preview,
                        base_path=base_path,
                        theme_name=theme.name,
                        web_css=theme.web_css,
                        standalone=True,
                    )
                    GLib.idle_add(callback, html, *user_data)
                    continue
                except Exception as exc:
                    logger.warning("Fast preview conversion failed, falling back to Pandoc: %s", exc)

            if secure_preview:
                fr = "markdown-raw_html"
            else:
                fr = input_format

            args = ['--metadata=pagetitle:""',
                    '--standalone',
                    '--math-method=mathjax',
                    '--css=' + theme.web_css,
                    '--metadata=base_path:' + base_path,
                    '--lua-filter=' +
                    helpers.get_media_path('/lua/relative_to_absolute.lua')]

            if theme.name == "dark":
                args.append('--highlight-style=breezedark')

            text = helpers.pandoc_convert(text, fr=fr, to="html5", args=args)

            GLib.idle_add(callback, text, *user_data)
