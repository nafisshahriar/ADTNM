/*
 * ManagedMaxPropStaticRouter.java
 * Static ADTNM control preset on stock MaxPropRouter (M0_STATIC):
 * enables shared critical reservation, critical-first scheduling, and 4B ACK pruning,
 * with INGRESS_ACCEPT_ALL and backpressure disabled.
 */
package routing;

import core.Settings;

public class ManagedMaxPropStaticRouter extends ManagedMaxPropRouter {

    public ManagedMaxPropStaticRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M0_STATIC;
        cfg.staticIngressMode = DtnmaRouter.INGRESS_ACCEPT_ALL;
        cfg.staticBackpressure = false;
        getDtnmaAgent().applyConfiguredBaselineKnobs();
    }

    protected ManagedMaxPropStaticRouter(ManagedMaxPropStaticRouter r) {
        super(r);
    }

    @Override
    public MessageRouter replicate() {
        return new ManagedMaxPropStaticRouter(this);
    }
}
