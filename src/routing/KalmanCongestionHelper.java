/*
 * KalmanCongestionHelper.java
 * Scalar 1-D Kalman-filtered congestion estimator, per-contact bulk transfer
 * sizer, and marginal-utility scheduler/dropper inspired by Goudar & Batabyal
 * (IEEE TMC 2022) for single-class congestion-aware DTN evaluation without
 * out-of-band control beacons or critical-class priority locks.
 */
package routing;

import java.util.ArrayDeque;
import java.util.Collection;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import core.Connection;
import core.DTNHost;
import core.Message;
import util.Tuple;

public class KalmanCongestionHelper {

    public static final double PROCESS_NOISE_Q = 0.01;
    public static final double MEAS_NOISE_R = 0.05;
    public static final double DROP_WINDOW_SEC = 60.0;
    public static final double SEVERE_CONG_THRESH = 0.85;
    public static final int BASE_CONTACT_BULK_CAP = 8;

    private double cHat = 0.0;
    private double covP = 0.1;
    private double lastUpdateSec = -1.0;

    private final Deque<Double> recentDrops = new ArrayDeque<Double>();
    private final Map<Integer, Integer> contactRelaysSent = new HashMap<Integer, Integer>();

    public KalmanCongestionHelper() {
    }

    public KalmanCongestionHelper(KalmanCongestionHelper proto) {
        if (proto != null) {
            this.cHat = proto.cHat;
            this.covP = proto.covP;
        }
    }

    public void onDrop(double now) {
        this.recentDrops.addLast(now);
        pruneOldDrops(now);
    }

    private void pruneOldDrops(double now) {
        double cutoff = now - DROP_WINDOW_SEC;
        while (!this.recentDrops.isEmpty() && this.recentDrops.peekFirst().doubleValue() < cutoff) {
            this.recentDrops.pollFirst();
        }
    }

    /**
     * 1-Hz Kalman prediction/update cycle combining instantaneous queue fill
     * ratio and 60-s drop rate intensity.
     */
    public void updateEstimate(double now, ActiveRouter router) {
        if (this.lastUpdateSec >= 0.0 && (now - this.lastUpdateSec) < 1.0) {
            return;
        }
        this.lastUpdateSec = now;
        pruneOldDrops(now);

        long bufSize = (router != null) ? router.getBufferSize() : 0L;
        double q = (bufSize > 0L)
                ? Math.max(0.0, Math.min(1.0, (double) (bufSize - router.getFreeBufferSize()) / bufSize))
                : 0.0;
        int nMsgs = (router != null) ? router.getNrofMessages() : 0;
        int nDrops = this.recentDrops.size();
        double dropRatio = (nDrops > 0) ? ((double) nDrops / Math.max(1, nMsgs + nDrops)) : 0.0;
        double z = Math.max(0.0, Math.min(1.0, 0.70 * q + 0.30 * dropRatio));

        double pPred = this.covP + PROCESS_NOISE_Q;
        double gain = pPred / (pPred + MEAS_NOISE_R);
        this.cHat = Math.max(0.0, Math.min(1.0, this.cHat + gain * (z - this.cHat)));
        this.covP = (1.0 - gain) * pPred;
    }

    public double getCongestionEstimate() {
        return this.cHat;
    }

    public void onConnectionChanged(Connection con, DTNHost selfHost) {
        if (con == null || selfHost == null) {
            return;
        }
        DTNHost other = con.getOtherNode(selfHost);
        if (other == null) {
            return;
        }
        int addr = other.getAddress();
        if (con.isUp()) {
            this.contactRelaysSent.put(addr, 0);
        } else {
            this.contactRelaysSent.remove(addr);
        }
    }

    public int getMaxRelaysPerContact() {
        if (this.cHat >= SEVERE_CONG_THRESH) {
            return 0;
        }
        return Math.max(1, (int) Math.floor(BASE_CONTACT_BULK_CAP * (1.0 - this.cHat)));
    }

    public boolean canRelayOnContact(DTNHost peer) {
        if (peer == null) {
            return false;
        }
        int cap = getMaxRelaysPerContact();
        if (cap <= 0) {
            return false;
        }
        Integer sent = this.contactRelaysSent.get(peer.getAddress());
        int sentCnt = (sent != null) ? sent.intValue() : 0;
        return sentCnt < cap;
    }

    public void recordRelayCompleted(DTNHost peer) {
        if (peer == null) {
            return;
        }
        int addr = peer.getAddress();
        Integer prev = this.contactRelaysSent.get(addr);
        this.contactRelaysSent.put(addr, (prev != null ? prev.intValue() : 0) + 1);
    }

    /**
     * Normalized marginal survival utility favoring fresher remaining-TTL
     * fraction and fewer accumulated hops, without class-specific privilege.
     */
    public static double computeMessageUtility(Message m, int nominalTtlMin) {
        if (m == null) {
            return 0.0;
        }
        int remTtl = m.getTtl();
        double remFrac;
        if (remTtl == Integer.MAX_VALUE || nominalTtlMin <= 0) {
            remFrac = 1.0;
        } else {
            remFrac = Math.max(0.0, Math.min(1.0, (double) remTtl / (double) nominalTtlMin));
        }
        return remFrac / (1.0 + Math.max(0, m.getHopCount()));
    }

    private static Message extractMessage(Object o) {
        if (o instanceof Message) {
            return (Message) o;
        }
        if (o instanceof Tuple) {
            Object k = ((Tuple<?, ?>) o).getKey();
            if (k instanceof Message) {
                return (Message) k;
            }
        }
        return null;
    }

    /**
     * Sorts candidate relay messages (or Message-Connection Tuples) in
     * descending order of marginal utility.
     */
    @SuppressWarnings({"unchecked", "rawtypes"})
    public static List sortDescendingUtility(List list, final int nominalTtlMin) {
        if (list == null || list.size() <= 1) {
            return list;
        }
        list.sort(new Comparator<Object>() {
            @Override
            public int compare(Object o1, Object o2) {
                Message m1 = extractMessage(o1);
                Message m2 = extractMessage(o2);
                if (m1 == null && m2 == null) return 0;
                if (m1 == null) return 1;
                if (m2 == null) return -1;
                int uCmp = Double.compare(
                        computeMessageUtility(m2, nominalTtlMin),
                        computeMessageUtility(m1, nominalTtlMin));
                if (uCmp != 0) {
                    return uCmp;
                }
                return Double.compare(m1.getReceiveTime(), m2.getReceiveTime());
            }
        });
        return list;
    }

    /**
     * Evicts the buffered non-sending message with minimum marginal utility
     * (ties broken by larger payload size, then oldest receive timestamp).
     */
    public static Message selectLowestUtilityForDrop(
            ActiveRouter router, boolean excludeMsgBeingSent, int nominalTtlMin) {
        Collection<Message> messages = router.getMessageCollection();
        Message victim = null;
        double victimUtil = Double.POSITIVE_INFINITY;
        for (Message m : messages) {
            if (excludeMsgBeingSent && router.isSending(m.getId())) {
                continue;
            }
            double u = computeMessageUtility(m, nominalTtlMin);
            if (victim == null) {
                victim = m;
                victimUtil = u;
            } else {
                int uCmp = Double.compare(u, victimUtil);
                if (uCmp < 0
                        || (uCmp == 0 && (m.getSize() > victim.getSize()
                        || (m.getSize() == victim.getSize() && m.getReceiveTime() < victim.getReceiveTime())))) {
                    victim = m;
                    victimUtil = u;
                }
            }
        }
        return victim;
    }
}
