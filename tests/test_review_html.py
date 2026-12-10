from my_ai_project_spec.review_html import markdown_view


def test_offline_er_retains_source_and_escapes_labels():
    diagram = "erDiagram\n ARTIFACT ||--o{ VERSION : <private>\n"
    page = markdown_view("```mermaid\n" + diagram + "```")
    assert "<figure>" in page and "<b>ARTIFACT</b>" in page and "<b>VERSION</b>" in page
    assert "&lt;private&gt;" in page and "<private>" not in page
    assert "<details>" in page and diagram.replace("<private>", "&lt;private&gt;") in page


def test_unsupported_er_is_shown_in_full_as_source():
    page = markdown_view("```mermaid\nerDiagram\n  CUSTOMER {\n    string name\n  }\n```")
    assert "string name" in page and "<figure>" not in page
