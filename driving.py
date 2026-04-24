import math

def haversine(a, b):
    R = 6371
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    x = (math.sin(dlat/2) ** 2) + math.cos(lat1) * math.cos(lat2) * (math.sin(dlon/2) ** 2)
    return 2 * R * math.asin(math.sqrt(x))

def load_driving_time(labels, coords):
    N = len(labels)
    driving_time = [[0 for _ in range(N)] for _ in range(N)]
    driving_cost = [[0 for _ in range(N)] for _ in range(N)]

    for i in range(len(labels)):
        for j in range(len(labels)):
            if i == j:
                continue
            
            # TODO: more accurate driving time and cost, Google Maps API?
            d = haversine(coords[labels[i]], coords[labels[j]])
            driving_time[i][j] = d / 80
            driving_cost[i][j] = d * 0.2

    return driving_time, driving_cost