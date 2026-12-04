/*
 * ManagedSnWNoEnergyFloorRouter.java
 * Leave-one-out mechanism ablation preset on ManagedSprayAndWaitRouter:
 * disables hard energy-floor bulk shedding (SoC < 0.20 -> P0 and Shield S2/Rule0 energy guard)
 * while retaining critical buffer protection, dense cluster cap, short-contact cap, and peer backpressure.
 */
package routing;

import core.Settings;

public class ManagedSnWNoEnergyFloorRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWNoEnergyFloorRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M2_MOBILITY_AWARE;
        cfg.mobAblationMode = "JOINT";
        cfg.enableEnergyFloor = false;
    }

    protected ManagedSnWNoEnergyFloorRouter(ManagedSnWNoEnergyFloorRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWNoEnergyFloorRouter(this);
    }
}
