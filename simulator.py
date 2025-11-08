
import math
import random
import numpy as np
import pandas as pd

class TCPVariant:
    def __init__(self, name, rtt_ms=100, mss=1):
        self.name = name
        self.rtt = rtt_ms / 1000.0
        self.mss = mss
        # congestion control state
        self.cwnd = 1.0  # in MSS
        self.ssthresh = 64.0
        self.dup_ack_count = 0
        self.in_fast_recovery = False
        self.next_seq = 1
        self.unacked = {}  # seq -> send_time
        self.highest_ack = 0
        # stats
        self.total_sent = 0
        self.total_acked = 0
        self.total_lost = 0
        self.retransmissions = 0

    def on_ack(self, ack_seq, current_time, lost_in_window=0):
        raise NotImplementedError

    def on_timeout(self, current_time):
        # generic timeout reaction similar to Tahoe
        self.ssthresh = max(self.cwnd / 2.0, 1.0)
        self.cwnd = 1.0
        self.dup_ack_count = 0
        self.in_fast_recovery = False
        self.unacked.clear()
        self.next_seq = self.highest_ack + 1
        self.retransmissions += 1

class Tahoe(TCPVariant):
    def on_ack(self, ack_seq, current_time, lost_in_window=0):
        if ack_seq <= self.highest_ack:
            # duplicate ack
            self.dup_ack_count += 1
            return
        self.dup_ack_count = 0
        self.highest_ack = ack_seq
        # remove acked from unacked
        keys = [k for k in self.unacked if k <= ack_seq]
        for k in keys:
            del self.unacked[k]
            self.total_acked += 1
        # congestion control: slow start then congestion avoidance
        if self.cwnd < self.ssthresh:
            # slow start: exponential
            self.cwnd += 1.0
        else:
            # linear increase: additive increase per RTT approximated per ACK
            self.cwnd += 1.0 / max(self.cwnd, 1.0)

class Reno(TCPVariant):
    def on_ack(self, ack_seq, current_time, lost_in_window=0):
        if ack_seq <= self.highest_ack:
            # duplicate ack
            self.dup_ack_count += 1
            # fast retransmit if 3 dup acks
            if self.dup_ack_count == 3:
                # fast retransmit
                self.ssthresh = max(self.cwnd / 2.0, 1.0)
                self.cwnd = self.ssthresh + 3.0
                self.retransmissions += 1
                self.in_fast_recovery = True
            elif self.in_fast_recovery:
                # inflate cwnd for each additional dup ack
                self.cwnd += 1.0
            return
        # new ack
        self.dup_ack_count = 0
        # if in fast recovery and ack acknowledges retransmitted packet, exit FR
        if self.in_fast_recovery and ack_seq > self.highest_ack:
            self.cwnd = max(self.ssthresh, 1.0)
            self.in_fast_recovery = False
        self.highest_ack = ack_seq
        keys = [k for k in self.unacked if k <= ack_seq]
        for k in keys:
            del self.unacked[k]
            self.total_acked += 1
        if self.cwnd < self.ssthresh:
            self.cwnd += 1.0
        else:
            self.cwnd += 1.0 / max(self.cwnd, 1.0)

class NewReno(Reno):
    def on_ack(self, ack_seq, current_time, lost_in_window=0):
        # NewReno improves handling multiple losses by staying in fast recovery until all
        # outstanding packets at time of entering FR are acked.
        if ack_seq <= self.highest_ack:
            self.dup_ack_count += 1
            if self.dup_ack_count == 3:
                self.ssthresh = max(self.cwnd / 2.0, 1.0)
                self.cwnd = self.ssthresh + 3.0
                self.retransmissions += 1
                self.in_fast_recovery = True
            elif self.in_fast_recovery:
                self.cwnd += 1.0
            return
        # new ack
        # if in fast recovery: partial ACKs cause retransmission but stay in FR
        was_in_fr = self.in_fast_recovery
        self.dup_ack_count = 0
        self.highest_ack = ack_seq
        keys = [k for k in self.unacked if k <= ack_seq]
        for k in keys:
            del self.unacked[k]
            self.total_acked += 1
        if was_in_fr:
            # partial ack -> retransmit next unacked but stay in FR (NewReno behavior)
            # approximate by decreasing cwnd modestly but not exiting FR until all acked
            self.cwnd = max(self.ssthresh, 1.0)
            # check if all outstanding are acked to exit FR
            if len(self.unacked) == 0:
                self.in_fast_recovery = False
        else:
            if self.cwnd < self.ssthresh:
                self.cwnd += 1.0
            else:
                self.cwnd += 1.0 / max(self.cwnd, 1.0)

def run_simulation(variant_name='Tahoe', sim_time=20.0, link_bandwidth_pps=100.0,
                   buf_size_pkts=50, rtt_ms=100.0, packet_size_bytes=1000,
                   send_rate_pps=None, random_seed=1):
    random.seed(random_seed)
    np.random.seed(random_seed)
    # instantiate variant
    if variant_name.lower() == 'tahoe':
        tcp = Tahoe('Tahoe', rtt_ms=rtt_ms)
    elif variant_name.lower() == 'reno':
        tcp = Reno('Reno', rtt_ms=rtt_ms)
    elif variant_name.lower() == 'newreno' or variant_name.lower() == 'new_reno':
        tcp = NewReno('NewReno', rtt_ms=rtt_ms)
    else:
        raise ValueError('Unknown variant')

    # time is in seconds, step small for packet granularity
    dt = 0.01
    time = 0.0
    # bottleneck queue
    queue = []
    # link trans time per packet
    transmit_time = 1.0 / link_bandwidth_pps
    # schedule of ack arrivals: list of tuples (arrival_time, seq, is_lost)
    acks = []
    history = {'time': [], 'cwnd': [], 'sent': [], 'acked': [], 'lost': [], 'in_fastrecovery': []}

    next_send_time = 0.0
    # optional application limited send rate (pps)
    send_rate_pps = send_rate_pps or float('inf')

    while time < sim_time:
        # sender: can send up to floor(cwnd) - unacked_count packets, paced by dt and send_rate
        unacked_count = len(tcp.unacked)
        allowed = max(0, math.floor(tcp.cwnd) - unacked_count)
        # pacing: at most send_rate_pps*dt packets this step
        max_paced = math.floor(send_rate_pps * dt)
        to_send = min(allowed, max_paced)
        for _ in range(to_send):
            seq = tcp.next_seq
            tcp.next_seq += 1
            tcp.unacked[seq] = time
            tcp.total_sent += 1
            # enqueue packet to bottleneck; if buffer full -> drop
            if len(queue) >= buf_size_pkts:
                # drop
                tcp.total_lost += 1
                tcp.retransmissions += 1
                # we don't schedule an ack for this packet
            else:
                # packet will take transmit_time and then experience propagation (rtt/2)
                depart = time + transmit_time
                arrival_at_receiver = depart + (tcp.rtt / 2.0)
                # ack will return after total RTT
                ack_time = arrival_at_receiver + (tcp.rtt / 2.0)
                acks.append((ack_time, seq))
                queue.append((seq, depart))
        # process acks whose time has come
        acks_to_process = [a for a in acks if a[0] <= time]
        for ack_time, seq in acks_to_process:
            # normally ack acknowledges seq (cumulative). We'll treat ack as acknowledging that seq.
            # Simulate possible loss on return path with tiny prob (ignored here)
            tcp.on_ack(seq, time)
            acks.remove((ack_time, seq))
        # drain the link queue by removing packets whose depart <= time (they reached receiver)
        queue = [p for p in queue if p[1] > time]
        # detect timeouts: if a packet unacked for > RTO, consider timeout
        # set RTO = 4*RTT approximated
        rto = 4 * tcp.rtt
        timed_out = False
        for seq, send_t in list(tcp.unacked.items()):
            if time - send_t > rto:
                tcp.total_lost += 1
                tcp.on_timeout(time)
                timed_out = True
                break
        # log
        history['time'].append(time)
        history['cwnd'].append(tcp.cwnd)
        history['sent'].append(tcp.total_sent)
        history['acked'].append(tcp.total_acked)
        history['lost'].append(tcp.total_lost)
        history['in_fastrecovery'].append(1 if tcp.in_fast_recovery else 0)
        time += dt

    df = pd.DataFrame(history)
    stats = {
        'sent': int(tcp.total_sent),
        'acked': int(tcp.total_acked),
        'lost': int(tcp.total_lost),
        'retransmissions': int(tcp.retransmissions),
        'final_cwnd': float(tcp.cwnd)
    }
    return df, stats
