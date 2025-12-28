"""
Graph utilities for loading and manipulating GraphFrames.

This module provides helper functions for:
- Loading graphs from CSV files
- Graph validation and statistics
- Sampling and conversion to other formats
"""

from typing import Optional
import os
from pyspark.sql import SparkSession
from graphframes import GraphFrame
import networkx as nx


def load_graph(spark: SparkSession, vertices_path: str, edges_path: str) -> GraphFrame:
    """
    Load a GraphFrame from CSV files.

    Args:
        spark: Active SparkSession
        vertices_path: Path to vertices CSV file
        edges_path: Path to edges CSV file

    Returns:
        GraphFrame object
    """
    # Load vertices
    vertices = spark.read.csv(vertices_path, header=True, inferSchema=True)

    # Load edges
    edges = spark.read.csv(edges_path, header=True, inferSchema=True)

    # Create GraphFrame
    graph = GraphFrame(vertices, edges)

    return graph


def graph_summary(graph: GraphFrame) -> None:
    """
    Print summary statistics about a graph.

    Args:
        graph: GraphFrame to summarize
    """
    n_vertices = graph.vertices.count()
    n_edges = graph.edges.count()

    # Calculate density (for undirected graph)
    max_edges = n_vertices * (n_vertices - 1) / 2
    density = n_edges / max_edges if max_edges > 0 else 0

    print("=" * 60)
    print("Graph Summary")
    print("=" * 60)
    print(f"Vertices: {n_vertices:,}")
    print(f"Edges: {n_edges:,}")
    print(f"Density: {density:.6f}")
    print()

    # Degree statistics
    print("Degree Statistics:")
    degrees = graph.degrees
    degree_stats = degrees.agg({
        'degree': 'mean',
        'degree': 'max',
        'degree': 'min'
    }).collect()[0]

    # Get mean, max, min separately
    degree_mean = degrees.selectExpr("avg(degree) as mean").collect()[0]['mean']
    degree_max = degrees.selectExpr("max(degree) as max").collect()[0]['max']
    degree_min = degrees.selectExpr("min(degree) as min").collect()[0]['min']

    print(f"  Mean degree: {degree_mean:.2f}")
    print(f"  Max degree: {degree_max}")
    print(f"  Min degree: {degree_min}")
    print("=" * 60)


def sample_graph(graph: GraphFrame, fraction: float = 0.1, seed: int = 42) -> GraphFrame:
    """
    Sample a subset of vertices and their connecting edges from a graph.

    Args:
        graph: GraphFrame to sample
        fraction: Fraction of vertices to sample (0.0 to 1.0)
        seed: Random seed for reproducibility

    Returns:
        Sampled GraphFrame
    """
    # Sample vertices
    sampled_vertices = graph.vertices.sample(withReplacement=False, fraction=fraction, seed=seed)

    # Get edges where both endpoints are in sampled vertices
    sampled_vertex_ids = sampled_vertices.select("id").rdd.flatMap(lambda x: x).collect()

    sampled_edges = graph.edges.filter(
        (graph.edges.src.isin(sampled_vertex_ids)) &
        (graph.edges.dst.isin(sampled_vertex_ids))
    )

    return GraphFrame(sampled_vertices, sampled_edges)


def convert_to_networkx(graph: GraphFrame, max_nodes: int = 500) -> nx.Graph:
    """
    Convert a GraphFrame to NetworkX graph for visualization.

    Args:
        graph: GraphFrame to convert
        max_nodes: Maximum number of nodes to include (samples if exceeded)

    Returns:
        NetworkX Graph object
    """
    # Sample if graph is too large
    n_vertices = graph.vertices.count()

    if n_vertices > max_nodes:
        fraction = max_nodes / n_vertices
        graph = sample_graph(graph, fraction=fraction)
        print(f"Graph too large ({n_vertices} nodes). Sampled {max_nodes} nodes for visualization.")

    # Collect vertices and edges
    vertices = graph.vertices.select("id").collect()
    edges = graph.edges.select("src", "dst").collect()

    # Create NetworkX graph
    G = nx.Graph()

    # Add nodes
    for row in vertices:
        G.add_node(row['id'])

    # Add edges
    for row in edges:
        G.add_edge(row['src'], row['dst'])

    return G


def validate_graph(graph: GraphFrame) -> dict:
    """
    Validate graph properties and check for common issues.

    Args:
        graph: GraphFrame to validate

    Returns:
        Dictionary with validation results
    """
    results = {
        'valid': True,
        'issues': [],
        'warnings': []
    }

    # Check for self-loops
    self_loops = graph.edges.filter(graph.edges.src == graph.edges.dst).count()
    if self_loops > 0:
        results['warnings'].append(f"Found {self_loops} self-loops")

    # Check for isolated vertices (degree 0)
    degrees = graph.degrees
    isolated = degrees.filter(degrees.degree == 0).count()
    if isolated > 0:
        results['warnings'].append(f"Found {isolated} isolated vertices")

    # Check if all edge endpoints exist in vertices
    vertex_ids = set(graph.vertices.select("id").rdd.flatMap(lambda x: x).collect())
    edges_data = graph.edges.select("src", "dst").collect()

    missing_src = []
    missing_dst = []

    for edge in edges_data:
        if edge['src'] not in vertex_ids:
            missing_src.append(edge['src'])
        if edge['dst'] not in vertex_ids:
            missing_dst.append(edge['dst'])

    if missing_src:
        results['valid'] = False
        results['issues'].append(f"Found {len(missing_src)} edges with missing source vertices")

    if missing_dst:
        results['valid'] = False
        results['issues'].append(f"Found {len(missing_dst)} edges with missing destination vertices")

    return results


def calculate_degree_stats(graph: GraphFrame) -> dict:
    """
    Calculate detailed degree distribution statistics.

    Args:
        graph: GraphFrame to analyze

    Returns:
        Dictionary with degree statistics
    """
    degrees = graph.degrees.toPandas()

    stats = {
        'mean': degrees['degree'].mean(),
        'median': degrees['degree'].median(),
        'std': degrees['degree'].std(),
        'min': degrees['degree'].min(),
        'max': degrees['degree'].max(),
        'percentile_25': degrees['degree'].quantile(0.25),
        'percentile_75': degrees['degree'].quantile(0.75),
        'percentile_90': degrees['degree'].quantile(0.90),
        'percentile_95': degrees['degree'].quantile(0.95)
    }

    return stats


def print_sample_vertices(graph: GraphFrame, n: int = 5) -> None:
    """
    Print a sample of vertices from the graph.

    Args:
        graph: GraphFrame
        n: Number of vertices to display
    """
    print(f"\nSample vertices (first {n}):")
    print("-" * 60)
    graph.vertices.show(n, truncate=False)


def print_sample_edges(graph: GraphFrame, n: int = 5) -> None:
    """
    Print a sample of edges from the graph.

    Args:
        graph: GraphFrame
        n: Number of edges to display
    """
    print(f"\nSample edges (first {n}):")
    print("-" * 60)
    graph.edges.show(n, truncate=False)


def get_high_degree_vertices(graph: GraphFrame, top_n: int = 10):
    """
    Get vertices with highest degrees.

    Args:
        graph: GraphFrame
        top_n: Number of top vertices to return

    Returns:
        DataFrame with top vertices by degree
    """
    degrees = graph.degrees
    top_vertices = degrees.orderBy(degrees.degree.desc()).limit(top_n)

    # Join with vertex attributes
    result = top_vertices.join(graph.vertices, "id")

    return result


def get_subgraph(graph: GraphFrame, vertex_ids: list) -> GraphFrame:
    """
    Extract a subgraph containing only specified vertices and their edges.

    Args:
        graph: Original GraphFrame
        vertex_ids: List of vertex IDs to include

    Returns:
        Subgraph GraphFrame
    """
    # Filter vertices
    subgraph_vertices = graph.vertices.filter(graph.vertices.id.isin(vertex_ids))

    # Filter edges (both endpoints must be in vertex_ids)
    subgraph_edges = graph.edges.filter(
        (graph.edges.src.isin(vertex_ids)) &
        (graph.edges.dst.isin(vertex_ids))
    )

    return GraphFrame(subgraph_vertices, subgraph_edges)
