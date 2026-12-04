/*
 * ManagedSnWReplicaOnlyRouter.java
 * Isolated M2_MOBILITY_AWARE ablation on ManagedSprayAndWaitRouter:
 * enables contact-duration and encounter-rate replication scaling only.
 */
package routing;

import core.Settings;

public class ManagedSnWReplicaOnlyRouter extends ManagedSprayAndWaitRouter {

    public ManagedSnWReplicaOnlyRouter(Settings s) {
        super(s);
        DtnmaConfig cfg = getDtnmaAgent().getConfig();
        cfg.managementMode = DtnmaConfig.ManagementMode.M2_MOBILITY_AWARE;
        cfg.mobAblationMode = "REPLICA_ONLY";
    }

    protected ManagedSnWReplicaOnlyRouter(ManagedSnWReplicaOnlyRouter r) {
        super(r);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new ManagedSnWReplicaOnlyRouter(this);
    }
}
