import random
import pandas as pd

def simulate_tcp(variant, num_packets=2000, loss_prob=0.05, rtt=100):
    """
    Simulate TCP Tahoe, Reno, or NewReno.
    Returns: cwnd_history (list), stats (pandas.DataFrame)
    """
    cwnd = 1
    ssthresh = 32
    cwnd_history = []
    sent = 0
    acked = 0
    lost = 0
    retransmissions = 0

    while sent < num_packets:
        # Packets sent in this RTT
        packets_this_rtt = min(int(cwnd), num_packets - sent)
        sent += packets_this_rtt
        losses = 0

        for _ in range(packets_this_rtt):
            if random.random() < loss_prob:
                losses += 1

        if losses == 0:  # No loss → ACK all
            acked += packets_this_rtt
            if cwnd < ssthresh:
                # Slow start
                cwnd *= 2
            else:
                # Congestion avoidance
                cwnd += 1
        else:  # Loss detected
            lost += losses
            retransmissions += losses
            ssthresh = max(cwnd // 2, 2)

            if variant == "Tahoe":
                cwnd = 1
            elif variant == "Reno":
                cwnd = ssthresh
            elif variant == "NewReno":
                cwnd = max(cwnd // 2, 1)

        cwnd_history.append(cwnd)

    # Compute throughput estimate (packets per second)
    throughput_pps = acked / (len(cwnd_history) * (rtt / 1000.0))

    stats = pd.DataFrame({
        "sent": [sent],
        "acked": [acked],
        "lost": [lost],
        "retransmissions": [retransmissions],
        "final_cwnd": [cwnd],
        "throughput_pps_est": [throughput_pps]
    }, index=[variant])

    return cwnd_history, stats
