/*
 * ManagedSnWEnergyOnlyRouter.java
 * Isolated M2_MOBILITY_AWARE ablation on ManagedSprayAndWaitRouter:
 * enables energy-drain Time-to-Depletion (TTD) horizon control only.
 */
package routing;

import core.Settings;

public class ManagedSnWEnergyOnlyRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWEnergyOnlyRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M2_MOBILITY_AWARE;
        cfg.mobAblationMode = "ENERGY_ONLY";
    }

    protected ManagedSnWEnergyOnlyRouter(ManagedSnWEnergyOnlyRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWEnergyOnlyRouter(this);
    }
}
