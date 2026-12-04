/*
 * ManagedSnWNoShortContactCapRouter.java
 * Leave-one-out mechanism ablation preset on ManagedSprayAndWaitRouter:
 * disables contact-duration replication scaling (SHORT_CONTACT_CAP / sparse boost)
 * while retaining full M2_MOBILITY_AWARE dense cluster cap, peer backpressure, and energy floor.
 */
package routing;

import core.Settings;

public class ManagedSnWNoShortContactCapRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWNoShortContactCapRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M2_MOBILITY_AWARE;
        cfg.mobAblationMode = "JOINT";
        cfg.enableShortContactCap = false;
    }

    protected ManagedSnWNoShortContactCapRouter(ManagedSnWNoShortContactCapRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWNoShortContactCapRouter(this);
    }
}
