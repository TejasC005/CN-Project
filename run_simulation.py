
import matplotlib.pyplot as plt
import pandas as pd
from simulator import run_simulation
import os

def run_and_plot(output_dir):
    variants = ['Tahoe', 'Reno', 'NewReno']
    results = {}
    stats = {}
    for v in variants:
        df, s = run_simulation(variant_name=v, sim_time=20.0,
                               link_bandwidth_pps=100.0, buf_size_pkts=20,
                               rtt_ms=80.0, send_rate_pps=200.0)
        results[v] = df
        stats[v] = s

    # plot cwnd vs time for each variant -- one plot per variant then comparative throughput
    os.makedirs(output_dir, exist_ok=True)
    for v, df in results.items():
        plt.figure()
        plt.plot(df['time'], df['cwnd'])
        plt.title(f'cwnd vs time - {v}')
        plt.xlabel('time (s)')
        plt.ylabel('cwnd (MSS)')
        plt.grid(True)
        plt.savefig(os.path.join(output_dir, f'cwnd_{v}.png'))
        plt.close()

    # comparative cwnd (all on one plot)
    plt.figure()
    for v, df in results.items():
        plt.plot(df['time'], df['cwnd'], label=v)
    plt.title('cwnd vs time - comparative')
    plt.xlabel('time (s)')
    plt.ylabel('cwnd (MSS)')
    plt.legend()
    plt.grid(True)
    plt.savefig(os.path.join(output_dir, 'cwnd_comparative.png'))
    plt.close()

    # throughput estimation: acked bytes over time window -> packets per second approximated from acked counts
    # use final acked count / sim_time as average throughput
    thru = {v: stats[v]['acked'] / (results[v]['time'].iloc[-1]) for v in stats}
    df_stats = pd.DataFrame(stats).T
    df_stats['throughput_pps_est'] = [thru[v] for v in df_stats.index]
    df_stats.to_csv(os.path.join(output_dir, 'summary_stats.csv'))

    return results, df_stats

if __name__ == '__main__':
    res, df_stats = run_and_plot('output')
    print(df_stats)
