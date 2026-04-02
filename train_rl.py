import os, time, random, argparse, subprocess
from os.path import join
import numpy as np
import rospy, rospkg
import torch
import gymnasium as gym
from gymnasium import spaces
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from gazebo_simulation import GazeboSimulation
from barn_env import BarnEnv

parser = argparse.ArgumentParser()
parser.add_argument('--world_idx', type=int, default=0)
parser.add_argument('--resume',    action='store_true')
parser.add_argument('--timesteps', type=int, default=500_000)
parser.add_argument('--gui',       action='store_true')
args = parser.parse_args()

TRAIN_WORLDS    = list(range(0, 200))
STEPS_PER_WORLD = 10_000
INIT_POSITION   = [-2.25, 3, 1.57]
GOAL_POSITION   = [0, 10]

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"\n{'='*40}\n  Device: {device.upper()}\n{'='*40}\n")

os.environ["JACKAL_LASER"]        = "1"
os.environ["JACKAL_LASER_MODEL"]  = "ust10"
os.environ["JACKAL_LASER_OFFSET"] = "-0.065 0 0.01"

rospack   = rospkg.RosPack()
base_path = rospack.get_path('jackal_helper')
os.environ['GAZEBO_PLUGIN_PATH'] = os.path.join(base_path, "plugins")
launch_file = join(base_path, 'launch', 'gazebo_launch.launch')

def compute_distance(p1, p2):
    return ((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)**0.5

gazebo_process = None

def launch_world(world_idx):
    global gazebo_process
    try:
        gazebo_process.terminate()
        gazebo_process.wait()
    except Exception:
        pass
    subprocess.run(['pkill', '-9', '-f', 'gzserver'], capture_output=True)
    subprocess.run(['pkill', '-9', '-f', 'gzclient'], capture_output=True)
    subprocess.run(['pkill', '-9', '-f', 'roslaunch'], capture_output=True)
    subprocess.run(['pkill', '-9', '-f', 'rosmaster'], capture_output=True)
    time.sleep(3)
    world_name = join(base_path, "worlds", "BARN/world_%d.world" % world_idx)
    print(f"  >> Launching world {world_idx}")
    p = subprocess.Popen([
        'roslaunch', launch_file,
        'world_name:=' + world_name,
        'gui:=' + ("true" if args.gui else "false")
    ])
    time.sleep(10)
    return p

gazebo_process = launch_world(args.world_idx)

rospy.init_node('barn_trainer', anonymous=True)
rospy.set_param('/use_sim_time', True)

gazebo_sim = GazeboSimulation(init_position=INIT_POSITION)
init_coor  = (INIT_POSITION[0], INIT_POSITION[1])
goal_coor  = (INIT_POSITION[0]+GOAL_POSITION[0], INIT_POSITION[1]+GOAL_POSITION[1])
barn_env   = BarnEnv(gazebo_sim, init_coor, goal_coor)

class BarnGymEnv(gym.Env):
    def __init__(self):
        super().__init__()
        self.observation_space = spaces.Box(low=0.0, high=10.0, shape=(720,), dtype=np.float32)
        self.action_space      = spaces.Box(low=np.array([0.0,-1.0]), high=np.array([0.5,1.0]), dtype=np.float32)
        self.max_steps = 1000
        self.steps     = 0
        self._prev_dist = None

    def reset(self, seed=None, options=None):
        gazebo_sim.reset()
        time.sleep(0.5)
        self.steps      = 0
        self._prev_dist = None
        return barn_env.get_obs(), {}

    def step(self, action):
        barn_env.send_action(action[0], action[1])
        time.sleep(0.1)
        obs      = barn_env.get_obs()
        pos      = barn_env.get_position()
        collided = barn_env.get_collision()
        dist     = compute_distance(pos, goal_coor)
        self.steps += 1
        reward = -0.1
        if self._prev_dist is not None:
            reward += (self._prev_dist - dist) * 10.0
        self._prev_dist = dist
        terminated = False
        if dist < 0.8:
            reward += 200.0
            terminated = True
        if collided:
            reward -= 50.0
            terminated = True
        truncated = self.steps >= self.max_steps
        return obs, reward, terminated, truncated, {"collided": collided, "dist": dist}

    def close(self):
        barn_env.stop()

gym_env = BarnGymEnv()

checkpoint_cb = CheckpointCallback(
    save_freq=5_000, save_path='/output/checkpoints/',
    name_prefix='barn_ppo', verbose=1
)

if args.resume and os.path.exists('barn_model.zip'):
    print(">> Resuming from barn_model.zip")
    model = PPO.load('barn_model', env=gym_env, device=device)
else:
    print(">> Starting fresh model")
    model = PPO(
        policy='MlpPolicy', env=gym_env,
        learning_rate=3e-4, n_steps=2048, batch_size=64,
        n_epochs=10, gamma=0.99, gae_lambda=0.95,
        clip_range=0.2, verbose=1, device=device,
        # tensorboard_log='./tb_logs/'
    )

print(f"\n>> Training for {args.timesteps:,} total timesteps\n")
done_steps = 0
block      = 0
world_idx  = args.world_idx

while done_steps < args.timesteps:
    steps = min(STEPS_PER_WORLD, args.timesteps - done_steps)
    print(f"\n[Block {block}] World {world_idx} | Done: {done_steps:,}/{args.timesteps:,}")
    model.learn(total_timesteps=steps, reset_num_timesteps=False, callback=checkpoint_cb)
    done_steps += steps
    block      += 1
    model.save('/output/barn_model')
    world_idx      = random.choice(TRAIN_WORLDS)
    gazebo_process = launch_world(world_idx)
    time.sleep(2)

model.save('/output/barn_model')
print("\n>> Done! Run: python3 evaluate_rl.py --world_idx 0")
gazebo_process.terminate()
