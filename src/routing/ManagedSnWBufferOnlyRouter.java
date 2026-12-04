/*
 * ManagedSnWBufferOnlyRouter.java
 * Isolated M2_MOBILITY_AWARE ablation on ManagedSprayAndWaitRouter:
 * enables ICT-scaled buffer protection threshold only.
 */
package routing;

import core.Settings;

public class ManagedSnWBufferOnlyRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWBufferOnlyRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M2_MOBILITY_AWARE;
        cfg.mobAblationMode = "BUFFER_ONLY";
    }

    protected ManagedSnWBufferOnlyRouter(ManagedSnWBufferOnlyRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWBufferOnlyRouter(this);
    }
}
