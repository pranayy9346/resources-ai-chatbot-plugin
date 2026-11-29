"""Unit tests for the HTML filter functions used in docs preprocessing."""

import pytest
from bs4 import BeautifulSoup

from data.preprocessing.preprocessing_utils.filter_functions import (
    extract_page_content_container,
    remove_container_by_class,
    remove_tags,
    remove_edge_navigation_blocks,
    remove_html_comments,
    get_visible_text_length,
    strip_html_body_wrappers,
)

# Navigation block as it appears at the top and bottom of jenkins.io handbook pages.
NAV_BLOCK = """
<div>
  <div class="row">
    <div class="col-md-4">
      <a class="prev doc-page-link" href="../managing">⇐ Managing Jenkins</a>
    </div>
    <div class="col-md-4">
      <a class="index doc-page-link" href="../">Index</a>
    </div>
    <div class="col-md-4">
      <a class="next doc-page-link" href="access-control">Access Control ⇒</a>
    </div>
  </div>
</div>
"""

FEEDBACK_FOOTER = """
<p><a href="#feedback" data-bs-toggle="collapse">Was this page helpful?</a></p>
<div id="feedback" class="collapse">
  <p>Please submit your feedback about this page through this
  <a href="/doc/feedback-form/">quick form</a>.</p>
</div>
"""


def test_extract_page_content_container_returns_matching_div():
    """The content div is returned and the page chrome around it is dropped."""
    soup = BeautifulSoup(
        "<header>Jenkins | Blog | Download</header>"
        '<div class="col-lg-9"><p>Securing Jenkins</p></div>'
        "<footer>(c) Jenkins</footer>",
        "lxml",
    )

    result = extract_page_content_container(soup, "col-lg-9")

    assert result == '<div class="col-lg-9"><p>Securing Jenkins</p></div>'


def test_extract_page_content_container_returns_empty_string_when_missing():
    """An empty string is returned when no div has the requested class."""
    soup = BeautifulSoup('<div class="container"><p>Plugins</p></div>', "lxml")

    result = extract_page_content_container(soup, "col-lg-9")

    assert result == ""


def test_remove_container_by_class_removes_div_and_keeps_rest():
    """The div with the given class is removed and the other content stays."""
    html = (
        '<div class="toc"><div id="toctitle">Table of Contents</div></div>'
        "<p>Jenkins Pipeline is a suite of plugins.</p>"
    )

    result = remove_container_by_class(html, "toc")

    assert '<div class="toc">' not in result
    assert "Table of Contents" not in result
    assert "<p>Jenkins Pipeline is a suite of plugins.</p>" in result


def test_remove_container_by_class_leaves_content_when_class_missing():
    """Nothing is removed when no div has the given class."""
    html = "<p>Jenkins Pipeline is a suite of plugins.</p>"

    result = remove_container_by_class(html, "toc")

    assert "<p>Jenkins Pipeline is a suite of plugins.</p>" in result


@pytest.mark.parametrize(
    ("tag_name", "unwanted_html"),
    [
        ("img", '<img src="diagram.png" alt="Pipeline diagram"/>'),
        ("script", "<script>trackPageView();</script>"),
        ("style", "<style>.toc { display: none; }</style>"),
        ("iframe", '<iframe src="https://www.youtube.com/embed/demo"></iframe>'),
        ("object", '<object data="flash.swf"></object>'),
        ("embed", '<embed src="flash.swf"/>'),
        ("form", '<form action="/feedback"><label>Yes</label><input type="radio"/></form>'),
    ],
)
def test_remove_tags_removes_each_default_tag(tag_name, unwanted_html):
    """Every tag in the default list is removed when no list is given."""
    html = f"<p>Install Jenkins on Windows.</p>{unwanted_html}"

    result = remove_tags(html)

    assert f"<{tag_name}" not in result
    assert "<p>Install Jenkins on Windows.</p>" in result


def test_remove_tags_with_custom_list_removes_only_those_tags():
    """A custom list replaces the default list instead of adding to it."""
    html = '<video src="demo.mp4"></video><img src="diagram.png"/>'

    result = remove_tags(html, ["video"])

    assert "<video" not in result
    assert '<img src="diagram.png"/>' in result


def test_remove_tags_with_empty_list_removes_nothing():
    """An empty list means remove nothing, unlike None which means the default list."""
    html = '<p>Install Jenkins.</p><img src="diagram.png"/>'

    result = remove_tags(html, [])

    assert '<img src="diagram.png"/>' in result


def test_remove_tags_keeps_code_blocks_and_links():
    """Code samples and links, which carry real documentation, survive cleaning."""
    html = (
        '<p>See <a href="/doc/book/pipeline/syntax/">Pipeline Syntax</a>.</p>'
        "<pre><code>pipeline { agent any }</code></pre>"
    )

    result = remove_tags(html)

    assert '<a href="/doc/book/pipeline/syntax/">Pipeline Syntax</a>' in result
    assert "<pre><code>pipeline { agent any }</code></pre>" in result


def test_remove_tags_removes_nested_tags_and_keeps_parent_text():
    """A tag nested deep inside content is removed without losing its parent's text."""
    html = '<div class="paragraph"><p>Step 1<span><img src="step1.png"/></span></p></div>'

    result = remove_tags(html)

    assert "<img" not in result
    assert "Step 1" in result


def test_remove_edge_navigation_blocks_cleans_handbook_page_layout():
    """On a handbook page both nav blocks and the footer after the bottom one are removed."""
    html = f"""
<div class="col-lg-9">
  {NAV_BLOCK}
  <div>
    <div class="row body">
      <div class="ctc"><h1>Securing Jenkins</h1><p>Jenkins offers many security options.</p></div>
    </div>
  </div>
  <hr/>
  {NAV_BLOCK}
  <hr/>
  <div></div>
  <script>var feedbackForm = {{ formKey: "abc" }};</script>
  {FEEDBACK_FOOTER}
</div>
"""

    result = remove_edge_navigation_blocks(html)

    assert "Managing Jenkins" not in result
    assert "feedbackForm" not in result
    assert "Was this page helpful?" not in result
    assert "Please submit your feedback" not in result
    assert "<p>Jenkins offers many security options.</p>" in result


def test_remove_edge_navigation_blocks_cuts_at_feedback_div_on_steps_page():
    """Pipeline steps pages have no nav, so the direct-child feedback div starts the cut."""
    html = """
<div class="col-lg-9">
  <p>The following plugin provides functionality available through Pipeline-compatible steps.</p>
  <div class="sect1"><h2>dotnetBuild: .NET: Run 'dotnet build'</h2></div>
  <hr/>
  <div id="feedback" class="collapse"><p>Please submit your feedback about this page.</p></div>
  <script>$(function() { var collapsibleList = function(e) {}; });</script>
</div>
"""

    result = remove_edge_navigation_blocks(html)

    assert "Please submit your feedback" not in result
    assert "collapsibleList" not in result
    assert "dotnetBuild" in result


def test_remove_edge_navigation_blocks_removes_nested_feedback_on_tutorial_page():
    """Tutorial pages nest the feedback div inside a section, and it is still removed."""
    html = """
<div class="col-lg-9">
  <h1>Build a Java app with Maven</h1>
  <div class="sect2">
    <p>Run the Pipeline again.</p>
    <div id="feedback" class="collapse"><p>Please submit your feedback about this page.</p></div>
  </div>
</div>
"""

    result = remove_edge_navigation_blocks(html)

    assert "Please submit your feedback" not in result
    assert "<p>Run the Pipeline again.</p>" in result


def test_remove_edge_navigation_blocks_leaves_page_without_nav_or_feedback():
    """A page with neither navigation nor feedback keeps all of its content."""
    html = """
<div class="col-lg-9">
  <h1>Pipeline as Code</h1>
  <div class="paragraph"><p>Pipeline as Code describes a set of features.</p></div>
</div>
"""

    result = remove_edge_navigation_blocks(html)

    assert "<h1>Pipeline as Code</h1>" in result
    assert "<p>Pipeline as Code describes a set of features.</p>" in result


@pytest.mark.parametrize(
    "first_block",
    [
        '<div><div class="row body"><div class="ctc"><p>Page body</p></div></div></div>',
        '<div><div class="paragraph"><p>Page body</p></div></div>',
        '<div><div class="row"><p>Page body</p></div><div class="row"></div></div>',
        '<div><section class="row"><p>Page body</p></section></div>',
    ],
    ids=["row-body-wrapper", "div-without-row-class", "div-with-two-children", "row-not-a-div"],
)
def test_remove_edge_navigation_blocks_keeps_blocks_that_are_not_navigation(first_block):
    """Content blocks that only look like navigation are not removed."""
    html = f'<div class="col-lg-9">{first_block}<p>Next section</p></div>'

    result = remove_edge_navigation_blocks(html)

    assert "Page body" in result
    assert "<p>Next section</p>" in result


def test_remove_edge_navigation_blocks_ignores_nav_like_blocks_nested_in_content():
    """Only direct children of the container are checked, so nested rows are kept."""
    html = """
<div class="col-lg-9">
  <div class="sect1">
    <div><div class="row"><p>Download the LTS release</p></div></div>
  </div>
  <p>Next section</p>
</div>
"""

    result = remove_edge_navigation_blocks(html)

    assert "Download the LTS release" in result
    assert "<p>Next section</p>" in result


def test_remove_edge_navigation_blocks_leaves_page_without_container():
    """Pages without the col-lg-9 container are returned unchanged."""
    html = f'<div class="col-8">{NAV_BLOCK}<p>Extend Jenkins</p></div>'

    result = remove_edge_navigation_blocks(html)

    assert "Managing Jenkins" in result
    assert "<p>Extend Jenkins</p>" in result


def test_remove_html_comments_removes_comment_and_keeps_content():
    """A comment is removed while the surrounding content stays."""
    html = "<p>Hello</p><!-- secret note -->"

    result = remove_html_comments(html)

    assert "secret note" not in result
    assert "<p>Hello</p>" in result


def test_remove_html_comments_removes_multiple_comments():
    """Every comment is removed, not only the first one."""
    html = """
<!--
  Redirect anchor references with Javascript
-->
<p>Use a Jenkinsfile to define a Pipeline.</p>
<!-- Feedback form functionality in JavaScript -->
"""

    result = remove_html_comments(html)

    assert "<!--" not in result
    assert "<p>Use a Jenkinsfile to define a Pipeline.</p>" in result


def test_get_visible_text_length_counts_only_visible_text():
    """Tags are not counted, and text pieces are joined with one space."""
    html = "<h2>Basic Setup</h2><p>Controller <b>Isolation</b></p>"

    result = get_visible_text_length(html)

    assert result == len("Basic Setup Controller Isolation")


def test_get_visible_text_length_returns_zero_without_text():
    """Markup with no visible text has a length of zero."""
    html = '<div><img src="diagram.png"/></div>'

    result = get_visible_text_length(html)

    assert result == 0


def test_strip_html_body_wrappers_returns_body_contents_in_order():
    """The html and body wrappers are removed and the children keep their order."""
    html = "<html><body><h1>Pipeline</h1><p>Overview</p></body></html>"

    result = strip_html_body_wrappers(html)

    assert result == "<h1>Pipeline</h1><p>Overview</p>"


def test_strip_html_body_wrappers_returns_empty_string_for_empty_input():
    """An empty input stays empty instead of raising an error."""
    result = strip_html_body_wrappers("")

    assert result == ""


def test_strip_html_body_wrappers_returns_input_without_body_unchanged():
    """Markup that the parser does not wrap in a body is returned as it is."""
    html = "<!-- generated by asciidoctor -->"

    result = strip_html_body_wrappers(html)

    assert result == "<!-- generated by asciidoctor -->"
