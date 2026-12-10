import gymnasium as gym
import numpy as np
from qlearn import train, evaluate, ARROW

# Алхам 8: Лаб 13-ын value iteration-ийг FrozenLake дээр ажиллуулж
# Q-learning-ийн бодлоготой харьцуулах

env = gym.make("FrozenLake-v1", map_name="4x4", is_slippery=True)
P = env.unwrapped.P          # P[s][a] = [(p, s2, r, terminated), ...]
nS, nA = 16, 4
HOLES_GOAL = {5, 7, 11, 12, 15}


# нэг төлөв, нэг үйлдлийн хүлээгдэж буй утга
def q_value(V, s, a, gamma):
    return sum(p * (r + gamma * V[s2] * (1 - t)) for p, s2, r, t in P[s][a])


def value_iteration(gamma, eps=1e-10):
    V = np.zeros(nS)
    it = 0
    while True:
        it += 1
        V2 = np.array([max(q_value(V, s, a, gamma) for a in range(nA)) for s in range(nS)])
        if np.max(np.abs(V2 - V)) < eps:
            return V2, it
        V = V2


def get_policy(V, gamma):
    return np.array([int(np.argmax([q_value(V, s, a, gamma) for a in range(nA)]))
                     for s in range(nS)])


def print_grid(pi):
    for i in range(4):
        print(" ".join("-" if i * 4 + j in HOLES_GOAL else str(pi[i * 4 + j]) for j in range(4)))


if __name__ == "__main__":
    V, it = value_iteration(0.99)
    print(f"gamma=0.99: V(0)={V[0]:.4f}  ({it} давталт)")
    V1, it1 = value_iteration(1.0, eps=1e-12)
    print(f"gamma=1.0 : V(0)={V1[0]:.4f}  ({it1} давталт)")
    print("V (gamma=0.99):")
    print(V.reshape(4, 4).round(3))

    pi = get_policy(V, 0.99)
    print("Оновчтой бодлого:")
    print_grid(pi)

    # оновчтой бодлогыг 100 алхмын хязгаартай симуляциар үнэлэх
    Q_opt = np.zeros((nS, nA))
    Q_opt[np.arange(nS), pi] = 1
    print("Оновчтой бодлогын амжилт (20000 эпизод):", evaluate(env, Q_opt, 20000, seed=7))

    # Q-learning-ийн бодлоготой харьцуулах (5 seed)
    for seed in range(5):
        Q, _ = train(env, 20000, 0.1, 0.99, 0.9997, seed=seed)
        pi_q = np.argmax(Q, axis=1)
        cells = [s for s in range(nS) if s not in HOLES_GOAL]
        same = sum(pi_q[s] == pi[s] for s in cells)
        diff = [s for s in cells if pi_q[s] != pi[s]]
        print(f"seed {seed}: таарсан {same}/{len(cells)}  зөрсөн нүд={diff}  "
              f"Q-learning амжилт={evaluate(env, Q, 20000, seed=7):.3f}  maxQ(0)={Q[0].max():.3f}")
    print("Q-learning бодлого (seed 0):")
    Q, _ = train(env, 20000, 0.1, 0.99, 0.9997, seed=0)
    print_grid(np.argmax(Q, axis=1))
