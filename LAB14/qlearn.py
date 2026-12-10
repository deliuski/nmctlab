import gymnasium as gym
import numpy as np
import matplotlib.pyplot as plt

# FrozenLake 4x4 газрын зураг
# S F F F
# F H F H
# F F F H
# H F F G


# Алхам 1: санамсаргүй агент
def random_agent(is_slippery, n=5000):
    env = gym.make("FrozenLake-v1", map_name="4x4", is_slippery=is_slippery)
    print(f"is_slippery={is_slippery}  төлөв={env.observation_space.n}  үйлдэл={env.action_space.n}")
    env.reset(seed=0)
    env.action_space.seed(0)
    wins = 0
    for _ in range(n):
        s, _ = env.reset()
        done = False
        while not done:
            s, r, terminated, truncated, _ = env.step(env.action_space.sample())
            done = terminated or truncated
        wins += r
    env.close()
    return wins / n


# Алхам 2: гар тооцоог кодоор шалгах
def hand_check():
    Q = np.zeros((16, 4))
    alpha, gamma = 0.8, 0.95
    # (s, a, r, s2, terminated)
    steps = [(14, 2, 1, 15, True), (10, 1, 0, 14, False),
             (14, 2, 1, 15, True), (13, 2, 0, 14, False)]
    for s, a, r, s2, term in steps:
        future = 0 if term else np.max(Q[s2])
        Q[s, a] += alpha * (r + gamma * future - Q[s, a])
        print(f"Q({s},{a}) = {Q[s, a]:.4f}")


# Алхам 3: Q-learning
def train(env, episodes, alpha, gamma, eps_decay, eps_min=0.05, seed=0):
    rng = np.random.default_rng(seed)
    Q = np.zeros((env.observation_space.n, env.action_space.n))
    eps = 1.0
    returns = []
    for ep in range(episodes):
        s, _ = env.reset(seed=int(rng.integers(1_000_000)))
        done = False
        R = 0
        while not done:
            # eps-greedy. Q тэнцүү үед үргэлж 0 сонгохгүйн тулд жаахан шуугиан нэмсэн
            if rng.random() < eps:
                a = int(rng.integers(env.action_space.n))
            else:
                a = int(np.argmax(Q[s] + 1e-9 * rng.random(env.action_space.n)))

            s2, r, terminated, truncated, _ = env.step(a)

            # нүх, зорилго дээр ирээдүй байхгүй. truncated бол төгсгөл биш
            future = 0 if terminated else np.max(Q[s2])
            Q[s, a] += alpha * (r + gamma * future - Q[s, a])

            s = s2
            R += r
            done = terminated or truncated
        eps = max(eps_min, eps * eps_decay)
        returns.append(R)
    return Q, np.array(returns)


# greedy бодлогыг eps-гүйгээр үнэлэх
def evaluate(env, Q, n=1000, seed=123):
    wins = 0
    s, _ = env.reset(seed=seed)
    for _ in range(n):
        s, _ = env.reset()
        done = False
        while not done:
            s, r, terminated, truncated, _ = env.step(int(np.argmax(Q[s])))
            done = terminated or truncated
        wins += r
    return wins / n


# эхлэлээс greedy бодлогоор явсан зам (тодорхой орчинд)
def greedy_path(env, Q):
    s, _ = env.reset(seed=0)
    path = [s]
    done = False
    while not done and len(path) < 30:
        s, r, terminated, truncated, _ = env.step(int(np.argmax(Q[s])))
        path.append(s)
        done = terminated or truncated
    return path


def moving_avg(x, w=100):
    return np.convolve(x, np.ones(w) / w, mode="valid")


ARROW = {0: "←", 1: "↓", 2: "→", 3: "↑"}


def show_policy(env, Q):
    desc = env.unwrapped.desc.astype(str)
    for i in range(4):
        row = []
        for j in range(4):
            c = desc[i, j]
            row.append(c if c in "HG" else ARROW[int(np.argmax(Q[i * 4 + j]))])
        print(" ".join(row))


if __name__ == "__main__":
    np.set_printoptions(precision=3, suppress=True)

    print("=== Алхам 1 ===")
    for sl in (False, True):
        print("  санамсаргүй агентын амжилт:", random_agent(sl))

    print("\n=== Алхам 2 ===")
    hand_check()

    print("\n=== Алхам 3: 50 эпизод ===")
    env = gym.make("FrozenLake-v1", map_name="4x4", is_slippery=False)
    Q, ret = train(env, 50, 0.8, 0.95, 0.999)
    print("Q shape:", Q.shape, " returns:", len(ret))
    print("эерэг Q-тэй төлөв:", sorted(set(np.where(Q > 0)[0].tolist())))
    print("нүх/зорилгын Q:", Q[[5, 7, 11, 12, 15]].sum())

    print("\n=== Алхам 4: тодорхой орчин ===")
    for seed in range(5):
        Q, ret = train(env, 2000, 0.8, 0.95, 0.999, seed=seed)
        print(f"seed {seed}: greedy={evaluate(env, Q, seed=100 + seed):.3f}  maxQ(0)={Q[0].max():.4f}  "
              f"сүүлийн 100 дундаж={ret[-100:].mean():.2f}")
    Q, ret = train(env, 2000, 0.8, 0.95, 0.999, seed=0)
    print("Эцсийн Q (seed 0):")
    print(Q)
    path = greedy_path(env, Q)
    print("зам:", path, " алхам:", len(path) - 1)
    show_policy(env, Q)

    print("\n=== Алхам 5: сургалтын муруй ===")
    all_ret = []
    for seed in range(5):
        _, ret = train(env, 500, 0.8, 0.95, 0.99, seed=seed)
        all_ret.append(ret)
    all_ret = np.array(all_ret)
    blocks = all_ret.reshape(5, 5, 100).mean(axis=2)   # (seed, 100-ийн хэсэг)
    print("seed бүрээр:\n", blocks)
    print("5 seed-ийн дундаж:", blocks.mean(axis=0))

    plt.figure(figsize=(7, 4))
    for seed in range(5):
        plt.plot(moving_avg(all_ret[seed]), alpha=0.35, lw=1)
    plt.plot(moving_avg(all_ret.mean(axis=0)), color="k", lw=2, label="5 seed дундаж")
    plt.xlabel("Episode")
    plt.ylabel("Success rate (moving avg, w=100)")
    plt.title("FrozenLake 4x4, is_slippery=False")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("curve_det.png", dpi=150)
    plt.close()

    print("\n=== Алхам 6: гулгамтгай орчин ===")
    env_s = gym.make("FrozenLake-v1", map_name="4x4", is_slippery=True)
    slip_ret = []
    for seed in range(5):
        Q, ret = train(env_s, 20000, 0.1, 0.99, 0.9997, seed=seed)
        slip_ret.append(ret)
        print(f"seed {seed}: greedy={evaluate(env_s, Q, 2000, seed=100 + seed):.3f}  "
              f"сүүлийн 1000 сургалтын дундаж={ret[-1000:].mean():.3f}")
        if seed == 0:
            show_policy(env_s, Q)

    plt.figure(figsize=(7, 4))
    plt.plot(moving_avg(slip_ret[0]), lw=1, label="seed 0")
    plt.plot(moving_avg(np.mean(slip_ret, axis=0)), color="k", lw=1.5, label="5 seed дундаж")
    plt.xlabel("Episode")
    plt.ylabel("Success rate (moving avg, w=100)")
    plt.title("FrozenLake 4x4, is_slippery=True")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("curve_slip.png", dpi=150)
    plt.close()

    print("\n=== Алхам 7: параметрийн туршилт ===")
    tests = [("alpha", 0.01), ("alpha", 0.1), ("alpha", 0.5),
             ("gamma", 0.5), ("gamma", 0.9), ("gamma", 0.99)]
    for name, val in tests:
        alpha = val if name == "alpha" else 0.1
        gamma = val if name == "gamma" else 0.99
        res = []
        for seed in range(3):
            Q, _ = train(env_s, 10000, alpha, gamma, 0.9995, seed=seed)
            res.append(evaluate(env_s, Q, 2000, seed=100 + seed))
        print(f"{name}={val}: {res}  дундаж={np.mean(res):.3f}")
