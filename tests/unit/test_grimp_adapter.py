"""Unit tests for the Grimp infrastructure adapter."""

from pathlib import Path

import grimp

from buttress.domain.graph import DependencyGraph
from buttress.infrastructure.grimp_adapter import GrimpAdapter


class TestGrimpAdapter:
    def test_build_graph_for_buttress(self) -> None:
        adapter = GrimpAdapter(Path.cwd())
        # Grimp requires top-level packages
        graph = adapter.build_graph(["buttress"])

        assert isinstance(graph, DependencyGraph)
        assert graph.node_count > 0
        assert graph.has_node("buttress.domain.module")
        assert graph.has_node("buttress.domain.finding")
        assert graph.has_node("buttress.domain.exceptions")

    def test_convert_grimp_graph_preserves_direct_import_edges_and_sites(self) -> None:
        grimp_graph = grimp.ImportGraph()

        grimp_graph.add_import(
            importer="pkg.a",
            imported="pkg.b",
            line_number=1,
            line_contents="import pkg.b",
        )
        grimp_graph.add_import(
            importer="pkg.b",
            imported="pkg.c",
            line_number=2,
            line_contents="import pkg.c",
        )

        adapter = GrimpAdapter(Path.cwd())
        graph = adapter._convert_grimp_graph(grimp_graph)

        # Only direct, forward dependency edges should exist.
        assert graph.edge_count == 2
        assert graph.has_edge("pkg.a", "pkg.b")
        assert graph.has_edge("pkg.b", "pkg.c")

        # No reversed edges or transitive shortcuts.
        assert not graph.has_edge("pkg.b", "pkg.a")
        assert not graph.has_edge("pkg.c", "pkg.b")
        assert not graph.has_edge("pkg.a", "pkg.c")

        # Import-site metadata must be preserved.
        assert graph.import_count == 2

        edge_ab = graph.get_edge("pkg.a", "pkg.b")
        assert edge_ab is not None
        assert edge_ab.count == 1
        assert edge_ab.sites[0].location.line == 1

        edge_bc = graph.get_edge("pkg.b", "pkg.c")
        assert edge_bc is not None
        assert edge_bc.count == 1
        assert edge_bc.sites[0].location.line == 2
