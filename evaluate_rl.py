import os, time, argparse, subprocess
from os.path import join
import numpy as np
import rospy, rospkg
from stable_baselines3 import PPO
from gazebo_simulation import GazeboSimulation
from barn_env import BarnEnv

parser = argparse.ArgumentParser()
parser.add_argument('--world_idx', type=int, default=0)
parser.add_argument('--episodes',  type=int, default=5)
parser.add_argument('--gui',       action='store_true')
args = parser.parse_args()

def compute_distance(p1, p2):
    return ((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)**0.5

os.environ["JACKAL_LASER"]        = "1"
os.environ["JACKAL_LASER_MODEL"]  = "ust10"
os.environ["JACKAL_LASER_OFFSET"] = "-0.065 0 0.01"

rospack   = rospkg.RosPack()
base_path = rospack.get_path('jackal_helper')
os.environ['GAZEBO_PLUGIN_PATH'] = os.path.join(base_path, "plugins")
launch_file = join(base_path, 'launch', 'gazebo_launch.launch')
world_name  = join(base_path, "worlds", "BARN/world_%d.world" % args.world_idx)

INIT_POSITION = [-2.25, 3, 1.57]
GOAL_POSITION = [0, 10]
init_coor = (INIT_POSITION[0], INIT_POSITION[1])
goal_coor = (INIT_POSITION[0]+GOAL_POSITION[0], INIT_POSITION[1]+GOAL_POSITION[1])

gazebo_process = subprocess.Popen([
    'roslaunch', launch_file,
    'world_name:=' + world_name,
    'gui:=' + ("true" if args.gui else "false")
])
time.sleep(5)

rospy.init_node('barn_evaluator', anonymous=True)
rospy.set_param('/use_sim_time', True)

gazebo_sim = GazeboSimulation(init_position=INIT_POSITION)
env        = BarnEnv(gazebo_sim, init_coor, goal_coor)
model      = PPO.load('barn_model')

print(f"\nEvaluating world {args.world_idx} x {args.episodes} episodes\n{'─'*40}")
results = []

for ep in range(args.episodes):
    gazebo_sim.reset()
    time.sleep(0.5)
    obs = env.get_obs()
    steps = collided = 0
    dist  = 999

    while steps < 1000 and not collided and dist > 0.8:
        action, _ = model.predict(obs, deterministic=True)
        env.send_action(action[0], action[1])
        time.sleep(0.1)
        obs      = env.get_obs()
        pos      = env.get_position()
        collided = env.get_collision()
        dist     = compute_distance(pos, goal_coor)
        steps   += 1

    status = "SUCCESS" if dist < 0.8 else "COLLIDED" if collided else "TIMEOUT"
    print(f"  Ep {ep+1}: {status} | steps={steps}")
    results.append(status)

print(f"\n{'─'*40}")
print(f"  Success  : {results.count('SUCCESS')}/{args.episodes}")
print(f"  Collision: {results.count('COLLIDED')}/{args.episodes}")
print(f"  Timeout  : {results.count('TIMEOUT')}/{args.episodes}")
gazebo_process.terminate()
