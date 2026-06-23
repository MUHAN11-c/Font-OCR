# 第13章：Docker 与安全合规

> 📅 更新：2026-06-18 | 📂 [返回总目录](README.md) | 📄 [查看合并版](../ROS2_机械臂_工业视觉_全面分析.md)
> 🎯 本文档定位：**学习路线图 + 知识清单 + 教程速查**

---

## 二十四、Docker 容器化部署

### 24.1 ROS2 Docker 最佳实践

```dockerfile
# Dockerfile — ROS2 Humble 生产镜像
FROM ros:humble-ros-base

# 安装依赖
RUN apt-get update && apt-get install -y \
    ros-humble-moveit \
    ros-humble-ros2-control \
    ros-humble-ros2-controllers \
    ros-humble-tf2-ros \
    ros-humble-cv-bridge \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt /tmp/
RUN pip3 install -r /tmp/requirements.txt

# 复制应用代码
COPY --chown=ros:ros ./src /ros2_ws/src

# 编译
RUN /bin/bash -c "source /opt/ros/humble/setup.bash && \
    cd /ros2_ws && colcon build --symlink-install"

# 入口点
COPY entrypoint.sh /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
```

### 24.2 NVIDIA Isaac ROS Docker 部署模式

ISAAC ROS 4.1+ 支持三种部署模式：
- **Docker (推荐)**：完整环境隔离，适合生产部署
- **Virtual Environment**：轻量开发，Python 虚拟环境
- **Bare Metal**：直接安装在宿主机，适合深度定制

### 24.3 Docker Compose 多节点示例

```yaml
# docker-compose.yml — 工业视觉检测系统
version: '3.8'
services:
  camera_driver:
    image: my_ros2_camera:latest
    devices: ["/dev/video0:/dev/video0"]
    network_mode: host
    command: ros2 launch my_app camera.launch.py

  detector:
    image: my_ros2_detector:latest
    runtime: nvidia  # GPU 加速
    network_mode: host
    command: ros2 launch my_app detector.launch.py

  robot_controller:
    image: my_ros2_robot:latest
    network_mode: host
    privileged: true  # 实时线程需要
    command: ros2 launch my_app robot.launch.py

  plc_bridge:
    image: my_ros2_plc:latest
    network_mode: host
    command: ros2 launch my_app plc.launch.py
```

---


## 二十五、ROS2 安全与工业合规

### 25.1 工业安全关键要求

| 安全层面 | ROS2 方案 | 工业标准 |
|----------|----------|----------|
| **通信加密** | SROS2 + DDS-Security (AES-GCM) | IEC 62443 |
| **访问控制** | SROS2 权限策略 (Permission File) | RBAC |
| **数据完整性** | DDS-Security MAC 签名 | IEC 62443-3-3 |
| **安全 PLC 联锁** | 硬件安全回路（独立于 ROS2） | ISO 13849, IEC 62061 |
| **功能安全** | 安全 PLC + 安全速度/力矩限制 | ISO 10218 (工业机器人安全) |
| **日志审计** | rosbag2 + ELK Stack | IEC 62443-2-1 |
| **安全停机和紧急停止** | 硬件 E-Stop（独立于软件） | ISO 13850 |

### 25.2 SROS2 配置示例

```bash
# 生成安全密钥
ros2 security create_keystore my_keystore
ros2 security create_key my_keystore /my_node
ros2 security create_permission my_keystore /my_node

# 启用安全通信
export ROS_SECURITY_KEYSTORE=$(pwd)/my_keystore
export ROS_SECURITY_ENABLE=true
export ROS_SECURITY_STRATEGY=Enforce
```

---



---

### 📋 知识清单：容器化与安全必学

#### Docker 容器化
```
☐ Dockerfile编写: FROM→RUN→COPY→ENTRYPOINT→多阶段构建减小镜像
☐ ROS2 Docker镜像: ros:humble-ros-base→安装MoveIt/ros2_control→编译项目→entrypoint
☐ docker-compose: 多节点编排(相机/检测/控制/PLC)→network_mode: host
☐ NVIDIA Docker: --runtime=nvidia→GPU加速→Jetson/RTX可用
☐ 实时容器: --privileged→PREEMPT_RT→CPU pinning→SCHED_FIFO
☐ 镜像优化: 清理apt缓存→多阶段构建→alpine基础镜像→镜像体积<500MB
☐ ISAAC ROS部署模式: Docker(生产)/Virtual Environment(开发)/Bare Metal(定制)
☐ 边缘K8s: K3s/MicroK8s→轻量Kubernetes→容器编排→滚动更新

【去哪学】
📖 Docker官方文档: https://docs.docker.com/
📖 NVIDIA Docker: https://github.com/NVIDIA/nvidia-docker
📖 ISAAC ROS Docker: https://nvidia-isaac-ros.github.io/
📺 B站搜索: "ROS2 Docker 部署"
```

#### 工业安全
```
☐ SROS2: 生成密钥对→创建权限策略→加密通信(AES-GCM)
☐ DDS-Security: 身份认证+访问控制+数据加密+消息完整性(MAC签名)
☐ 安全PLC: Pilz/Sick→硬件安全回路→独立于ROS2→紧急停止
☐ ISO 10218: 工业机器人安全标准→安全速度限制→安全力矩限制→协作空间定义
☐ ISO 13849: 安全相关控制系统→PL(性能等级)→安全功能
☐ IEC 62443: 工业通信网络安全→纵深防御→分区隔离→安全审计
☐ 日志审计: rosbag2录制→ELK Stack(Elasticsearch+Logstash+Kibana)→回溯分析
☐ 网络隔离: VLAN→ROS2节点在独立子网→防火墙规则→DDS Discovery限制

【去哪学】
📖 SROS2: https://docs.ros.org/en/jazzy/Tutorials/Advanced/Security/Security.html
📖 ISO 10218: 工业机器人安全→Google搜索 "ISO 10218 中文"
📺 B站搜索: "ROS2 安全通信 SROS2"
