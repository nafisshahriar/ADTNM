/*
 * ManagedSnWNoPeerBackpressureRouter.java
 * Leave-one-out mechanism ablation preset on ManagedSprayAndWaitRouter:
 * disables beacon-assisted peer energy/queue/gradient bulk forwarding gates
 * while retaining all local M2_MOBILITY_AWARE profile selection and safety guards.
 */
package routing;

import core.Settings;

public class ManagedSnWNoPeerBackpressureRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWNoPeerBackpressureRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M2_MOBILITY_AWARE;
        cfg.mobAblationMode = "JOINT";
        cfg.enablePeerBackpressure = false;
    }

    protected ManagedSnWNoPeerBackpressureRouter(ManagedSnWNoPeerBackpressureRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWNoPeerBackpressureRouter(this);
    }
}
