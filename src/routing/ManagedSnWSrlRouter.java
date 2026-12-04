/*
 * ManagedSnWSrlRouter.java
 * Declarative local State-Based Rule (M2_AUTONOMIC_SRL) preset on
 * stock SprayAndWaitRouter wrapped with DtnmaAgent.
 */
package routing;

import core.Settings;

public class ManagedSnWSrlRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWSrlRouter(Settings s) {
        super(s);
        getDtnmaAgent().getConfig().managementMode = DtnmaConfig.ManagementMode.M2_AUTONOMIC_SRL;
    }

    protected ManagedSnWSrlRouter(ManagedSnWSrlRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWSrlRouter(this);
    }
}
