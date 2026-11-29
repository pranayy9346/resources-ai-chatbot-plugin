"""Unit tests for remove_container_by_class in docs preprocessing."""

from data.preprocessing.preprocessing_utils.filter_functions import (
    remove_container_by_class,
)


def test_remove_container_by_class_removes_every_matching_div():
    """Both toc divs on a handbook chapter page are removed, not only the first."""
    html = """
<div class="col-lg-9">
  <div id="subsections"><div class="toc">Chapter Sub-Sections</div></div>
  <div id="toc" class="toc"><div id="toctitle">Table of Contents</div></div>
  <p>Jenkins Pipeline is a suite of plugins.</p>
</div>
"""

    result = remove_container_by_class(html, "toc")

    assert "Chapter Sub-Sections" not in result
    assert "Table of Contents" not in result
    assert "<p>Jenkins Pipeline is a suite of plugins.</p>" in result
