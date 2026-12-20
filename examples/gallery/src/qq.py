"""Q-Q plot: 200 delivery times against the quantiles of a normal distribution."""
import statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

rng = np.random.default_rng(8)
sample = np.sort(rng.gamma(shape=3.0, scale=8.0, size=200) + 10)       # right-skewed delivery times in minutes
n = sample.size
probs = (np.arange(1, n + 1) - 0.5) / n                                # plotting positions
normal = statistics.NormalDist()
theory = np.array([normal.inv_cdf(p) for p in probs])                  # standard normal quantiles
q1, q3 = np.quantile(sample, [0.25, 0.75])
slope = (q3 - q1) / (normal.inv_cdf(0.75) - normal.inv_cdf(0.25))      # reference line through the quartiles
intercept = q1 - slope * normal.inv_cdf(0.25)

fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
ax.plot(theory, intercept + slope * theory, color="#e34948", linewidth=1.5, label="what a normal sample would follow")
ax.scatter(theory, sample, s=14, color="#2a78d6", label="delivery times")
ax.set_xlabel("normal quantile (standard deviations from the mean)")
ax.set_ylabel("observed delivery time (minutes)")
ax.legend(loc="upper left", frameon=False, fontsize=9)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(alpha=0.3)
ax.set_title("Slow deliveries are slower than a normal curve predicts", fontsize=12, fontweight="bold", loc="left")
fig.tight_layout()
fig.text(0.995, 0.008, "Source: invented sample data", ha="right", va="bottom", fontsize=7, color="#777")
fig.savefig("qq.png"); print("wrote qq.png")
