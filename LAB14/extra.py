import gymnasium as gym
import numpy as np
import matplotlib.pyplot as plt
from qlearn import train, evaluate, moving_avg


# Нэмэлт 1: Taxi
def taxi():
    env = gym.make("Taxi-v4")   # v3 нь хуучирсан гэж алдаа өгсөн
    print("төлөв:", env.observation_space.n, " үйлдэл:", env.action_space.n)
    # eps 1.0 -> 0.05 ойролцоогоор 6000 эпизодод хүрнэ
    Q, ret = train(env, 10000, 0.1, 0.99, 0.9995, seed=0)
    ma = moving_avg(ret)
    first_pos = int(np.argmax(ma > 0)) + 100      # цонхны төгсгөлийн эпизод
    print("гүйдэг дундаж эерэг болсон эпизод:", first_pos)
    print("сүүлийн 100 эпизодын сургалтын дундаж:", ret[-100:].mean())

    # eps-гүй үнэлгээ
    env.reset(seed=42)
    total, steps = [], []
    for _ in range(100):
        s, _ = env.reset()
        done, R, t = False, 0, 0
        while not done:
            s, r, terminated, truncated, _ = env.step(int(np.argmax(Q[s])))
            R += r
            t += 1
            done = terminated or truncated
        total.append(R)
        steps.append(t)
    print(f"greedy: дундаж шагнал={np.mean(total):.2f}, дундаж алхам={np.mean(steps):.2f}")

    plt.figure(figsize=(7, 4))
    plt.plot(ma)
    plt.axhline(0, color="gray", lw=0.8)
    plt.xlabel("Episode")
    plt.ylabel("Average return (moving avg, w=100)")
    plt.title("Taxi-v4, Q-learning")
    plt.ylim(-400, 20)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("curve_taxi.png", dpi=150)
    plt.close()


# Нэмэлт 2: SARSA
# Q-learning-ээс ялгаа нь: дараагийн үйлдлийг eps-greedy-ээр урьдчилж сонгоод
# max Q(s2)-ийн оронд Q(s2, a2)-ыг ашиглана
def sarsa(env, episodes, alpha, gamma, eps_decay, eps_min=0.05, seed=0):
    rng = np.random.default_rng(seed)
    nA = env.action_space.n
    Q = np.zeros((env.observation_space.n, nA))
    eps, returns = 1.0, []

    def choose(s):
        if rng.random() < eps:
            return int(rng.integers(nA))
        return int(np.argmax(Q[s] + 1e-9 * rng.random(nA)))

    for ep in range(episodes):
        s, _ = env.reset(seed=int(rng.integers(1_000_000)))
        a = choose(s)
        done, R = False, 0
        while not done:
            s2, r, terminated, truncated, _ = env.step(a)
            a2 = choose(s2)
            future = 0 if terminated else Q[s2, a2]
            Q[s, a] += alpha * (r + gamma * future - Q[s, a])
            s, a = s2, a2
            R += r
            done = terminated or truncated
        eps = max(eps_min, eps * eps_decay)
        returns.append(R)
    return Q, np.array(returns)


def compare():
    env = gym.make("FrozenLake-v1", map_name="4x4", is_slippery=True)
    curves = {"Q-learning": [], "SARSA": []}
    for seed in range(3):
        Qq, rq = train(env, 20000, 0.1, 0.99, 0.9997, seed=seed)
        Qs, rs = sarsa(env, 20000, 0.1, 0.99, 0.9997, seed=seed)
        curves["Q-learning"].append(rq)
        curves["SARSA"].append(rs)
        print(f"seed {seed}: Q-learning greedy={evaluate(env, Qq, 2000, seed=100 + seed):.3f} "
              f"сургалт={rq[-1000:].mean():.3f} | SARSA greedy={evaluate(env, Qs, 2000, seed=100 + seed):.3f} "
              f"сургалт={rs[-1000:].mean():.3f} | бодлого ялгаатай нүд="
              f"{[s for s in range(16) if np.argmax(Qq[s]) != np.argmax(Qs[s]) and Qq[s].any()]}")

    plt.figure(figsize=(7, 4))
    for name, c in curves.items():
        plt.plot(moving_avg(np.mean(c, axis=0), 500), label=name)
    plt.xlabel("Episode")
    plt.ylabel("Success rate (moving avg, w=500)")
    plt.title("FrozenLake slippery: Q-learning vs SARSA (3 seed)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("curve_sarsa.png", dpi=150)
    plt.close()


if __name__ == "__main__":
    print("=== Taxi ===")
    taxi()
    print("\n=== SARSA vs Q-learning ===")
    compare()
