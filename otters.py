import gurobipy as gp
from gurobipy import GRB
from driving import load_driving_time
from flying import load_flight_time

MAX_DAYS = 7
MAX_HOURS = 24 * MAX_DAYS
MAX_TRIPS = 7
VISIT = 24
MODES = ["drive", "fly"] # TODO: train

labels = [
    "Chicago",
    "Seattle Aquarium",
    "Point Defiance Zoo & Aquarium",
    "Oregon Zoo",
    "Oregon Coast Aquarium",
    "Monterey Bay Aquarium",
    "Aquarium of the Pacific",
    "SeaWorld San Diego",
    "Detroit Zoo",
    "Cincinnati Zoo",
    "New York Aquarium",
    "Georgia Aquarium",
    "Minnesota Zoo", # need to check
    "Pittsburgh Zoo & Aquarium",
]

coords = {
    "Chicago": (41.8676, -87.6140),
    "Seattle Aquarium": (47.6074, -122.3430),
    "Point Defiance Zoo & Aquarium": (47.3050, -122.5217),
    "Oregon Zoo": (45.5093, -122.7163),
    "Oregon Coast Aquarium": (44.6177, -124.0472),
    "Monterey Bay Aquarium": (36.6183, -121.9018),
    "Aquarium of the Pacific": (33.7629, -118.1970),
    "SeaWorld San Diego": (32.7644, -117.2255),
    "Detroit Zoo": (42.4769, -83.1490),
    "Cincinnati Zoo": (39.1458, -84.5086),
    "New York Aquarium": (40.5742, -73.9751),
    "Georgia Aquarium": (33.7634, -84.3951),
    "Minnesota Zoo": (44.7686, -93.1988),
    "Pittsburgh Zoo & Aquarium": (40.484, -79.918),
}

def load_data(labels, coords):
    time = {}
    cost = {}

    driving_time, driving_cost = load_driving_time(labels, coords)
    flight_time, flight_cost = load_flight_time()

    for i in range(len(labels)):
        for j in range(len(labels)):
            if i == j:
                continue
            time[i,j,"drive"] = driving_time[i][j]
            cost[i,j,"drive"] = driving_cost[i][j]
            
            # only fly from/to Chicago
            # TODO: allow from/to anywhere
            if i == 0 or j == 0:
                time[i,j,"fly"] = flight_time[max(i,j)]
                cost[i,j,"fly"] = flight_cost[max(i,j)]
            else:
                time[i,j,"fly"] = 1e9
                cost[i,j,"fly"] = 1e9
                
    return time, cost


def model(labels, coords):
    N = len(labels)
    V = range(N)
    time, cost = load_data(labels, coords)
    
    model = gp.Model()

    # x[i,j,m,k]: travel i->j in trip k using mode m
    x = model.addVars(N, N, MODES, MAX_TRIPS, vtype=GRB.BINARY)

    # y[i,k]: node i in trip k
    y = model.addVars(N, MAX_TRIPS, vtype=GRB.BINARY)

    # trip used
    z = model.addVars(MAX_TRIPS, vtype=GRB.BINARY)

    # MTZ ordering per trip
    u = model.addVars(N, MAX_TRIPS, vtype=GRB.CONTINUOUS)

    # objective
    model.setObjective(
        gp.quicksum(cost[i,j,m]*x[i,j,m,k]
                    for i in V for j in V for m in MODES for k in range(MAX_TRIPS) if i!=j)
        + 1000 * gp.quicksum(z[k] for k in range(MAX_TRIPS)),
        GRB.MINIMIZE
    )

    # each zoo visited exactly once
    for i in V:
        if i == 0:
            continue
        model.addConstr(gp.quicksum(y[i,k] for k in range(MAX_TRIPS)) == 1)

    # nodes only in active trips
    for i in V:
        for k in range(MAX_TRIPS):
            model.addConstr(y[i,k] <= z[k])

    # flow per trip
    for k in range(MAX_TRIPS):
        for i in V:
            model.addConstr(
                gp.quicksum(x[i,j,m,k] for j in V for m in MODES if j!=i)
                ==
                gp.quicksum(x[j,i,m,k] for j in V for m in MODES if j!=i)
            )

    # link x and y
    for k in range(MAX_TRIPS):
        for i in V:
            for j in V:
                if i != j:
                    model.addConstr(
                        gp.quicksum(x[i,j,m,k] for m in MODES) <= y[i,k]
                    )
                    model.addConstr(
                        gp.quicksum(x[i,j,m,k] for m in MODES) <= y[j,k]
                    )

    # each node has one outgoing edge (if assigned)
    for k in range(MAX_TRIPS):
        for i in V:
            if i == 0:
                continue
            model.addConstr(
                gp.quicksum(x[i,j,m,k] for j in V for m in MODES if j!=i)
                == y[i,k]
            )

    # Chicago degree = 2 if trip active
    for k in range(MAX_TRIPS):
        model.addConstr(
            gp.quicksum(x[0,j,m,k] for j in V for m in MODES if j!=0) == z[k]
        )
        model.addConstr(
            gp.quicksum(x[i,0,m,k] for i in V for m in MODES if i!=0) == z[k]
        )

    # MTZ per trip
    for k in range(MAX_TRIPS):
        for i in V:
            for j in V:
                if i != j and i != 0 and j != 0:
                    model.addConstr(
                        u[i,k] - u[j,k] + N * gp.quicksum(x[i,j,m,k] for m in MODES)
                        <= N - 1
                    )

    # trip duration
    for k in range(MAX_TRIPS):
        model.addConstr(
            gp.quicksum(
                (time[i,j,m] + VISIT) * x[i,j,m,k]
                for i in V for j in V for m in MODES if i != j
            ) <= MAX_HOURS
        )

    model.optimize()

    if model.status != GRB.OPTIMAL:
        return None

    trips = []
    total_cost = model.objVal

    for k in range(MAX_TRIPS):
        if z[k].X < 0.5:
            continue

        next_node = {}
        mode_used = {}

        for i in V:
            for j in V:
                for m in MODES:
                    if i != j and x[i,j,m,k].X > 0.5:
                        next_node[i] = j
                        mode_used[(i,j)] = m

        route = [0]
        cur = 0

        while True:
            if cur not in next_node:
                break
            nxt = next_node[cur]
            route.append(nxt)
            cur = nxt
            if cur == 0:
                break

        trip_edges = []
        for i in range(len(route)-1):
            a = route[i]
            b = route[i+1]
            m = mode_used[(a,b)]
            trip_edges.append((labels[a], labels[b], m))

        trips.append(trip_edges)

    return total_cost, trips

def main():
    total_cost, trips = model(labels, coords)

    print(f"Total cost: {total_cost}")
    for i, trip in enumerate(trips):
        print(f"Trip {i+1}:")
        for edge in trip:
            print(f"  {edge[0]} -> {edge[1]} ({edge[2]})")

if __name__ == "__main__":
    main()