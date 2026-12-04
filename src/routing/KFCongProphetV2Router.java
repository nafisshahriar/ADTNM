/*
 * KFCongProphetV2Router.java
 * Kalman-filtered local congestion-control and utility-scheduled PRoPHETv2
 * baseline inspired by Goudar & Batabyal (IEEE TMC 2022). Preserves native
 * PRoPHETv2 predictability ordering while sizing per-contact bulk transfers
 * and dropping lowest-utility bundles without priority isolation.
 */
package routing;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

import core.Connection;
import core.DTNHost;
import core.Message;
import core.Settings;
import core.SimClock;
import util.Tuple;

public class KFCongProphetV2Router extends ProphetV2Router {

    private final KalmanCongestionHelper kfHelper;

    public KFCongProphetV2Router(Settings s) {
        super(s);
        this.kfHelper = new KalmanCongestionHelper();
    }

    protected KFCongProphetV2Router(KFCongProphetV2Router r) {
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
    protected Tuple<Message, Connection> tryOtherMessages() {
        List<Tuple<Message, Connection>> messages = new ArrayList<Tuple<Message, Connection>>();
        Collection<Message> msgCollection = getMessageCollection();

        for (Connection con : getConnections()) {
            DTNHost other = con.getOtherNode(getHost());
            if (other == null || !(other.getRouter() instanceof ProphetV2Router)) {
                continue;
            }
            ProphetV2Router othRouter = (ProphetV2Router) other.getRouter();
            if (othRouter.isTransferring() || !this.kfHelper.canRelayOnContact(other)) {
                continue;
            }
            for (Message m : msgCollection) {
                if (othRouter.hasMessage(m.getId())) {
                    continue;
                }
                if (othRouter.getPredFor(m.getTo()) >= getPredFor(m.getTo())) {
                    messages.add(new Tuple<Message, Connection>(m, con));
                }
            }
        }

        if (messages.isEmpty()) {
            return null;
        }

        Collections.sort(messages, new Comparator<Tuple<Message, Connection>>() {
            @Override
            public int compare(Tuple<Message, Connection> t1, Tuple<Message, Connection> t2) {
                ProphetV2Router r1 = (ProphetV2Router) t1.getValue().getOtherNode(getHost()).getRouter();
                ProphetV2Router r2 = (ProphetV2Router) t2.getValue().getOtherNode(getHost()).getRouter();
                double p1 = r1.getPredFor(t1.getKey().getTo());
                double p2 = r2.getPredFor(t2.getKey().getTo());
                int cmp = Double.compare(p2, p1);
                if (cmp != 0) {
                    return cmp;
                }
                int uCmp = Double.compare(
                        KalmanCongestionHelper.computeMessageUtility(t2.getKey(), KFCongProphetV2Router.this.msgTtl),
                        KalmanCongestionHelper.computeMessageUtility(t1.getKey(), KFCongProphetV2Router.this.msgTtl));
                return (uCmp != 0) ? uCmp : compareByQueueMode(t1.getKey(), t2.getKey());
            }
        });
        return tryMessagesForConnected(messages);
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
    public MessageRouter replicate() {
        return new KFCongProphetV2Router(this);
    }
}
