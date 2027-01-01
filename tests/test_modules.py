from buglocaliser.analysis.modules import project_map, readme, slow_patterns


def test_flags_queries_inside_loops():
    assert slow_patterns("for i in ids:\n    db.execute(i)\n    settings.get(i)\n") == [2]


def test_map_links_functions_across_files():
    result = project_map({"a.py": "def load():\n    pass\n", "b.py": "from a import load\n\ndef run():\n    load()\n"})

    assert result["links"] == [["b.run", "a.load"]]


def test_readme_uses_only_detected_facts():
    dna = {"languages": {"Python": 3}, "frameworks": [], "endpoints": [], "env": ["KEY"], "tables": []}

    assert "`KEY`" in readme("shop", dna) and "None detected." in readme("shop", dna)
