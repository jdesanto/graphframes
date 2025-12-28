"""
Data generator for creating synthetic graph datasets.

This module generates three types of graphs:
1. Social Network - Users and friendships
2. Citation Network - Academic papers and citations
3. Transportation Network - Stations and routes
"""

import os
import random
from datetime import datetime, timedelta
from typing import Tuple
import pandas as pd
import numpy as np
from faker import Faker


def generate_social_network(n_users: int = 800, n_friendships: int = 2500, seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate a social network graph with users and friendships.

    Uses preferential attachment and community clustering to create
    a realistic social network structure.

    Args:
        n_users: Number of users to generate
        n_friendships: Number of friendships to generate
        seed: Random seed for reproducibility

    Returns:
        Tuple of (vertices_df, edges_df)
    """
    random.seed(seed)
    np.random.seed(seed)
    fake = Faker()
    Faker.seed(seed)

    print(f"Generating social network: {n_users} users, {n_friendships} friendships...")

    # Define cities for community clustering
    cities = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix",
              "Philadelphia", "San Antonio", "San Diego", "Dallas", "San Jose"]

    occupations = ["Engineer", "Teacher", "Designer", "Manager", "Developer",
                   "Analyst", "Consultant", "Researcher", "Writer", "Artist"]

    # Generate vertices (users)
    users = []
    for i in range(n_users):
        user_id = f"USER_{i:04d}"
        users.append({
            'id': user_id,
            'name': fake.name(),
            'age': random.randint(18, 65),
            'city': random.choice(cities),
            'occupation': random.choice(occupations),
            'joined_date': fake.date_between(start_date='-5y', end_date='today').isoformat()
        })

    vertices_df = pd.DataFrame(users)

    # Generate edges (friendships) with preferential attachment and clustering
    friendships = []
    existing_edges = set()

    # Track degree for preferential attachment
    degrees = {f"USER_{i:04d}": 0 for i in range(n_users)}

    # Create user-city mapping for community clustering
    user_cities = {row['id']: row['city'] for _, row in vertices_df.iterrows()}

    relationship_types = ['friend', 'close_friend', 'acquaintance']

    attempts = 0
    max_attempts = n_friendships * 10

    while len(friendships) < n_friendships and attempts < max_attempts:
        attempts += 1

        # Preferential attachment: higher degree nodes more likely to get new edges
        if len(friendships) < 50:
            # Initial random connections
            src_id = f"USER_{random.randint(0, n_users-1):04d}"
            dst_id = f"USER_{random.randint(0, n_users-1):04d}"
        else:
            # Weighted by degree + community bias
            src_id = random.choice(list(degrees.keys()))

            # 60% chance to connect within same city (community clustering)
            if random.random() < 0.6:
                same_city_users = [uid for uid, city in user_cities.items()
                                 if city == user_cities[src_id] and uid != src_id]
                if same_city_users:
                    dst_id = random.choice(same_city_users)
                else:
                    dst_id = f"USER_{random.randint(0, n_users-1):04d}"
            else:
                # Use preferential attachment
                total_degree = sum(degrees.values()) + n_users  # Add n_users to avoid zero division
                probabilities = [(degrees[uid] + 1) / total_degree for uid in degrees.keys()]
                dst_id = np.random.choice(list(degrees.keys()), p=probabilities)

        # Avoid self-loops and duplicate edges
        if src_id == dst_id:
            continue

        edge_key = tuple(sorted([src_id, dst_id]))
        if edge_key in existing_edges:
            continue

        existing_edges.add(edge_key)

        # Create friendship
        friendships.append({
            'src': src_id,
            'dst': dst_id,
            'relationship': random.choice(relationship_types),
            'since': fake.date_between(start_date='-3y', end_date='today').isoformat(),
            'interaction_score': random.randint(1, 10)
        })

        # Update degrees
        degrees[src_id] += 1
        degrees[dst_id] += 1

    edges_df = pd.DataFrame(friendships)

    print(f"Generated {len(vertices_df)} users and {len(edges_df)} friendships")
    return vertices_df, edges_df


def generate_citation_network(n_papers: int = 1000, n_citations: int = 3500, seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate a citation network graph with academic papers and citations.

    Creates papers with temporal ordering so papers only cite older papers.

    Args:
        n_papers: Number of papers to generate
        n_citations: Number of citations to generate
        seed: Random seed for reproducibility

    Returns:
        Tuple of (vertices_df, edges_df)
    """
    random.seed(seed)
    np.random.seed(seed)
    fake = Faker()
    Faker.seed(seed)

    print(f"Generating citation network: {n_papers} papers, {n_citations} citations...")

    fields = ["Artificial Intelligence", "Machine Learning", "Databases",
              "Computer Networks", "Theory", "Systems"]

    venues = ["ICML", "NeurIPS", "CVPR", "SIGMOD", "VLDB", "SIGCOMM",
              "NSDI", "SOSP", "STOC", "FOCS"]

    citation_contexts = ["background", "methodology", "comparison", "extension"]

    # Generate vertices (papers)
    papers = []
    years = list(range(2010, 2025))

    for i in range(n_papers):
        paper_id = f"PAPER_{i:04d}"
        year = random.choice(years)

        # Generate realistic paper title
        field = random.choice(fields)
        action = random.choice(["Learning", "Improving", "Analyzing", "Understanding",
                               "Optimizing", "Scaling", "Efficient"])
        topic = random.choice(["Neural Networks", "Deep Learning", "Query Processing",
                              "Distributed Systems", "Graph Algorithms", "Optimization"])

        papers.append({
            'id': paper_id,
            'title': f"{action} {topic} for {field}",
            'authors': f"{fake.name()}, {fake.name()}",
            'year': year,
            'venue': random.choice(venues),
            'field': field,
            'citations_count': 0  # Will be updated after creating citations
        })

    vertices_df = pd.DataFrame(papers)
    vertices_df = vertices_df.sort_values('year').reset_index(drop=True)

    # Generate edges (citations) with temporal ordering
    citations = []
    existing_edges = set()
    paper_ids = vertices_df['id'].tolist()
    paper_years = dict(zip(vertices_df['id'], vertices_df['year']))
    paper_fields = dict(zip(vertices_df['id'], vertices_df['field']))

    # Track citation counts
    citation_counts = {pid: 0 for pid in paper_ids}

    attempts = 0
    max_attempts = n_citations * 10

    while len(citations) < n_citations and attempts < max_attempts:
        attempts += 1

        # Select citing paper (newer papers more likely to cite)
        src_idx = random.randint(n_papers // 4, n_papers - 1)  # Bias toward newer papers
        src_id = vertices_df.iloc[src_idx]['id']
        src_year = paper_years[src_id]

        # Select cited paper (must be older, prefer influential papers)
        older_papers = [pid for pid in paper_ids if paper_years[pid] < src_year]

        if not older_papers:
            continue

        # Preferential attachment: papers with more citations more likely to be cited
        # Also bias toward same field (70% chance)
        if random.random() < 0.7:
            same_field_papers = [pid for pid in older_papers
                                if paper_fields[pid] == paper_fields[src_id]]
            candidate_papers = same_field_papers if same_field_papers else older_papers
        else:
            candidate_papers = older_papers

        # Weight by existing citations (preferential attachment)
        weights = [citation_counts[pid] + 1 for pid in candidate_papers]
        total_weight = sum(weights)
        probabilities = [w / total_weight for w in weights]

        dst_id = np.random.choice(candidate_papers, p=probabilities)

        # Avoid duplicate citations
        edge_key = (src_id, dst_id)
        if edge_key in existing_edges:
            continue

        existing_edges.add(edge_key)

        citations.append({
            'src': src_id,
            'dst': dst_id,
            'citation_context': random.choice(citation_contexts)
        })

        citation_counts[dst_id] += 1

    edges_df = pd.DataFrame(citations)

    # Update citation counts in vertices
    vertices_df['citations_count'] = vertices_df['id'].map(citation_counts)

    print(f"Generated {len(vertices_df)} papers and {len(edges_df)} citations")
    return vertices_df, edges_df


def generate_transportation_network(n_stations: int = 250, n_routes: int = 500, seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate a transportation network graph with stations and routes.

    Creates a realistic hub-and-spoke topology with multiple transportation modes.

    Args:
        n_stations: Number of stations to generate
        n_routes: Number of routes to generate (bidirectional)
        seed: Random seed for reproducibility

    Returns:
        Tuple of (vertices_df, edges_df)
    """
    random.seed(seed)
    np.random.seed(seed)
    fake = Faker()
    Faker.seed(seed)

    print(f"Generating transportation network: {n_stations} stations, {n_routes} routes...")

    cities = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix"]
    station_types = ["metro", "train", "bus"]
    route_types = ["metro", "bus", "train"]

    # Generate vertices (stations)
    stations = []

    # Create hub stations (10% of total)
    n_hubs = max(10, n_stations // 10)

    for i in range(n_stations):
        station_id = f"STN_{i:03d}"
        city = random.choice(cities)
        is_hub = i < n_hubs

        # Hubs have more passengers
        if is_hub:
            passengers = random.randint(50000, 100000)
            station_name = f"{city} Central Station {i}"
        else:
            passengers = random.randint(1000, 20000)
            station_name = f"{city} {fake.street_name()} Station"

        # Generate realistic coordinates (rough US bounds)
        lat = random.uniform(25.0, 48.0)
        lon = random.uniform(-125.0, -65.0)

        stations.append({
            'id': station_id,
            'name': station_name,
            'city': city,
            'type': random.choice(station_types),
            'latitude': round(lat, 6),
            'longitude': round(lon, 6),
            'passengers_per_day': passengers
        })

    vertices_df = pd.DataFrame(stations)

    # Generate edges (routes) with hub-and-spoke topology
    routes = []
    existing_edges = set()
    station_ids = vertices_df['id'].tolist()
    hub_ids = station_ids[:n_hubs]

    attempts = 0
    max_attempts = n_routes * 10

    while len(routes) < n_routes and attempts < max_attempts:
        attempts += 1

        # 60% of routes connect to hubs (hub-and-spoke)
        if random.random() < 0.6 and len(hub_ids) > 0:
            src_id = random.choice(station_ids)
            dst_id = random.choice(hub_ids)
        else:
            # Random connections
            src_id = random.choice(station_ids)
            dst_id = random.choice(station_ids)

        # Avoid self-loops
        if src_id == dst_id:
            continue

        # Check for duplicate (undirected graph)
        edge_key = tuple(sorted([src_id, dst_id]))
        if edge_key in existing_edges:
            continue

        existing_edges.add(edge_key)

        # Generate route properties
        distance_km = round(random.uniform(1.0, 50.0), 2)
        travel_time_min = int(distance_km * random.uniform(1.5, 3.0))  # Speed varies
        route_type = random.choice(route_types)

        # Metro has higher frequency
        if route_type == "metro":
            frequency = random.randint(6, 20)
        elif route_type == "bus":
            frequency = random.randint(2, 10)
        else:  # train
            frequency = random.randint(1, 4)

        # Add bidirectional routes
        routes.append({
            'src': src_id,
            'dst': dst_id,
            'route_type': route_type,
            'distance_km': distance_km,
            'travel_time_min': travel_time_min,
            'frequency_per_hour': frequency
        })

        routes.append({
            'src': dst_id,
            'dst': src_id,
            'route_type': route_type,
            'distance_km': distance_km,
            'travel_time_min': travel_time_min,
            'frequency_per_hour': frequency
        })

    edges_df = pd.DataFrame(routes)

    print(f"Generated {len(vertices_df)} stations and {len(edges_df)} routes")
    return vertices_df, edges_df


def save_graph_data(vertices: pd.DataFrame, edges: pd.DataFrame, output_dir: str) -> None:
    """
    Save graph vertices and edges to CSV files.

    Args:
        vertices: Vertices DataFrame
        edges: Edges DataFrame
        output_dir: Directory to save CSV files
    """
    os.makedirs(output_dir, exist_ok=True)

    # Determine file names based on vertex columns
    if 'name' in vertices.columns and 'age' in vertices.columns:
        # Social network
        vertices_file = os.path.join(output_dir, 'users.csv')
        edges_file = os.path.join(output_dir, 'friendships.csv')
    elif 'title' in vertices.columns:
        # Citation network
        vertices_file = os.path.join(output_dir, 'papers.csv')
        edges_file = os.path.join(output_dir, 'citations.csv')
    else:
        # Transportation network
        vertices_file = os.path.join(output_dir, 'stations.csv')
        edges_file = os.path.join(output_dir, 'routes.csv')

    vertices.to_csv(vertices_file, index=False)
    edges.to_csv(edges_file, index=False)

    print(f"Saved vertices to {vertices_file}")
    print(f"Saved edges to {edges_file}")


def generate_all_datasets(base_dir: str = "data", seed: int = 42) -> None:
    """
    Generate all three graph datasets and save to files.

    Args:
        base_dir: Base directory for data files
        seed: Random seed for reproducibility
    """
    print("=" * 60)
    print("Generating all graph datasets...")
    print("=" * 60)
    print()

    # Social network
    print("1. Social Network")
    print("-" * 60)
    vertices, edges = generate_social_network(n_users=800, n_friendships=2500, seed=seed)
    save_graph_data(vertices, edges, os.path.join(base_dir, 'social_network'))
    print()

    # Citation network
    print("2. Citation Network")
    print("-" * 60)
    vertices, edges = generate_citation_network(n_papers=1000, n_citations=3500, seed=seed)
    save_graph_data(vertices, edges, os.path.join(base_dir, 'citation_network'))
    print()

    # Transportation network
    print("3. Transportation Network")
    print("-" * 60)
    vertices, edges = generate_transportation_network(n_stations=250, n_routes=500, seed=seed)
    save_graph_data(vertices, edges, os.path.join(base_dir, 'transportation_network'))
    print()

    print("=" * 60)
    print("All datasets generated successfully!")
    print("=" * 60)


if __name__ == "__main__":
    # Generate all datasets when run as a script
    generate_all_datasets()
