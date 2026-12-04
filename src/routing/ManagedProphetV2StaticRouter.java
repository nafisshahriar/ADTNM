/*
 * ManagedProphetV2StaticRouter.java
 * Static ADTNM control preset on stock ProphetV2Router (M0_STATIC):
 * enables shared critical reservation, critical-first scheduling, and 4B ACK pruning,
 * with INGRESS_ACCEPT_ALL and backpressure disabled.
 */
package routing;

import core.Settings;

public class ManagedProphetV2StaticRouter extends ManagedProphetV2Router {

    public ManagedProphetV2StaticRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M0_STATIC;
        cfg.staticIngressMode = DtnmaRouter.INGRESS_ACCEPT_ALL;
        cfg.staticBackpressure = false;
        getDtnmaAgent().applyConfiguredBaselineKnobs();
    }

    protected ManagedProphetV2StaticRouter(ManagedProphetV2StaticRouter r) {
        super(r);
    }

    @Override
    public MessageRouter replicate() {
        return new ManagedProphetV2StaticRouter(this);
    }
}
