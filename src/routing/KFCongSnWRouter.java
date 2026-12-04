/*
 * KFCongSnWRouter.java
 * Kalman-filtered local congestion-control and utility-scheduled Spray-and-Wait
 * baseline inspired by Goudar & Batabyal (IEEE TMC 2022). Uses zero control
 * beacons and treats all traffic as a single class without priority locks.
 */
package routing;

import java.util.ArrayList;
import java.util.List;

import core.Connection;
import core.DTNHost;
import core.Message;
import core.Settings;
import core.SimClock;

public class KFCongSnWRouter extends SprayAndWaitRouter {

    private final KalmanCongestionHelper kfHelper;

    public KFCongSnWRouter(Settings s) {
        super(s);
        this.kfHelper = new KalmanCongestionHelper();
    }

    protected KFCongSnWRouter(KFCongSnWRouter r) {
        super(r);
        this.kfHelper = new KalmanCongestionHelper(r.kfHelper);
    }

    @Override
    public void changedConnection(Connection con) {
        super.changedConnection(con);
        this.kfHelper.onConnectionChanged(con, getHost());
    }

    @Override
    public void deleteMessage(String id, boolean drop) {
        if (drop) {
            this.kfHelper.onDrop(SimClock.getTime());
        }
        super.deleteMessage(id, drop);
    }

    @Override
    public void update() {
        this.kfHelper.updateEstimate(SimClock.getTime(), this);
        super.update();
    }

    @Override
    protected Message getNextMessageToRemove(boolean excludeMsgBeingSent) {
        return KalmanCongestionHelper.selectLowestUtilityForDrop(this, excludeMsgBeingSent, this.msgTtl);
    }

    @Override
    @SuppressWarnings({"unchecked", "rawtypes"})
    protected List sortByQueueMode(List list) {
        return KalmanCongestionHelper.sortDescendingUtility(list, this.msgTtl);
    }

    @Override
    protected Connection tryMessagesToConnections(
            List<Message> messages, List<Connection> connections) {
        if (messages == null || messages.isEmpty() || connections == null || connections.isEmpty()) {
            return null;
        }
        List<Connection> eligible = new ArrayList<Connection>(connections.size());
        for (Connection con : connections) {
            if (con == null || !con.isReadyForTransfer()) {
                continue;
            }
            DTNHost peer = con.getOtherNode(getHost());
            if (peer == null || peer.getRouter() == null) {
                continue;
            }
            if (peer.getRouter() instanceof ActiveRouter
                    && ((ActiveRouter) peer.getRouter()).isTransferring()) {
                continue;
            }
            if (this.kfHelper.canRelayOnContact(peer)) {
                eligible.add(con);
            }
        }
        if (eligible.isEmpty()) {
            return null;
        }
        return super.tryMessagesToConnections(messages, eligible);
    }

    @Override
    protected void transferDone(Connection con) {
        Message msg = (con != null && con.getMessage() != null) ? getMessage(con.getMessage().getId()) : null;
        DTNHost peer = (con != null && getHost() != null) ? con.getOtherNode(getHost()) : null;
        if (msg != null && peer != null && msg.getTo() != peer) {
            this.kfHelper.recordRelayCompleted(peer);
        }
        super.transferDone(con);
    }

    @Override
    public SprayAndWaitRouter replicate() {
        return new KFCongSnWRouter(this);
    }
}
