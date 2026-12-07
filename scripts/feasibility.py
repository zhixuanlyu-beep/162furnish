"""R03 option search. All hardware, inset and end-unit variants are conditional."""

import math

from audit import max_width, operation_boxes, route_blockers, scenario_inputs
from geometry import inside_sector, movement_boxes, overlap, segment_hits
from search import RowSearch


def route_result(route, unit, cap, inputs):
    blockers = route_blockers(route, route["target_mm"]/unit, *inputs)
    width = max_width(route, *inputs, cap/unit)*unit
    return {"width_mm": int(width//5)*5, "blockers": blockers}


def portal_case(model, portals, row):
    """Change only effective encroachment inside the original opening span."""
    by_id = {door["id"]: door for door in model["openings"]}
    overrides = {}
    inset = row["inset_units"] + row["jamb_uncertainty_mm_per_side"]/row["unit_mm"]
    for key in portals:
        door = by_id[key]
        start, finish = door["span"]
        axis = 0 if start[1] == finish[1] else 1
        low, high = sorted((start[axis],finish[axis]))
        remaining = high-low-2*inset
        if remaining <= 0:
            raise ValueError(f"{key}: proposed clear opening is empty")
        threshold = door["threshold"][:]
        threshold[axis] = low+inset
        threshold[axis+2] = remaining
        overrides[key] = {
            "threshold":threshold, "aperture_units":remaining, "angle_deg":row["angle_deg"],
            "leaf_padding_units":row["leaf_padding_units"],
        }
    return {"door_overrides":overrides}


def search_local(parts, config, unit, inputs, upper_mm=None):
    ceiling = config["search_ceiling_mm"] if upper_mm is None else min(config["search_ceiling_mm"],upper_mm)
    increment = config["width_increment_mm"]
    solver = RowSearch(
        parts["domain"],parts["start"],parts["finish"],inputs,ceiling/unit,config["row_step_units"],
        parts.get("additional_rows",()),
    )
    low, high = 0, math.floor(ceiling/increment)+1
    path = None
    while high-low>1:
        middle = (low+high)//2
        trace = solver.path(middle*increment/unit)
        if trace is None:
            high = middle
        else:
            low,path = middle,trace
    width = low*increment
    if path and route_blockers({"points":path},width/unit,*inputs):
        raise ValueError("Candidate route failed independent analytic wall, floor or leaf verification")
    return {"width_mm":width,"target_mm":parts["target_mm"],"points":path or [],
            "target_met":width>=parts["target_mm"]}


def hinge_override(row, angle=None):
    geometry = {
        "west": {"hinge":[280,201],"closed":[1,0],"opened":[0,-1]},
        "east": {"hinge":[301,201],"closed":[-1,0],"opened":[0,-1]},
        "out": {"hinge":[301,201],"closed":[-1,0],"opened":[0,1]},
    }
    return geometry[row["hand"]] | {
        "angle_deg":row["angle_deg"] if angle is None else angle,
        "leaf_padding_units":row["leaf_padding_units"],
    }


def kitchen_case(model, spec, config, row, operations):
    unit = row.get("unit_mm",model["scale"]["mm_per_unit"])
    shortened = row["trim_end_mm"]/unit
    if shortened >= next(item["box"][3] for item in model["furniture"] if item["id"]=="K01"):
        raise ValueError("Trial would remove the entire kitchen worktop")
    scenario = {
        "door_overrides":{"D03":hinge_override(row)},
        "furniture_adjustments":{"K01":[0,0,0,-shortened]},
        "solid_unknown":True,
    }
    if "inset_units" in row:
        aperture = portal_case(model,["D03"],row)["door_overrides"]["D03"]
        scenario["door_overrides"]["D03"].update(aperture)
    inputs = scenario_inputs(model,spec,scenario,operations)
    result = search_local(config["paths"]["K"],config,unit,inputs)
    pose = hinge_override(row)
    radius = next(door["radius"] for door in model["openings"] if door["id"]=="D03")
    hits = set()
    pad = row["leaf_padding_units"]
    step = config["check_opening_every_degrees"]
    for angle in range(10,row["angle_deg"]+1,step):
        radians = math.radians(angle)
        vector = [
            math.cos(radians)*closed+math.sin(radians)*opened
            for closed,opened in zip(pose["closed"],pose["opened"])
        ]
        hinge = pose["hinge"]
        start = [v+direction*config["pivot_clearance_units"] for v,direction in zip(hinge,vector)]
        end = [v+direction*radius for v,direction in zip(hinge,vector)]
        hits.update(key for key,box in inputs[1] if segment_hits(box,start,end,pad))
    if row.get("check_living"):
        dining = dining_occupants(model,config,unit,"rise")
        exposures = {}
        maps = {route["id"]:route for route in spec["routes"]}
        living = config["dining"]["to_living_routes"]
        outward_sector = pose | {"radius":radius}
        result["living_sector"] = {}
        for key in living:
            result["living_sector"][key] = {}
            for use_unit in (unit,33):
                width = maps[key]["target_mm"]/use_unit + 2*pad
                result["living_sector"][key][str(use_unit)] = any(
                    inside_sector(box,outward_sector) for box in movement_boxes(maps[key]["points"],width)
                )
        for angle in config["dining"]["angles_to_living_deg"]:
            scenario["door_overrides"]["D03"] = hinge_override(row,angle)
            floor,obstacles,lines = scenario_inputs(model,spec,scenario,operations)
            # Count only the kitchen door's contribution to established main routes.
            leaf = [line for line in lines if line[0]=="D03"]
            exposures[str(angle)] = {
                key: {
                    "door_blocks_target":"D03" in route_blockers(maps[key],maps[key]["target_mm"]/unit,floor,[],leaf),
                    "combined":route_result(maps[key],unit,spec["cap_mm"],(floor,obstacles+dining,lines)),
                } for key in living
            }
        result["living_sweep"] = exposures
    return result | {"swing_hits":sorted(hits)}


def aperture_caps(scenario, unit):
    """Span of the modeled threshold patch, before a leaf obstructs the turning route."""
    return {
        key:door["aperture_units"]*unit
        for key,door in scenario["door_overrides"].items()
    }


def dining_occupants(model, config, unit, posture, offset_mm=0):
    dining = config["dining"]
    rising = posture=="rise"
    pull = dining["rise_pull_mm"] if rising else dining["pull_mm"]
    body_width = dining["rise_width_mm"] if rising else dining["seated_width_mm"]
    occupants=[]
    for chair in model["furniture"]:
        if chair["id"] not in {"L06","L07","L08","L09"}:
            continue
        x,y,w,h = chair["box"]
        center = y+h/2+offset_mm/unit
        depth = max(chair["size_mm"][1],dining["stress_chair_mm"][1])
        front = x+w if chair["id"] in {"L06","L07"} else x
        reach = (depth+pull)/unit
        left = front-reach if chair["id"] in {"L06","L07"} else front
        occupants.append(("人"+chair["id"],[left,center-body_width/(2*unit),reach,body_width/unit]))
    return occupants


def dining_results(model,spec,config,operations):
    doors2 = next(row for row in config["bedroom"] if row["id"]=="B07")
    nominal = model["scale"]["mm_per_unit"]
    routes = {route["id"]:route for route in spec["routes"]}
    results = {}
    placement_stress = config["dining"]["placement_stress_mm"]
    for key, unit, posture, conditional, offset in [
        ("C01",nominal,"pulled",False,0),("C02",33,"pulled",False,0),
        ("C03",nominal,"rise",False,0),("C04",33,"rise",False,0),("C05",33,"rise",True,0),
        ("C06",nominal,"rise",False,-placement_stress),("C07",nominal,"rise",False,placement_stress),
    ]:
        scenario = {"solid_unknown":True}
        if conditional:
            scenario.update(portal_case(model,["D01"],doors2))
        floor,obstacles,lines = scenario_inputs(model,spec,scenario,operations)
        bodies = dining_occupants(model,config,unit,posture,offset)
        pair_overlap = [
            [first,second] for index,(first,a) in enumerate(bodies) for second,b in bodies[index+1:] if overlap(a,b)
        ]
        rows = {}
        for route_id in config["dining"]["targets"]:
            route = routes[route_id]
            if conditional and route_id=="T03":
                route = route | {"points":[[104.5,y] if x==104.625 else [x,y] for x,y in route["points"]]}
            rows[route_id] = route_result(route,unit,spec["cap_mm"],(floor,obstacles+bodies,lines))
        results[key] = {"unit_mm":unit,"posture":posture,"offset_mm":offset,"same_side_overlap":pair_overlap,"routes":rows}
    return results


def run_feasibility(model,spec,config):
    operations = list(operation_boxes(model,spec))
    nominal = model["scale"]["mm_per_unit"]
    kitchen = {
        row["id"]:kitchen_case(model,spec,config,row,operations)
        for row in config["kitchen"]
    }
    narrow = {}
    for row in config["narrow"]:
        scenario = portal_case(model,["D07","D08"],row)
        inputs = scenario_inputs(model,spec,scenario,operations)
        caps = aperture_caps(scenario,row["unit_mm"])
        narrow[row["id"]] = {
            key:search_local(config["paths"][key],config,row["unit_mm"],inputs,
                min(caps[portal] for portal in config["paths"][key]["portals"]))
            for key in ("B7","B8","B78")
        } | {"aperture_cap_mm":caps}
    bedroom = {}
    for row in config["bedroom"]:
        scenario = portal_case(model,["D01"],row)
        inputs = scenario_inputs(model,spec,scenario,operations)
        caps = aperture_caps(scenario,row["unit_mm"])
        bedroom[row["id"]] = search_local(config["paths"]["N"],config,row["unit_mm"],inputs,caps["D01"]) | {
            "aperture_cap_mm":caps["D01"],
        }
    slide = config["kitchen_slide"]
    required = slide["raw_leaf_units"]+2*slide["end_overlap_units_each"]
    parking = {"required_mm":required*nominal,"available_mm":{key:value*nominal for key,value in slide["available_units"].items()}}
    return {"kitchen":kitchen,"narrow":narrow,"bedroom":bedroom,"slide":parking,"dining":dining_results(model,spec,config,operations)}
