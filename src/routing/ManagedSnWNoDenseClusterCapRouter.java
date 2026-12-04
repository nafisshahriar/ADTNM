/*
 * ManagedSnWNoDenseClusterCapRouter.java
 * Leave-one-out mechanism ablation preset on ManagedSprayAndWaitRouter:
 * disables proactive dense-cluster congestion capping (q >= 0.75 && dens >= 5.0)
 * while retaining full M2_MOBILITY_AWARE contact-duration cap, peer backpressure, and energy floor.
 */
package routing;

import core.Settings;

public class ManagedSnWNoDenseClusterCapRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWNoDenseClusterCapRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M2_MOBILITY_AWARE;
        cfg.mobAblationMode = "JOINT";
        cfg.enableDenseClusterCap = false;
    }

    protected ManagedSnWNoDenseClusterCapRouter(ManagedSnWNoDenseClusterCapRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWNoDenseClusterCapRouter(this);
    }
}
