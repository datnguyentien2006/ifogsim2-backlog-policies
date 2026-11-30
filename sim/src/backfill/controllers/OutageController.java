package backfill.controllers;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;
import java.util.Random;

import org.cloudbus.cloudsim.core.CloudSim;
import org.cloudbus.cloudsim.core.SimEntity;
import org.cloudbus.cloudsim.core.SimEvent;

import backfill.BackfillEvents;
import backfill.SimParams;
import backfill.devices.EdgeServerDevice;
import backfill.util.SpellDistribution;

/**
 * Connectivity-event module (project step 2): each edge server loses its link to the center and
 * reconnects according to configurable probability distributions.
 *
 * <ul>
 *   <li><b>SCATTERED</b> — every edge has an independent clock: link-up spells are exponential
 *       (Poisson drop process at the edge's own rate {@link SimParams#dropRateOfEdge}); the
 *       down-spells are log-normal with the edge's own mean {@link SimParams#downMeanOfEdge} and
 *       cv {@code downCV}, so edges reconnect at scattered, uncorrelated points in time. The
 *       per-edge rates and durations ramp linearly around the fleet means, so every edge owns a
 *       distinct (drop probability, outage duration) pair.</li>
 *   <li><b>COHORT</b> — storms: every {@code cohortPeriod} seconds
 *       {@code round(cohortFraction * N)} edges, drawn at random among the currently connected
 *       ones (all of them if fewer are up), drop AT THE SAME INSTANT; each
 *       member's down-spell is log-normal with the same mean but a small cv ({@code cohortCV}),
 *       so several edges restore their links within a short window of each other — a realistic
 *       simultaneous-reconnection burst that piles backlog onto the scheduler at once. By default
 *       ({@link SimParams#cohortStormsOnly} = true) a reconnected member stays up until a later
 *       storm picks it, so the regime is exactly storms-only, one chain per edge. Setting the flag
 *       to false mixes the storm with scattered drops: a reconnected member waits
 *       {@link SimParams#cohortScatterDelay} seconds (default 90 s) and then resumes its own
 *       per-edge SCATTERED clock. A storm cancels the member's pending scattered move, so every
 *       edge keeps exactly one outage chain in both sub-modes.</li>
 * </ul>
 *
 * <p>Exponential and log-normal are the defaults: {@link SimParams#upSpellDist} and
 * {@link SimParams#downSpellDist} switch either spell to any {@link SpellDistribution} with the
 * same mean.</p>
 */
public class OutageController extends SimEntity {

    /** Payload: which edge moves to which state next. {@code epoch} is the edge's chain epoch when
     *  the move was scheduled: a storm starts a new epoch, so a move scheduled before the storm is
     *  stale and ignored (one outage chain per edge, as the web engine does). */
    public record OutageMove(int edgeIndex, boolean toDown, int epoch) { }

    /** Fail-fast cap on handled link moves: a count this high almost always means a time-unit mistake. */
    static final int MAX_MOVES = 1_000_000;

    private final SimParams p;
    private final List<EdgeServerDevice> edges;
    private final Random rng;
    /** COHORT + !cohortStormsOnly: which edges were last taken down by a storm (so their first
     *  reconnection waits {@link SimParams#cohortScatterDelay} before resuming scattered drops). */
    private final boolean[] stormDown;
    /** Per-edge chain epoch, bumped when a storm takes the edge down (see {@link OutageMove}). */
    private final int[] epoch;
    /** Link state as this controller last set it (the device applies it one DES step later). */
    private final boolean[] down;
    private long moveCount = 0;

    public OutageController(String name, SimParams params, List<EdgeServerDevice> edges) {
        super(validatedName(name, params, edges));
        this.p = params;
        this.edges = edges;
        this.rng = new Random(params.seed * 8191L + 101);
        this.stormDown = new boolean[params.numEdges];
        this.epoch = new int[params.numEdges];
        this.down = new boolean[params.numEdges];
    }

    /** Validates the arguments before SimEntity registers the entity with CloudSim. */
    private static String validatedName(String name, SimParams params, List<EdgeServerDevice> edges) {
        Objects.requireNonNull(params, "params");
        Objects.requireNonNull(edges, "edges");
        Objects.requireNonNull(params.outageMode, "outageMode");
        Objects.requireNonNull(params.upSpellDist, "upSpellDist");
        Objects.requireNonNull(params.downSpellDist, "downSpellDist");

        // Per-edge up/down spells: SCATTERED, and COHORT members once their storm is over.
        if (params.outageMode == SimParams.OutageMode.SCATTERED || !params.cohortStormsOnly) {
            requireNonNegative(params.dropRatePerEdge, "dropRatePerEdge");
            requireUnitRange(params.outageRateSpread, "outageRateSpread");
            requireUnitRange(params.outageDownSpread, "outageDownSpread");
            requireCv(params.upSpellDist, params.upCV, "upCV");
            requireCv(params.downSpellDist, params.downCV, "downCV");
        }
        requirePositive(params.downMean, "downMean");

        if (params.outageMode == SimParams.OutageMode.COHORT) {
            requirePositive(params.cohortPeriod, "cohortPeriod");
            if (!(params.cohortFraction > 0 && params.cohortFraction <= 1))
                throw new IllegalArgumentException("cohortFraction must be in (0, 1], got " + params.cohortFraction);
            requireCv(params.downSpellDist, params.cohortCV, "cohortCV");
            if (!params.cohortStormsOnly) requireNonNegative(params.cohortScatterDelay, "cohortScatterDelay");
        }

        if (edges.isEmpty()) throw new IllegalArgumentException("edges must not be empty");
        if (edges.size() != params.numEdges)
            throw new IllegalArgumentException("edges.size() must equal params.numEdges: expected "
                    + params.numEdges + ", got " + edges.size());
        for (int i = 0; i < edges.size(); i++) {
            if (edges.get(i).edgeIndex != i)
                throw new IllegalArgumentException("edges[" + i + "].edgeIndex must be " + i
                        + ", got " + edges.get(i).edgeIndex);
        }
        return name;
    }

    @Override
    public void startEntity() {
        if (p.outageMode == SimParams.OutageMode.SCATTERED) {
            for (EdgeServerDevice dev : edges) {
                schedule(getId(), drawUpSpell(dev.edgeIndex), BackfillEvents.OUTAGE_MOVE,
                        new OutageMove(dev.edgeIndex, true, epoch[dev.edgeIndex]));
            }
        } else {
            schedule(getId(), p.cohortPeriod, BackfillEvents.STORM_MOVE, null);
        }
    }

    @Override
    public void processEvent(SimEvent ev) {
        if (ev.getTag() instanceof BackfillEvents tagE) {
            switch (tagE) {
                case OUTAGE_MOVE -> handleMove((OutageMove) ev.getData());
                case STORM_MOVE -> handleStorm();
                default -> throw new IllegalStateException("OutageController: unexpected tag " + ev.getTag());
            }
            return;
        }
        throw new IllegalStateException("OutageController: unexpected event " + ev.getTag());
    }

    @Override
    public void shutdownEntity() { }

    // ------------------------------------------------------------------ state machine

    private void handleMove(OutageMove move) {
        int idx = move.edgeIndex();
        if (move.epoch() != epoch[idx]) return;   // stale: a storm has taken over this edge's chain
        if (++moveCount > MAX_MOVES)
            throw new IllegalStateException("OutageController: more than " + MAX_MOVES
                    + " link moves; check that rates are per second and durations in seconds");
        if (move.toDown() == down[idx])
            throw new IllegalStateException("OutageController: edge " + idx + " is already "
                    + (down[idx] ? "down" : "up") + ": two outage chains on one edge");
        down[idx] = move.toDown();
        EdgeServerDevice dev = edges.get(idx);
        if (move.toDown()) {
            send(dev.getId(), CloudSim.getMinTimeBetweenEvents(), BackfillEvents.LINK_DOWN);
            send(getId(), drawDownSpell(idx), BackfillEvents.OUTAGE_MOVE, new OutageMove(idx, false, epoch[idx]));
        } else {
            send(dev.getId(), CloudSim.getMinTimeBetweenEvents(), BackfillEvents.LINK_UP);
            // COHORT + cohortStormsOnly: a reconnected storm member stays up until a later storm.
            if (p.outageMode == SimParams.OutageMode.SCATTERED || !p.cohortStormsOnly) {
                boolean wasStorm = stormDown[idx];
                stormDown[idx] = false;
                double upWait = drawUpSpell(idx);           // per-edge scattered clock
                // After a storm the clock only starts once the calm spell is over, so the members
                // do not all drop again exactly cohortScatterDelay after reconnecting together.
                if (p.outageMode == SimParams.OutageMode.COHORT && wasStorm) upWait += p.cohortScatterDelay;
                send(getId(), upWait, BackfillEvents.OUTAGE_MOVE, new OutageMove(idx, true, epoch[idx]));
            }
        }
    }

    private void handleStorm() {
        int n = p.numEdges;

        // Only currently-connected edges can be taken down by this storm.
        List<Integer> candidates = new ArrayList<>();
        for (EdgeServerDevice dev : edges) {
            if (dev.isLinkUp()) candidates.add(dev.edgeIndex);
        }
        Collections.shuffle(candidates, rng);
        int m = (int) Math.max(1, Math.round(p.cohortFraction * n));
        int size = Math.min(m, candidates.size());

        for (int k = 0; k < size; k++) {
            int idx = candidates.get(k);
            EdgeServerDevice dev = edges.get(idx);
            stormDown[idx] = true;
            down[idx] = true;
            epoch[idx]++;   // cancels the member's pending scattered move: the storm owns its chain now
            send(dev.getId(), CloudSim.getMinTimeBetweenEvents(), BackfillEvents.LINK_DOWN);
            // Same mean, small cv => the storm's members reconnect within a short window.
            send(getId(), drawDownSpellCohort(), BackfillEvents.OUTAGE_MOVE, new OutageMove(idx, false, epoch[idx]));
        }
        schedule(getId(), p.cohortPeriod, BackfillEvents.STORM_MOVE, null);
    }

    // ----------------------------------------------------------------------------- draws

    /** Link-up spell for one edge with mean 1 / {@code p.dropRateOfEdge(edge)} — every edge has
     *  its own drop probability (exponential by default: a Poisson drop process). */
    private double drawUpSpell(int edge) {
        double mean = 1.0 / Math.max(1e-9, p.dropRateOfEdge(edge));
        return p.upSpellDist.draw(rng, mean, p.upCV);
    }

    /** Down-spell for one edge with its own mean {@code p.downMeanOfEdge(edge)}
     *  (wide cv => scattered reconnection). */
    private double drawDownSpell(int edge) {
        return p.downSpellDist.draw(rng, p.downMeanOfEdge(edge), p.downCV);
    }

    /** Down-spell with the cohort's small cv (light-tailed => aligned reconnection).
     *  Storms are fleet-wide events, so the per-edge down-mean spread does not apply. */
    private double drawDownSpellCohort() {
        return p.downSpellDist.draw(rng, p.downMean, p.cohortCV);
    }

    // ------------------------------------------------------------------------ validation

    private static void requireCv(SpellDistribution dist, double cv, String name) {
        if (!dist.acceptsCv(cv))
            throw new IllegalArgumentException(name + " must be finite and >= 0"
                    + (dist == SpellDistribution.UNIFORM ? " and <= 0.577 (1/sqrt(3)) for UNIFORM" : "")
                    + ", got " + cv);
    }

    private static void requirePositive(double value, String name) {
        if (!Double.isFinite(value) || value <= 0)
            throw new IllegalArgumentException(name + " must be finite and > 0, got " + value);
    }

    private static void requireNonNegative(double value, String name) {
        if (!Double.isFinite(value) || value < 0)
            throw new IllegalArgumentException(name + " must be finite and >= 0, got " + value);
    }

    private static void requireUnitRange(double value, String name) {
        if (!(value >= 0 && value <= 1))
            throw new IllegalArgumentException(name + " must be in [0, 1], got " + value);
    }
}
