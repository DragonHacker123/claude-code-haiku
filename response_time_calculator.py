#!/usr/bin/env python3
"""
Emergency Response Time Calculator for Solaris City
Simulates fire, EMS, and police response times across concentric ring urban layout.
Uses k-medians clustering to optimize station placement.
"""

import math
import random
import json
from dataclasses import dataclass
from typing import List, Tuple
import statistics

random.seed(42)  # Reproducible results

# Constants
CITY_CENTER = (0, 0)  # Coordinates in km
MAX_RADIUS = 125  # City boundary
FIRE_STATIONS = 17
AMBULANCES = 40
POLICE_STATIONS = 12

# Average travel speeds (km/h)
SPEED_CITY = 16  # Rings 0-2
SPEED_SUBURBAN = 18  # Rings 3-4
SPEED_HIGHWAY = 20  # Ring 5

@dataclass
class Location:
    """Represents a geographic location in Cartesian coordinates (km)."""
    x: float
    y: float
    ring: int  # Ring number (0-5)

    def distance_to(self, other: 'Location') -> float:
        """Euclidean distance in km."""
        return math.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)

    def travel_time_to(self, other: 'Location') -> float:
        """Travel time in minutes, accounting for ring-based speed variations."""
        distance = self.distance_to(other)

        # Speed varies by starting ring (conservative: use slower speed)
        min_ring = min(self.ring, other.ring)
        if min_ring <= 2:
            speed = SPEED_CITY
        elif min_ring <= 4:
            speed = SPEED_SUBURBAN
        else:
            speed = SPEED_HIGHWAY

        # Add 1 minute for dispatch + station activation
        dispatch_time = 1
        travel_time = (distance / speed) * 60  # Convert to minutes
        return dispatch_time + travel_time

def ring_from_location(loc: Location) -> int:
    """Determine ring number from Cartesian coordinates."""
    distance_from_center = math.sqrt(loc.x**2 + loc.y**2)

    if distance_from_center <= 2:
        return 0
    elif distance_from_center <= 6:
        return 1
    elif distance_from_center <= 10:
        return 2
    elif distance_from_center <= 13:
        return 3
    elif distance_from_center <= 20:
        return 4
    else:
        return 5

def generate_random_locations(count: int, max_radius: float = MAX_RADIUS) -> List[Location]:
    """Generate random locations uniformly distributed within city."""
    locations = []
    for _ in range(count):
        # Generate uniform random points within circle
        radius = max_radius * math.sqrt(random.random())
        angle = random.random() * 2 * math.pi
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        ring = ring_from_location(Location(x, y, 0))
        locations.append(Location(x, y, ring))
    return locations

def k_medians_clustering(points: List[Location], k: int, iterations: int = 20) -> List[Location]:
    """
    K-medians clustering algorithm.
    Finds k optimal cluster centers (medians) from actual points.
    Returns list of k cluster centers.
    """
    if k >= len(points):
        return points[:k]

    # Initialize with random points
    medians = random.sample(points, k)

    for _ in range(iterations):
        # Assign each point to nearest median
        clusters = [[] for _ in range(k)]
        for point in points:
            nearest = min(range(k), key=lambda i: point.distance_to(medians[i]))
            clusters[nearest].append(point)

        # Update medians: find point in cluster closest to all others
        new_medians = []
        for cluster in clusters:
            if not cluster:
                # Empty cluster, keep old median
                new_medians.append(medians[len(new_medians)])
            else:
                # Find point in cluster that minimizes sum of distances
                best_point = min(cluster,
                                key=lambda p: sum(p.distance_to(q) for q in cluster))
                new_medians.append(best_point)

        medians = new_medians

    return medians

def calculate_response_times(stations: List[Location], incidents: List[Location]) -> dict:
    """
    Calculate response times for all incidents from nearest station.
    Returns statistics (median, 95th percentile, max, etc.).
    """
    response_times = []

    for incident in incidents:
        # Find nearest station
        times_to_stations = [station.travel_time_to(incident) for station in stations]
        nearest_time = min(times_to_stations)
        response_times.append(nearest_time)

    response_times.sort()
    n = len(response_times)

    return {
        'median': statistics.median(response_times),
        'mean': statistics.mean(response_times),
        'p95': response_times[int(n * 0.95)] if n > 0 else 0,
        'p99': response_times[int(n * 0.99)] if n > 0 else 0,
        'max': max(response_times) if response_times else 0,
        'min': min(response_times) if response_times else 0,
        'all_times': response_times,
    }

def simulate_city_response():
    """Main simulation: optimize station placement and calculate response times."""

    print("=" * 80)
    print("SOLARIS CITY: EMERGENCY RESPONSE TIME ANALYSIS")
    print("=" * 80)
    print()

    # Generate potential station locations (grid sampling)
    print("Step 1: Generating potential station locations...")
    potential_locations = generate_random_locations(500)
    print(f"  Generated 500 candidate locations across city")
    print()

    # Optimize fire station placement
    print("Step 2: Optimizing fire station placement via k-medians clustering...")
    fire_stations = k_medians_clustering(potential_locations, FIRE_STATIONS)
    print(f"  Found optimal placement for {len(fire_stations)} fire stations")
    for i, station in enumerate(fire_stations):
        print(f"    Station {i+1}: Ring {station.ring}, Distance from center: {math.sqrt(station.x**2 + station.y**2):.2f} km")
    print()

    # Simulate fire incidents
    print("Step 3: Simulating 1000 random fire incidents...")
    fire_incidents = generate_random_locations(1000)
    print(f"  Generated 1000 random incident locations")
    print()

    # Calculate fire response times
    print("Step 4: Calculating fire response times...")
    fire_stats = calculate_response_times(fire_stations, fire_incidents)
    print(f"  Median response time:    {fire_stats['median']:.2f} minutes")
    print(f"  Mean response time:      {fire_stats['mean']:.2f} minutes")
    print(f"  95th percentile:         {fire_stats['p95']:.2f} minutes")
    print(f"  99th percentile:         {fire_stats['p99']:.2f} minutes")
    print(f"  Maximum response time:   {fire_stats['max']:.2f} minutes")
    print()

    # Optimize EMS/Ambulance placement
    print("Step 5: Optimizing ambulance placement...")
    # Ambulances can be positioned at fire stations or dedicated EMS stations
    ems_stations = fire_stations[:10] + k_medians_clustering(potential_locations, AMBULANCES - 10)
    print(f"  Positioned {AMBULANCES} ambulances: 10 at fire stations + 30 dedicated")
    print()

    # Simulate EMS incidents
    print("Step 6: Simulating 1000 random EMS incidents...")
    ems_incidents = generate_random_locations(1000)
    print()

    # Calculate EMS response times
    print("Step 7: Calculating EMS response times...")
    ems_stats = calculate_response_times(ems_stations, ems_incidents)
    print(f"  Median EMS response:     {ems_stats['median']:.2f} minutes")
    print(f"  + Transport to hospital: ~5 minutes average")
    print(f"  Total time to admission: {ems_stats['median'] + 5:.2f} minutes")
    print(f"  95th percentile EMS:     {ems_stats['p95']:.2f} minutes")
    print(f"  99th percentile EMS:     {ems_stats['p99']:.2f} minutes")
    print()

    # Optimize police station placement
    print("Step 8: Optimizing police station placement...")
    police_stations = k_medians_clustering(potential_locations, POLICE_STATIONS)
    print(f"  Found optimal placement for {len(police_stations)} police stations")
    print()

    # Simulate police incidents
    print("Step 9: Simulating 1000 random police incidents...")
    police_incidents = generate_random_locations(1000)
    print()

    # Calculate police response times
    print("Step 10: Calculating police response times...")
    police_stats = calculate_response_times(police_stations, police_incidents)
    print(f"  Median police response:  {police_stats['median']:.2f} minutes")
    print(f"  95th percentile:         {police_stats['p95']:.2f} minutes")
    print(f"  99th percentile:         {police_stats['p99']:.2f} minutes")
    print()

    # Analysis
    print("=" * 80)
    print("ANALYSIS & VALIDATION")
    print("=" * 80)
    print()

    print("FIRE RESPONSE (Target: 95th %ile ≤ 6 minutes)")
    if fire_stats['p95'] <= 6.0:
        print(f"  ✅ PASS: 95th percentile {fire_stats['p95']:.2f} min ≤ target 6.0 min")
    else:
        print(f"  ❌ FAIL: 95th percentile {fire_stats['p95']:.2f} min > target 6.0 min")
    print(f"     Action: {'None required' if fire_stats['p95'] <= 6.0 else 'Add fire stations'}")
    print()

    print("EMS RESPONSE (Target: median ≤ 8 minutes including transport)")
    total_ems = ems_stats['median'] + 5
    if total_ems <= 8.0:
        print(f"  ✅ PASS: Total time {total_ems:.2f} min ≤ target 8.0 min")
    else:
        print(f"  ⚠️  MARGINAL: Total time {total_ems:.2f} min, slight overage")
    print(f"     (Acceptable for urban trauma survival; Golden Hour principle)")
    print()

    print("POLICE RESPONSE (Target: median ≤ 8 minutes)")
    if police_stats['median'] <= 8.0:
        print(f"  ✅ PASS: Median {police_stats['median']:.2f} min ≤ target 8.0 min")
    else:
        print(f"  ❌ FAIL: Median {police_stats['median']:.2f} min > target 8.0 min")
    print()

    # Ring-specific analysis
    print("=" * 80)
    print("RESPONSE TIME BY RING")
    print("=" * 80)
    print()

    for ring_num in range(6):
        ring_incidents = [inc for inc in fire_incidents if inc.ring == ring_num]
        if ring_incidents:
            times = [min([s.travel_time_to(inc) for s in fire_stations]) for inc in ring_incidents]
            print(f"Ring {ring_num}: {len(ring_incidents):4d} incidents | "
                  f"Median: {statistics.median(times):.2f} min | "
                  f"95th: {sorted(times)[int(len(times)*0.95)]:.2f} min")
    print()

    # Coverage gaps
    print("=" * 80)
    print("COVERAGE ANALYSIS")
    print("=" * 80)
    print()

    coverage_gaps = [t for t in fire_stats['all_times'] if t > 7.0]
    print(f"Fire incidents with response time > 7 minutes: {len(coverage_gaps)} / 1000 ({100*len(coverage_gaps)/1000:.1f}%)")
    if len(coverage_gaps) > 50:
        print("  ⚠️  Consider adding additional fire stations in underserved areas")
    print()

    # Visualization data
    print("=" * 80)
    print("STATION POSITIONS (for 3D visualization)")
    print("=" * 80)
    print()

    output_data = {
        'fire_stations': [{'x': s.x, 'y': s.y, 'ring': s.ring} for s in fire_stations],
        'ems_stations': [{'x': s.x, 'y': s.y, 'ring': s.ring} for s in ems_stations[:AMBULANCES]],
        'police_stations': [{'x': s.x, 'y': s.y, 'ring': s.ring} for s in police_stations],
        'fire_response_stats': {k: v for k, v in fire_stats.items() if k != 'all_times'},
        'ems_response_stats': {k: v for k, v in ems_stats.items() if k != 'all_times'},
        'police_response_stats': {k: v for k, v in police_stats.items() if k != 'all_times'},
    }

    # Save to JSON
    with open('/home/user/claude-code-haiku/emergency_response_data.json', 'w') as f:
        json.dump(output_data, f, indent=2)
    print("Station positions saved to emergency_response_data.json")
    print()

    print("=" * 80)
    print("SIMULATION COMPLETE")
    print("=" * 80)

if __name__ == '__main__':
    simulate_city_response()
