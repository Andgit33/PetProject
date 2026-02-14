import json
import math
import random
import streamlit as st
from src.config import DESTINATIONS_DIR

def infer_budget_level(destination_data):
    """Infer budget level from amenities and description."""
    amenities = destination_data.get("amenities", [])
    description = destination_data.get("description", "").lower()
    
    # Luxury indicators
    luxury_keywords = ["luxury", "resort", "5-star", "exclusive", "premium", "overwater", "villa", "spa"]
    luxury_amenities = ["luxury hotels", "luxury resorts", "spas", "private", "concierge"]
    
    # Budget indicators
    budget_keywords = ["campground", "hostel", "budget", "affordable", "cheap"]
    budget_amenities = ["campgrounds", "hostels", "budget hotels", "camping"]
    
    # Check for luxury
    if any(kw in description for kw in luxury_keywords) or \
       any(any(kw in amenity.lower() for kw in luxury_amenities) for amenity in amenities):
        return "Luxury"
    
    # Check for budget
    if any(kw in description for kw in budget_keywords) or \
       any(any(kw in amenity.lower() for kw in budget_amenities) for amenity in amenities):
        return "Budget-Friendly"
    
    # Default to mid-range
    return "Mid-Range"

@st.cache_data(show_spinner=False)
def get_country_options():
    """Return sorted list of countries present in destination data."""
    countries = set()
    if not DESTINATIONS_DIR.exists():
        return []
    for dest_file in DESTINATIONS_DIR.glob("*.json"):
        try:
            data = json.loads(dest_file.read_text(encoding="utf-8"))
            country = data.get("country")
            if country:
                countries.add(country)
        except (json.JSONDecodeError, OSError):
            continue
    return sorted(countries)

def get_random_query():
    """Return a random travel query."""
    queries = [
        "I want to go hiking in the mountains with scenic views and camping facilities.",
        "A relaxing beach vacation with white sand, clear water, and luxury resorts.",
        "A historic city with museums, art galleries, and good food.",
        "An adventurous trip with kayaking, rock climbing, and outdoor activities.",
        "A family-friendly destination with theme parks and safe swimming areas.",
        "A romantic getaway with secluded spots, fine dining, and beautiful sunsets.",
        "A snowy winter wonderland with skiing and cozy cabins.",
        "A desert adventure with stargazing and camel rides.",
        "A tropical island with snorkeling and scuba diving.",
        "A road trip through small towns with charming architecture and local markets."
    ]
    return random.choice(queries)

def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # Convert decimal degrees to radians 
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a)) 
    r = 6371 # Radius of earth in kilometers. Use 3956 for miles
    return c * r

def find_nearby_destinations(target_dest, all_destinations, max_distance_km=500, max_results=3):
    """
    Find other destinations within max_distance_km of the target destination.
    Returns a sorted list of matches (closest first).
    """
    if target_dest.get('latitude') is None or target_dest.get('longitude') is None:
        return []
    
    target_lat = target_dest['latitude']
    target_lon = target_dest['longitude']
    
    nearby = []
    
    for dest in all_destinations:
        # Skip self
        if dest.get('name') == target_dest.get('name'):
            continue
            
        # Skip if coords missing
        if dest.get('latitude') is None or dest.get('longitude') is None:
            continue
            
        dist = haversine_distance(
            target_lat, target_lon, 
            dest['latitude'], dest['longitude']
        )
        
        if dist <= max_distance_km:
            nearby.append({
                "destination": dest,
                "distance": dist
            })
            
    # Sort by distance
    nearby.sort(key=lambda x: x['distance'])
    
    return nearby[:max_results]

def calculate_bearing(lat1, lon1, lat2, lon2):
    """
    Calculate the bearing between two points.
    """
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - (math.sin(lat1) * math.cos(lat2) * math.cos(dlon))
    initial_bearing = math.atan2(x, y)
    # Convert to degrees and normalize to 0-360
    initial_bearing = math.degrees(initial_bearing)
    bearing = (initial_bearing + 360) % 360
    return bearing

def sort_destinations_by_bearing(center_dest, destinations):
    """
    Sort destinations counter-clockwise around a central point.
    """
    if not destinations:
        return []
    
    # Use the main destination as the center reference
    center_lat = center_dest['latitude']
    center_lon = center_dest['longitude']
    
    # Calculate bearing for each destination relative to center
    dest_with_bearing = []
    for d in destinations:
        dest_data = d.get('destination', d) # Handle both wrapped and raw formats
        lat = dest_data.get('latitude')
        lon = dest_data.get('longitude')
        
        if lat is None or lon is None:
            continue
            
        bearing = calculate_bearing(center_lat, center_lon, lat, lon)
        dest_with_bearing.append((d, bearing))
    
    # Sort by bearing
    dest_with_bearing.sort(key=lambda x: x[1])
    
    return [x[0] for x in dest_with_bearing]
