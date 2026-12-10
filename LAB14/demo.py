import sys
import gymnasium as gym
import numpy as np
from qlearn import train

# сургасан агентыг нэг эпизод ажиллуулаад алхам бүрийн Q-г хэвлэх
# python demo.py        -> тодорхой орчин
# python demo.py slip   -> гулгамтгай орчин
slip = len(sys.argv) > 1 and sys.argv[1] == "slip"
env = gym.make("FrozenLake-v1", map_name="4x4", is_slippery=slip, render_mode="ansi")

if slip:
    Q, _ = train(env, 20000, 0.1, 0.99, 0.9997, seed=0)
else:
    Q, _ = train(env, 2000, 0.8, 0.95, 0.999, seed=0)

names = ["зүүн", "доош", "баруун", "дээш"]
s, _ = env.reset(seed=1)
print(env.render())
done = False
while not done:
    a = int(np.argmax(Q[s]))
    print(f"төлөв {s}: Q = {np.round(Q[s], 3)} -> {names[a]}")
    s, r, terminated, truncated, _ = env.step(a)
    print(env.render())
    done = terminated or truncated
print("шагнал:", r)
