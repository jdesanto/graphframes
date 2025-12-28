"""
Visualization utilities for graph analytics results.

This module provides plotting functions for:
- Degree distributions
- PageRank results
- Component sizes
- Network visualizations
"""

import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
import plotly.graph_objects as go
import pandas as pd
from typing import Optional


# Set style for matplotlib
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)


def plot_degree_distribution(degrees_df: pd.DataFrame, title: str = "Degree Distribution") -> None:
    """
    Plot histogram of degree distribution.

    Args:
        degrees_df: Pandas DataFrame with 'degree' column
        title: Plot title
    """
    plt.figure(figsize=(10, 6))

    plt.hist(degrees_df['degree'], bins=30, edgecolor='black', alpha=0.7)
    plt.xlabel('Degree', fontsize=12)
    plt.ylabel('Frequency', fontsize=12)
    plt.title(title, fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3)

    # Add statistics text
    mean_deg = degrees_df['degree'].mean()
    median_deg = degrees_df['degree'].median()
    max_deg = degrees_df['degree'].max()

    stats_text = f'Mean: {mean_deg:.2f}\nMedian: {median_deg:.1f}\nMax: {max_deg}'
    plt.text(0.70, 0.95, stats_text,
             transform=plt.gca().transAxes,
             fontsize=10,
             verticalalignment='top',
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    plt.tight_layout()
    plt.show()


def plot_pagerank_results(pagerank_df: pd.DataFrame,
                          top_n: int = 10,
                          title: str = "Top Nodes by PageRank",
                          id_col: str = 'id',
                          pagerank_col: str = 'pagerank',
                          label_col: Optional[str] = None) -> None:
    """
    Plot bar chart of top PageRank scores.

    Args:
        pagerank_df: Pandas DataFrame with PageRank results
        top_n: Number of top nodes to display
        title: Plot title
        id_col: Column name for node IDs
        pagerank_col: Column name for PageRank scores
        label_col: Optional column for better labels (e.g., 'name', 'title')
    """
    # Get top N
    top_df = pagerank_df.nlargest(top_n, pagerank_col)

    # Use label column if provided, otherwise use ID
    if label_col and label_col in top_df.columns:
        labels = top_df[label_col]
        # Truncate long labels
        labels = [str(label)[:40] + '...' if len(str(label)) > 40 else str(label)
                 for label in labels]
    else:
        labels = top_df[id_col]

    plt.figure(figsize=(12, 6))

    bars = plt.barh(range(len(top_df)), top_df[pagerank_col], alpha=0.8)

    # Color bars in gradient
    colors = plt.cm.viridis(range(len(top_df)))
    for bar, color in zip(bars, colors):
        bar.set_color(color)

    plt.yticks(range(len(top_df)), labels)
    plt.xlabel('PageRank Score', fontsize=12)
    plt.ylabel('Node', fontsize=12)
    plt.title(title, fontsize=14, fontweight='bold')
    plt.gca().invert_yaxis()  # Highest score at top

    plt.tight_layout()
    plt.show()


def plot_component_sizes(components_df: pd.DataFrame,
                        title: str = "Connected Component Sizes",
                        max_components: int = 20) -> None:
    """
    Plot distribution of connected component sizes.

    Args:
        components_df: Pandas DataFrame with 'component' column
        title: Plot title
        max_components: Maximum number of components to show individually
    """
    # Count vertices per component
    component_sizes = components_df['component'].value_counts().sort_values(ascending=False)

    n_components = len(component_sizes)

    plt.figure(figsize=(12, 6))

    if n_components <= max_components:
        # Show all components
        plt.bar(range(len(component_sizes)), component_sizes.values, alpha=0.7, edgecolor='black')
        plt.xlabel('Component Rank', fontsize=12)
    else:
        # Show top components
        top_components = component_sizes[:max_components]
        plt.bar(range(len(top_components)), top_components.values, alpha=0.7, edgecolor='black')
        plt.xlabel(f'Component Rank (top {max_components} of {n_components})', fontsize=12)

    plt.ylabel('Number of Vertices', fontsize=12)
    plt.title(title, fontsize=14, fontweight='bold')
    plt.yscale('log')  # Log scale often better for component sizes
    plt.grid(True, alpha=0.3, axis='y')

    # Add statistics
    largest = component_sizes.iloc[0]
    total_vertices = component_sizes.sum()
    stats_text = f'Total components: {n_components}\nLargest: {largest} ({largest/total_vertices*100:.1f}%)\nTotal vertices: {total_vertices}'

    plt.text(0.70, 0.95, stats_text,
             transform=plt.gca().transAxes,
             fontsize=10,
             verticalalignment='top',
             bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.5))

    plt.tight_layout()
    plt.show()


def visualize_subgraph(graph_nx: nx.Graph,
                       title: str = "Graph Visualization",
                       node_size: int = 300,
                       figsize: tuple = (12, 10)) -> None:
    """
    Visualize a NetworkX graph using spring layout.

    Args:
        graph_nx: NetworkX Graph object
        title: Plot title
        node_size: Size of nodes
        figsize: Figure size tuple
    """
    plt.figure(figsize=figsize)

    # Use spring layout for positioning
    pos = nx.spring_layout(graph_nx, k=0.5, iterations=50, seed=42)

    # Calculate node degrees for sizing
    degrees = dict(graph_nx.degree())
    node_sizes = [degrees[node] * node_size for node in graph_nx.nodes()]

    # Draw the graph
    nx.draw_networkx_nodes(graph_nx, pos,
                          node_size=node_sizes,
                          node_color=list(degrees.values()),
                          cmap='viridis',
                          alpha=0.8)

    nx.draw_networkx_edges(graph_nx, pos, alpha=0.2, width=1.0)

    # Draw labels for small graphs
    if len(graph_nx.nodes()) <= 50:
        nx.draw_networkx_labels(graph_nx, pos, font_size=8)

    plt.title(title, fontsize=14, fontweight='bold')
    plt.axis('off')
    plt.tight_layout()
    plt.show()


def create_interactive_network(graph_nx: nx.Graph,
                               title: str = "Interactive Network Visualization") -> go.Figure:
    """
    Create an interactive network visualization using Plotly.

    Args:
        graph_nx: NetworkX Graph object (should be relatively small, < 500 nodes)
        title: Plot title

    Returns:
        Plotly Figure object
    """
    # Calculate layout
    pos = nx.spring_layout(graph_nx, k=0.5, iterations=50, seed=42)

    # Create edge traces
    edge_x = []
    edge_y = []

    for edge in graph_nx.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=0.5, color='#888'),
        hoverinfo='none',
        mode='lines')

    # Create node traces
    node_x = []
    node_y = []
    node_text = []
    node_degree = []

    for node in graph_nx.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        degree = graph_nx.degree(node)
        node_degree.append(degree)
        node_text.append(f'{node}<br>Degree: {degree}')

    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode='markers',
        hoverinfo='text',
        text=node_text,
        marker=dict(
            showscale=True,
            colorscale='Viridis',
            size=[d * 3 + 5 for d in node_degree],
            color=node_degree,
            colorbar=dict(
                thickness=15,
                title='Node Degree',
                xanchor='left',
                titleside='right'
            ),
            line=dict(width=1, color='white')
        ))

    # Create figure
    fig = go.Figure(data=[edge_trace, node_trace],
                   layout=go.Layout(
                       title=title,
                       titlefont=dict(size=16),
                       showlegend=False,
                       hovermode='closest',
                       margin=dict(b=0, l=0, r=0, t=40),
                       xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                       yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                       plot_bgcolor='white'
                   ))

    return fig


def plot_triangle_count(triangle_df: pd.DataFrame,
                        title: str = "Triangle Count Distribution",
                        bins: int = 30) -> None:
    """
    Plot distribution of triangle counts.

    Args:
        triangle_df: Pandas DataFrame with 'count' column
        title: Plot title
        bins: Number of histogram bins
    """
    plt.figure(figsize=(10, 6))

    plt.hist(triangle_df['count'], bins=bins, edgecolor='black', alpha=0.7, color='coral')
    plt.xlabel('Number of Triangles', fontsize=12)
    plt.ylabel('Frequency', fontsize=12)
    plt.title(title, fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3)

    # Add statistics
    mean_triangles = triangle_df['count'].mean()
    median_triangles = triangle_df['count'].median()
    max_triangles = triangle_df['count'].max()

    stats_text = f'Mean: {mean_triangles:.2f}\nMedian: {median_triangles:.1f}\nMax: {max_triangles}'
    plt.text(0.70, 0.95, stats_text,
             transform=plt.gca().transAxes,
             fontsize=10,
             verticalalignment='top',
             bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.5))

    plt.tight_layout()
    plt.show()


def plot_path_lengths(paths_df: pd.DataFrame,
                     title: str = "Shortest Path Length Distribution") -> None:
    """
    Plot distribution of shortest path lengths.

    Args:
        paths_df: Pandas DataFrame with path distance/length column
        title: Plot title
    """
    # Assuming the dataframe has a 'distance' column
    distance_col = 'distance' if 'distance' in paths_df.columns else paths_df.columns[-1]

    plt.figure(figsize=(10, 6))

    path_lengths = paths_df[distance_col].value_counts().sort_index()

    plt.bar(path_lengths.index, path_lengths.values, alpha=0.7, edgecolor='black', color='skyblue')
    plt.xlabel('Path Length', fontsize=12)
    plt.ylabel('Number of Paths', fontsize=12)
    plt.title(title, fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    plt.show()


def plot_comparison(data: dict, title: str = "Metric Comparison", ylabel: str = "Value") -> None:
    """
    Plot comparison of metrics across different categories.

    Args:
        data: Dictionary mapping category names to values
        title: Plot title
        ylabel: Y-axis label
    """
    plt.figure(figsize=(10, 6))

    categories = list(data.keys())
    values = list(data.values())

    bars = plt.bar(categories, values, alpha=0.7, edgecolor='black')

    # Color bars differently
    colors = plt.cm.Set3(range(len(categories)))
    for bar, color in zip(bars, colors):
        bar.set_color(color)

    plt.xlabel('Category', fontsize=12)
    plt.ylabel(ylabel, fontsize=12)
    plt.title(title, fontsize=14, fontweight='bold')
    plt.xticks(rotation=45, ha='right')
    plt.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    plt.show()
