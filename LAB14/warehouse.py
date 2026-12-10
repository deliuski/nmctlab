import numpy as np
import matplotlib.pyplot as plt
from qlearn import moving_avg

# Алхам 9: өөрийн орчин - 5x5 агуулах
# S - эхлэл, G - ачаа буулгах цэг (+1), # - тавиур (дайрвал байрандаа үлдэнэ),
# X - тос асгарсан газар (орвол эпизод дуусна, шагнал 0)
MAP = [
    "S..#.",
    ".#...",
    ".#X#.",
    "...X.",
    "#...G",
]
MOVES = {0: (0, -1), 1: (1, 0), 2: (0, 1), 3: (-1, 0)}   # зүүн, доош, баруун, дээш
ARROW = {0: "←", 1: "↓", 2: "→", 3: "↑"}


# gymnasium-тай ижил reset/step интерфейстэй жижиг класс
class Warehouse:
    def __init__(self, step_reward=0.0, slip=0.1, max_steps=100):
        self.step_reward = step_reward
        self.slip = slip            # энэ магадлалаар санамсаргүй чиглэл рүү явна
        self.max_steps = max_steps
        self.n_states, self.n_actions = 25, 4
        self.rng = np.random.default_rng(0)

    def reset(self, seed=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        self.pos, self.t = (0, 0), 0
        return 0, {}

    def step(self, a):
        if self.rng.random() < self.slip:
            a = int(self.rng.integers(4))
        r, c = self.pos
        dr, dc = MOVES[a]
        nr, nc = r + dr, c + dc
        if 0 <= nr < 5 and 0 <= nc < 5 and MAP[nr][nc] != "#":
            self.pos = (nr, nc)
        self.t += 1
        cell = MAP[self.pos[0]][self.pos[1]]
        terminated = cell in "GX"
        reward = 1.0 if cell == "G" else (0.0 if cell == "X" else self.step_reward)
        truncated = self.t >= self.max_steps
        return self.pos[0] * 5 + self.pos[1], reward, terminated, truncated, {}


# qlearn.train-тэй адилхан, зөвхөн орчны хэмжээг өөрөөр авна
def train(env, episodes, alpha, gamma, eps_decay, eps_min=0.05, seed=0):
    rng = np.random.default_rng(seed)
    Q = np.zeros((env.n_states, env.n_actions))
    eps, returns = 1.0, []
    for ep in range(episodes):
        s, _ = env.reset(seed=int(rng.integers(1_000_000)))
        done, success = False, 0
        while not done:
            if rng.random() < eps:
                a = int(rng.integers(4))
            else:
                a = int(np.argmax(Q[s] + 1e-9 * rng.random(4)))
            s2, r, terminated, truncated, _ = env.step(a)
            future = 0 if terminated else np.max(Q[s2])
            Q[s, a] += alpha * (r + gamma * future - Q[s, a])
            s = s2
            done = terminated or truncated
            success = 1 if r == 1.0 else success
        eps = max(eps_min, eps * eps_decay)
        returns.append(success)
    return Q, np.array(returns)


# амжилт ба дундаж алхам. Q=None бол санамсаргүй агент
def run(env, Q=None, n=2000, seed=5):
    rng = np.random.default_rng(seed)
    env.reset(seed=seed)
    wins, steps = 0, []
    for _ in range(n):
        s, _ = env.reset()
        done = False
        while not done:
            a = int(rng.integers(4)) if Q is None else int(np.argmax(Q[s]))
            s, r, terminated, truncated, _ = env.step(a)
            done = terminated or truncated
        if r == 1.0:
            wins += 1
            steps.append(env.t)
    return wins / n, (np.mean(steps) if steps else 0)


def policy_grid(Q):
    rows = []
    for i in range(5):
        row = []
        for j in range(5):
            c = MAP[i][j]
            row.append(c if c in "#XG" else ARROW[int(np.argmax(Q[i * 5 + j]))])
        rows.append(" ".join(row))
    return "\n".join(rows)


if __name__ == "__main__":
    print("Санамсаргүй агент: амжилт=%.3f, дундаж алхам=%.1f" % run(Warehouse()))

    results = {}
    for sr in (0.0, -0.01):
        wins, lens, curves = [], [], []
        for seed in range(3):
            env = Warehouse(step_reward=sr)
            Q, ret = train(env, 8000, 0.1, 1.0, 0.999, seed=seed)
            w, l = run(Warehouse(step_reward=sr), Q, seed=50 + seed)
            wins.append(w)
            if w > 0:
                lens.append(l)
            curves.append(ret)
            if seed == 0:
                print(f"\nалхмын шагнал={sr}, seed 0 бодлого:")
                print(policy_grid(Q))
                print("max Q(эхлэл) = %.3f" % Q[0].max())
        results[sr] = np.mean(curves, axis=0)
        print(f"алхмын шагнал={sr}: амжилт={np.round(wins, 3)} дундаж={np.mean(wins):.3f}, "
              f"зорилгод хүрэх дундаж алхам={np.mean(lens) if lens else 0:.1f}")

    plt.figure(figsize=(7, 4))
    for sr, c in results.items():
        plt.plot(moving_avg(c), label=f"алхмын шагнал = {sr}")
    plt.xlabel("Episode")
    plt.ylabel("Success rate (moving avg, w=100)")
    plt.title("5x5 агуулах, slip = 0.1, gamma = 1.0 (3 seed дундаж)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("curve_warehouse.png", dpi=150)
    plt.close()
