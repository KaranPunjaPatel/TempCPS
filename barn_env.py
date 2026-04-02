import time
import rospy
import numpy as np
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from gazebo_simulation import GazeboSimulation

class BarnEnv:
    def __init__(self, gazebo_sim, init_coor, goal_coor):
        self.gazebo_sim = gazebo_sim
        self.init_coor  = init_coor
        self.goal_coor  = goal_coor

        self.cmd_pub = rospy.Publisher(
            '/jackal_velocity_controller/cmd_vel',
            Twist, queue_size=1
        )

        self.scan = np.ones(720, dtype=np.float32) * 10.0
        rospy.Subscriber('/front/scan', LaserScan, self._scan_cb)
        time.sleep(1.0)

    def _scan_cb(self, msg):
        r = np.array(msg.ranges, dtype=np.float32)
        r = np.where(np.isfinite(r), r, 10.0)
        self.scan = np.clip(r, 0.0, 10.0)

    def get_obs(self):
        return self.scan.copy()

    def send_action(self, linear, angular):
        cmd = Twist()
        cmd.linear.x  = float(np.clip(linear,  0.0,  0.5))
        cmd.angular.z = float(np.clip(angular, -1.0,  1.0))
        self.cmd_pub.publish(cmd)

    def stop(self):
        self.cmd_pub.publish(Twist())

    def get_position(self):
        pos = self.gazebo_sim.get_model_state().pose.position
        return (pos.x, pos.y)

    def get_collision(self):
        return self.gazebo_sim.get_hard_collision()
