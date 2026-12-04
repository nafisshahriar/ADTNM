/*
 * ManagedSnWStaticRouter.java
 * Static ADTNM control preset on stock SprayAndWaitRouter (M0_STATIC):
 * enables shared critical reservation, critical-first scheduling, and 4B ACK pruning,
 * with fixed L=6 quota, INGRESS_ACCEPT_ALL, and backpressure disabled.
 */
package routing;

import core.Settings;

public class ManagedSnWStaticRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWStaticRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M0_STATIC;
        cfg.staticQuota = this.initialNrofCopies;
        cfg.staticIngressMode = DtnmaRouter.INGRESS_ACCEPT_ALL;
        cfg.staticBackpressure = false;
        getDtnmaAgent().applyConfiguredBaselineKnobs();
    }

    protected ManagedSnWStaticRouter(ManagedSnWStaticRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWStaticRouter(this);
    }
}
