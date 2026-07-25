from sphinx.environment.adapters.toctree import TocTree
import sphinx.addnodes
from .toc import setup as setup_toc
from .template import TemplateSelector
import os
import re
import json
from sphinx.util import logging
from sphinx.util.console import colorize
import time
from datetime import datetime
from .blogposts import setup as blogposts_setup

logger = logging.getLogger(__name__)

CORPO_HAS_TOC = '_corpo__has_toc'
CORPO_TOC_PRUNING = 'toc_pruning'

mapper = None

def custom_template_selection(app, pagename, templatename, context, doctree):
    context['corpo_template'] = templatename
    selected = None

    # check if we should override the template based on 'template_overrides'
    if mapper:
        selected = mapper.select(pagename)
        if selected:
            context['corpo_template'] = selected

    # check if we should override the template based on 'template' metadata
    if context and 'meta' in context and context['meta'] and 'template' in context['meta']:
        name = context['meta']['template'].strip()
        if not name.endswith('.html'):
            raise ApplicationError("Templates must use extension '.html'")
        if name.find('/') >= 0:
            raise ApplicationError("Invalid character in template name")
        context['corpo_template'] = selected = name

    if selected:
        logger.info(f"Changing {colorize('darkgreen', pagename)} template to {colorize('darkgreen', selected)}")
    return selected

def custom_doctree_inspection(app, doctree):
    it = doctree.findall(sphinx.addnodes.toctree)
    doctree[CORPO_HAS_TOC] = False
    for node in it:
        if 'hidden' in node and not bool(node['hidden']):
            doctree[CORPO_HAS_TOC] = True
            break

def custom_metadata_processing(app, doctree, docname):
    metadata = app.env.metadata.get(docname, {})
    value = metadata.get("last_updated", None)

    if value and app.config.html_last_updated_fmt:
        try:
            parsed_date = datetime.fromisoformat(value)
            formatted_date = parsed_date.strftime(app.config.html_last_updated_fmt)
            metadata["last_updated"] = formatted_date
        except ValueError:
            del metadata["last_updated"]
            logger.warning(f"{colorize('darkgreen',docname)} has invalid ISO-8601 date: {value}")
    else:
        metadata["last_updated"] = None


def setup(app):
    setup_toc(app)
    blogposts_setup(app)

    # add Sphinx message catalog for translations; it seems Sphinx expects the catalog name to be 'sphinx'
    locale_dir = os.path.join(os.path.dirname(__file__), 'locales')
    app.add_message_catalog('sphinx', locale_dir)
    # register the theme
    theme_path = os.path.abspath(os.path.dirname(__file__))
    app.add_html_theme('sphinx_corpo_theme', theme_path)

    app.connect('doctree-read', custom_doctree_inspection)
    global mapper
    mapper = TemplateSelector(app)
    app.connect('html-page-context', custom_template_selection)
    app.connect("doctree-resolved", custom_metadata_processing)

    return {
        'version': '0.2.0',
        'parallel_read_safe': True,
        'parallel_write_safe': False,
    }
