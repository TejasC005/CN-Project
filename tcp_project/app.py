import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
from tcp_simulation import simulate_tcp

# Title
st.title("TCP Congestion Control Simulator")
st.markdown("Simulate **Tahoe, Reno, NewReno** congestion control algorithms")

# Sidebar inputs
st.sidebar.header("Simulation Parameters")
variant = st.sidebar.selectbox("Select TCP Variant", ["Tahoe", "Reno", "NewReno"])
num_packets = st.sidebar.slider("Number of packets", 500, 5000, 2000, step=500)
loss_prob = st.sidebar.slider("Packet loss probability", 0.0, 0.3, 0.05, step=0.01)
rtt = st.sidebar.slider("Round Trip Time (ms)", 10, 200, 100, step=10)

# Run simulation
if st.button("Run Simulation"):
    cwnd_history, stats = simulate_tcp(variant,
                                       num_packets=num_packets,
                                       loss_prob=loss_prob,
                                       rtt=rtt)

    # Show stats
    st.subheader("Simulation Results")
    st.dataframe(stats)

    # Plot cwnd vs time
    fig, ax = plt.subplots()
    ax.plot(cwnd_history, label=f"{variant} cwnd")
    ax.set_xlabel("Time (RTTs)")
    ax.set_ylabel("Congestion Window (cwnd)")
    ax.set_title(f"{variant} Congestion Window Growth")
    ax.legend()
    st.pyplot(fig)

# Option: Run all 3 together
if st.checkbox("Compare All Variants"):
    results = []
    fig, ax = plt.subplots()
    for v in ["Tahoe", "Reno", "NewReno"]:
        cwnd_history, stats = simulate_tcp(v, num_packets, loss_prob, rtt)
        results.append(stats)
        ax.plot(cwnd_history, label=v)

    st.subheader("Comparison Results")
    st.dataframe(pd.concat(results))
    ax.set_xlabel("Time (RTTs)")
    ax.set_ylabel("Congestion Window (cwnd)")
    ax.set_title("Comparison of TCP Variants")
    ax.legend()
    st.pyplot(fig)
