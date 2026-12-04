/*
 * ManagedEpidemicStaticRouter.java
 * Static ADTNM control preset on stock EpidemicRouter (M0_STATIC):
 * enables shared critical reservation, critical-first scheduling, and 4B ACK pruning,
 * with INGRESS_ACCEPT_ALL and backpressure disabled.
 */
package routing;

import core.Settings;

public class ManagedEpidemicStaticRouter extends ManagedEpidemicRouter {

    public ManagedEpidemicStaticRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M0_STATIC;
        cfg.staticIngressMode = DtnmaRouter.INGRESS_ACCEPT_ALL;
        cfg.staticBackpressure = false;
        getDtnmaAgent().applyConfiguredBaselineKnobs();
    }

    protected ManagedEpidemicStaticRouter(ManagedEpidemicStaticRouter r) {
        super(r);
    }

    @Override
    public EpidemicRouter replicate() {
        return new ManagedEpidemicStaticRouter(this);
    }
}
