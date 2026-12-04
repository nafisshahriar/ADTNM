#!/usr/bin/env python3
"""
Generates the 13 unified 24-hour Helsinki VDTN scenario files for ADTNM
into both ADTNM/scenarios/suite24h and the-one/scenarios/suite24h.
"""

from pathlib import Path

SEEDS = "8101; 8111; 8117; 8123; 8147; 8161; 8167; 8171; 8179; 8191; 8209; 8219; 8221; 8231; 8233; 8237; 8243; 8263; 8269"

COMMON_HEADER = """# ====================================================================
# UNIFIED 24-HOUR ADTNM FRAMEWORK EVALUATION ({title})
# Pure local management (no Manager downlink waves), 24h = 86400 s,
# physics-matched battery budget (5300-7300 J), Option E1 ctrl energy.
# ====================================================================

Scenario.name = {scen_name}
Scenario.simulateConnections = true
Scenario.updateInterval = 0.5
Scenario.endTime = 86400
Scenario.nrofHostGroups = 7

btInterface.type = SimpleBroadcastInterface
btInterface.transmitSpeed = 250k
btInterface.transmitRange = 35

highspeedInterface.type = SimpleBroadcastInterface
highspeedInterface.transmitSpeed = 10M
highspeedInterface.transmitRange = 1000

Group.movementModel = ShortestPathMapBasedMovement
Group.router = [{routers}]
Group.bufferSize = {buf_mb}M
Group.waitTime = 0, 60
Group.nrofInterfaces = 1
Group.interface1 = btInterface
Group.speed = 0.5, 1.5
Group.msgTtl = {ttl_min}
Group.rulesFile = scenarios/rules_vdtn.txt

Group.initialEnergy = 5300, 7300
Group.scanEnergy = 0.05
Group.scanResponseEnergy = 0.02
Group.transmitEnergy = 0.90
Group.energyWarmup = 0

DtnmaRouter.configFile = scenarios/dtnma_params_default.txt
DtnmaRouter.managementMode = M2_MOBILITY_AWARE
DtnmaRouter.ackFeedbackEnabled = true
DtnmaRouter.densityAdaptiveBeacons = true
DtnmaRouter.rulesFile = scenarios/rules_vdtn.txt

SprayAndWaitRouter.nrofCopies = 6
SprayAndWaitRouter.binaryMode = true
ProphetV2Router.secondsInTimeUnit = 30
ProphetRouter.secondsInTimeUnit = 30
MaxPropRouter.probSetMaxSize = 50
MaxPropRouter.alpha = 1.0
"""

GROUPS_TEMPLATE = """# Field Agents (0..{field_end})
Group1.groupID = p
Group1.nrofHosts = {n_ped}

Group2.groupID = c
Group2.okMaps = 1
Group2.speed = 2.7, 13.9
Group2.nrofHosts = {n_car}

Group3.groupID = v
Group3.okMaps = 1
Group3.speed = 2.5, 11.5
Group3.nrofHosts = {n_veh}

Group4.groupID = t
Group4.bufferSize = {tram_buf_mb}M
Group4.movementModel = MapRouteMovement
Group4.routeFile = data/tram3.wkt
Group4.routeType = 1
Group4.waitTime = 10, 30
Group4.speed = 7, 10
Group4.nrofHosts = 2
Group4.nrofInterfaces = 2
Group4.interface1 = btInterface
Group4.interface2 = highspeedInterface

Group5.groupID = t
Group5.bufferSize = {tram_buf_mb}M
Group5.movementModel = MapRouteMovement
Group5.routeFile = data/tram4.wkt
Group5.routeType = 2
Group5.waitTime = 10, 30
Group5.speed = 7, 10
Group5.nrofHosts = 2
Group5.nrofInterfaces = 2
Group5.interface1 = btInterface
Group5.interface2 = highspeedInterface

Group6.groupID = t
Group6.bufferSize = {tram_buf_mb}M
Group6.movementModel = MapRouteMovement
Group6.routeFile = data/tram10.wkt
Group6.routeType = 2
Group6.waitTime = 10, 30
Group6.speed = 7, 10
Group6.nrofHosts = 2
Group6.nrofInterfaces = 2
Group6.interface1 = btInterface
Group6.interface2 = highspeedInterface

# Managers ({n_field}..{mgr_end})
Group7.groupID = mgr
Group7.nrofHosts = {n_mgr}
Group7.bufferSize = 100M
Group7.okMaps = 1
Group7.waitTime = 300, 600
Group7.speed = 0.5, 1.0
Group7.initialEnergy = 500000
Group7.scanEnergy = 0.0
Group7.scanResponseEnergy = 0.0
Group7.transmitEnergy = 0.0
"""

EVENTS_TEMPLATE = """Events.nrof = 6

# Baseline Peer-to-Peer Bulk Traffic
Events1.class = MessageEventGenerator
Events1.interval = {ev1_int}
Events1.size = 400k, 700k
Events1.hosts = 0, {n_field}
Events1.tohosts = 0, {n_field}
Events1.prefix = BULK_

# Uplink Routine Telemetry
Events2.class = MessageEventGenerator
Events2.interval = {ev2_int}
Events2.size = 32k, 64k
Events2.hosts = 0, {n_field}
Events2.tohosts = {n_field}, {n_total}
Events2.prefix = TELEM_NORM_

# Uplink Critical Fault Telemetry
Events3.class = MessageEventGenerator
Events3.interval = {ev3_int}
Events3.size = 16k, 32k
Events3.hosts = 0, {n_field}
Events3.tohosts = {n_field}, {n_total}
Events3.prefix = CRITICAL_FAULT_

# Event A: Acute 10-minute burst (Hours 2.00..2.17)
Events4.class = MessageEventGenerator
Events4.interval = {ev4_int}
Events4.size = 500k, 900k
Events4.hosts = 0, {n_field}
Events4.tohosts = 0, {n_field}
Events4.time = 7200, 7800
Events4.prefix = BULK_BURSTA_

# Event B: 1-hour congestion shock (Hours 6.0..7.0)
Events5.class = MessageEventGenerator
Events5.interval = {ev5_int}
Events5.size = 500k, 900k
Events5.hosts = 0, {n_field}
Events5.tohosts = 0, {n_field}
Events5.time = 21600, 25200
Events5.prefix = BULK_SHOCKB_

# Event C: 3-hour sustained overload shift (Hours 12.0..15.0)
Events6.class = MessageEventGenerator
Events6.interval = {ev6_int}
Events6.size = 500k, 800k
Events6.hosts = 0, {n_field}
Events6.tohosts = 0, {n_field}
Events6.time = 43200, 54000
Events6.prefix = BULK_SHIFTC_

MovementModel.rngSeed = [{seeds}]
MovementModel.worldSize = 4500, 3400
MovementModel.warmup = 1000

MapBasedMovement.nrofMapFiles = 4
MapBasedMovement.mapFile1 = data/roads.wkt
MapBasedMovement.mapFile2 = data/main_roads.wkt
MapBasedMovement.mapFile3 = data/pedestrian_paths.wkt
MapBasedMovement.mapFile4 = data/shops.wkt

Optimization.cellSizeMult = 5
Optimization.randomizeUpdateOrder = true

Report.nrofReports = 4
Report.warmup = 0
Report.reportDir = {report_dir}
Report.report1 = DtnmaMetricsReport
Report.report2 = DtnmaRecoveryTimelineReport
Report.report3 = DtnmaAuditReport
Report.report4 = MessageStatsReport
DtnmaMetricsReport.eventA = 7200, 7800
DtnmaMetricsReport.eventB = 21600, 25200
DtnmaMetricsReport.eventC = 43200, 54000
DtnmaMetricsReport.eventHorizon = 3600
"""

CROSS_SUB_ROUTERS = (
    "SprayAndWaitRouter; ManagedSprayAndWaitRouter; "
    "ProphetV2Router; ManagedProphetV2Router; "
    "MaxPropRouter; ManagedMaxPropRouter; "
    "EpidemicRouter; ManagedEpidemicRouter"
)

CONTROL_ABLATION_ROUTERS = (
    "ManagedSnWStaticRouter; ManagedProphetV2StaticRouter; "
    "ManagedMaxPropStaticRouter; ManagedEpidemicStaticRouter; "
    "ManagedSnWSrlRouter; ManagedSnWEnergyOnlyRouter; "
    "ManagedSnWBufferOnlyRouter; ManagedSnWReplicaOnlyRouter"
)

SCALE_ROUTERS = (
    "SprayAndWaitRouter; ManagedSnWStaticRouter; "
    "ManagedSnWSrlRouter; ManagedSprayAndWaitRouter"
)

SCALE_SPECS = {
    60:  {"n_ped": 18,  "n_car": 18,  "n_veh": 15,  "n_mgr": 3,  "ev1": "28, 40", "ev2": "60, 90", "ev3": "180, 260", "ev4": "2, 4", "ev5": "4, 6", "ev6": "10, 16"},
    126: {"n_ped": 40,  "n_car": 40,  "n_veh": 34,  "n_mgr": 6,  "ev1": "14, 20", "ev2": "30, 45", "ev3": "90, 140",  "ev4": "1, 2", "ev5": "2, 3", "ev6": "5, 8"},
    250: {"n_ped": 80,  "n_car": 80,  "n_veh": 72,  "n_mgr": 12, "ev1": "7, 10",  "ev2": "15, 23", "ev3": "45, 70",   "ev4": "1, 2", "ev5": "1, 2", "ev6": "3, 5"},
    500: {"n_ped": 160, "n_car": 160, "n_veh": 150, "n_mgr": 24, "ev1": "4, 6",   "ev2": "8, 12",  "ev3": "23, 35",   "ev4": "1, 1", "ev5": "1, 1", "ev6": "2, 3"},
}


def render_scenario(title, scen_name, routers, buf_mb, ttl_min, scale_n, report_dir):
    sp = SCALE_SPECS[scale_n]
    n_field = sp["n_ped"] + sp["n_car"] + sp["n_veh"] + 6
    n_total = n_field + sp["n_mgr"]
    assert n_total == scale_n, f"Scale mismatch: {n_total} != {scale_n}"
    tram_buf_mb = buf_mb * 3

    return (
        COMMON_HEADER.format(
            title=title,
            scen_name=scen_name,
            routers=routers,
            buf_mb=buf_mb,
            ttl_min=ttl_min,
        )
        + "\n"
        + GROUPS_TEMPLATE.format(
            field_end=n_field - 1,
            n_ped=sp["n_ped"],
            n_car=sp["n_car"],
            n_veh=sp["n_veh"],
            tram_buf_mb=tram_buf_mb,
            n_field=n_field,
            mgr_end=n_total - 1,
            n_mgr=sp["n_mgr"],
        )
        + "\n"
        + EVENTS_TEMPLATE.format(
            ev1_int=sp["ev1"],
            ev2_int=sp["ev2"],
            ev3_int=sp["ev3"],
            ev4_int=sp["ev4"],
            ev5_int=sp["ev5"],
            ev6_int=sp["ev6"],
            n_field=n_field,
            n_total=n_total,
            seeds=SEEDS,
            report_dir=report_dir,
        )
    )


def main():
    root = Path(__file__).resolve().parents[2]
    out_dirs = [
        root / "ADTNM" / "scenarios" / "suite24h",
        root / "the-one" / "scenarios" / "suite24h",
    ]
    for d in out_dirs:
        d.mkdir(parents=True, exist_ok=True)

    files = {}

    # Slice 1: 3x3 Buffer x TTL cross-substrate (N=126)
    for buf_mb in [5, 10, 20]:
        for ttl_min in [120, 300, 720]:
            fname = f"s1_b{buf_mb}m_t{ttl_min}.txt"
            tag = f"S1_B{buf_mb}M_T{ttl_min}"
            files[fname] = render_scenario(
                title=f"SLICE 1: B={buf_mb}M/{buf_mb*3}M, TTL={ttl_min}m, N=126",
                scen_name=f"{tag}_%%Group.router%%_%%MovementModel.rngSeed%%",
                routers=CROSS_SUB_ROUTERS,
                buf_mb=buf_mb,
                ttl_min=ttl_min,
                scale_n=126,
                report_dir=f"reports/suite24h/s1_b{buf_mb}m_t{ttl_min}",
            )

    # Slice 2: Control Ladder (4 Static substrates) + SnW SRL & 3 M2-Mob Ablations at center (10M, 300m)
    files["s2_control_ablation_b10m_t300.txt"] = render_scenario(
        title="SLICE 2: STATIC CONTROLS (ALL 4 SUBSTRATES) + SNW SRL & ABLATIONS",
        scen_name="S2_CtrlAbl_%%Group.router%%_%%MovementModel.rngSeed%%",
        routers=CONTROL_ABLATION_ROUTERS,
        buf_mb=10,
        ttl_min=300,
        scale_n=126,
        report_dir="reports/suite24h/s2_control_ablation",
    )

    # Slice 3: 24h Scalability & Cost (N in {60, 250, 500} at center 10M/30M, 300m)
    for n in [60, 250, 500]:
        fname = f"s3_scale_{n}.txt"
        files[fname] = render_scenario(
            title=f"SLICE 3: SCALABILITY N={n} AT B=10M/30M, TTL=300m",
            scen_name=f"S3_Scale{n}_%%Group.router%%_%%MovementModel.rngSeed%%",
            routers=SCALE_ROUTERS,
            buf_mb=10,
            ttl_min=300,
            scale_n=n,
            report_dir=f"reports/suite24h/s3_scale_{n}",
        )

    for out_dir in out_dirs:
        for fname, content in files.items():
            (out_dir / fname).write_text(content, encoding="utf-8")

    print(f"Generated {len(files)} unified 24h scenario files into {len(out_dirs)} directories.")


if __name__ == "__main__":
    main()
