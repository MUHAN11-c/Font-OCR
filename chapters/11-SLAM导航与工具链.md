# 第11章：SLAM 导航与工具链

> 📅 更新：2026-06-18 | 📂 [返回总目录](README.md) | 📄 [查看合并版](../ROS2_机械臂_工业视觉_全面分析.md)
> 🎯 本文档定位：**学习路线图 + 知识清单 + 教程速查**

---

## 十六、SLAM 与自主导航

### 16.1 移动机械臂核心技术栈

在工业场景中，移动机械臂 (Mobile Manipulator) 需同时具备「自主移动」和「精确定位」能力：

```
传感器 (LiDAR/RGB-D) → slam_toolbox → /map + tf(map→odom)
                                           ↓
                         Nav2 (Global/Local Planner + Behavior Tree)
                                           ↓
                        cmd_vel → ros2_control → 移动底盘 (AGV/AMR)
```

### 16.2 最热门项目

| 项目 | Stars | 核心能力 | 链接 |
|------|-------|----------|------|
| **slam_toolbox** | **2,409** | ROS2 官方 SLAM，终身建图，多机器人 | [GitHub](https://github.com/SteveMacenski/slam_toolbox) |
| **navigation2 (Nav2)** | — | 全局/局部规划、行为树、避障、AMCL | [GitHub](https://github.com/ros-navigation/navigation2) |
| **ros2-slam-auto-navigation** | **65** | SLAM + Nav2 完整示例 | [GitHub](https://github.com/taherfattahi/ros2-slam-auto-navigation) |
| **isaac_ros_visual_slam** | — | NVIDIA GPU 加速视觉 SLAM (cuVSLAM) | [NVIDIA Isaac](https://nvidia-isaac-ros.github.io/) |

---


## 十七、多机器人协同

### 17.1 工业多机器人调度

工厂/仓库中往往有数十台异构机器人（AMR、机械臂、叉车）同时运行，需要统一的任务调度、交通管理和资源共享。

### 17.2 Open-RMF 核心概念

```
任务请求 → Dispatcher 广播竞标 → 各 Fleet Adapter 出价
    → 中标 Fleet 执行导航 → Traffic Schedule 避免冲突
    → 电梯/门禁基础设施自动化协同
```

### 17.3 最热门项目

| 项目 | 核心能力 | 链接 |
|------|----------|------|
| **open-rmf/rmf** | 异构机器人互操作框架，竞标式任务分配，交通调度 | [GitHub](https://github.com/open-rmf) |
| **open-rmf/rmf_demos** | 酒店/机场/医院场景多机协作演示 | [GitHub](https://github.com/open-rmf/rmf_demos) |

---


## 十八、机器人可视化与数据平台

### 18.1 为什么需要专业可视化？

机器人产生多模态数据（图像、点云、IMU、关节状态、TF 树），需要专业工具进行实时监控、回放分析和团队协作。

### 18.2 Foxglove vs Rerun vs RViz2

| 特性 | Foxglove | Rerun | RViz2 |
|------|----------|-------|-------|
| 集成方式 | ROS 原生 (Zero config) | SDK/桥接 | ROS2 官方 |
| 数据格式 | MCAP 原生 | MCAP + RRD | rosbag2 |
| 协作 | 云端共享 + 注释 | 侧重本地 | 本地 |
| 最佳场景 | 团队协作、产线监控 | 自定义调试管线 | 开发调试 |
| 扩展性 | 20+ 面板类型 | 代码优先灵活 | Marker/Interactive |
| 链接 | [foxglove.dev](https://foxglove.dev) | [rerun.io](https://rerun.io) | [ros2/rviz](https://github.com/ros2/rviz) |

---


## 十九、Micro-ROS 嵌入式集成

### 19.1 为什么需要 Micro-ROS？

工业机器人的电机驱动、传感器采集、安全联锁通常运行在 MCU（STM32/ESP32）上，Micro-ROS 让这些底层设备直接作为 ROS 2 节点，无需中间网关。

### 19.2 架构

```
MCU (FreeRTOS/Zephyr/NuttX)
  micro-ROS Client (rcl + micro XRCE-DDS)
  UART / USB / UDP / WiFi
       ▼
  Host PC (Linux)
  micro-ROS Agent → DDS → ROS 2 其他节点
```

### 19.3 最热门项目

| 项目 | Stars | 平台 | 链接 |
|------|-------|------|------|
| micro_ros_arduino | **562** | Arduino (Portenta H7, Nano RP2040, ESP32) | [GitHub](https://github.com/micro-ROS/micro_ros_arduino) |
| micro_ros_setup | **495** | 跨平台构建工具 | [GitHub](https://github.com/micro-ROS/micro_ros_setup) |
| micro_ros_espidf_component | **403** | ESP32 IDF 原生组件 | [GitHub](https://github.com/micro-ROS/micro_ros_espidf_component) |
| micro_ros_platformio | **324** | PlatformIO 集成 | [GitHub](https://github.com/micro-ROS/micro_ros_platformio) |
| micro_ros_stm32cubemx_utils | **265** | STM32CubeMX/IDE 工具 | [GitHub](https://github.com/micro-ROS/micro_ros_stm32cubemx_utils) |
| micro_ros_raspberrypi_pico_sdk | **237** | RP2040 Pico SDK | [GitHub](https://github.com/micro-ROS/micro_ros_raspberrypi_pico_sdk) |

---


## 二十、数据录播

### 20.1 常用命令

```bash
# 录制 (MCAP 格式推荐)
ros2 bag record -s mcap --all

# 回放
ros2 bag play -s mcap data.mcap

# db3 → mcap 转换
ros2 bag convert -i input.db3 -o output.mcap

# 选择性录制
ros2 bag record -s mcap /camera/color /joint_states /tf

# 压缩录制 (zstd)
ros2 bag record -s mcap --compression-mode file --compression-format zstd --all
```

### 20.2 最热门项目

| 项目 | Stars | 核心能力 | 链接 |
|------|-------|----------|------|
| **rosbag2** | **403** | ROS2 官方录播，MCAP/sqlite3 双后端 | [GitHub](https://github.com/ros2/rosbag2) |
| **mcap** | — | 模块化容器格式，Foxglove/Web 直接播放 | [mcap.dev](https://mcap.dev) |

---


## 二十一、Zenoh 下一代中间件

### 21.1 为什么需要 Zenoh？

传统 DDS 在广域网、WiFi 不稳定、数千节点、跨云边端场景下存在局限。Zenoh 提供更轻量、低延迟、支持分布式查询的替代方案。**ROS 2 Kilted Kaiju 已将 Zenoh 列为 Tier 1 支持的 RMW。**

### 21.2 启用方式

```bash
sudo apt install ros-jazzy-rmw-zenoh-cpp

# 启动 Zenoh Router
ros2 run rmw_zenoh_cpp rmw_zenohd

# 切换到 Zenoh
export RMW_IMPLEMENTATION=rmw_zenoh_cpp

# 正常运行 ROS 2 节点即可
ros2 run demo_nodes_cpp talker
```

### 21.3 最热门项目

| 项目 | Stars | 核心能力 | 链接 |
|------|-------|----------|------|
| **rmw_zenoh** | **451** | ROS 2 Zenoh RMW 实现 | [GitHub](https://github.com/ros2/rmw_zenoh) |

---


---

### 📋 知识清单：移动操作机器人必学

#### SLAM 与导航
```
☐ slam_toolbox: 激光SLAM→在线建图(同步定位与建图)→保存/加载地图→终身建图
☐ Cartographer: Google→2D/3D SLAM→回环检测→子图拼接→高精度
☐ cuVSLAM(NVIDIA): GPU加速视觉SLAM→实时性极好
☐ Nav2全局规划: A*/Dijkstra→全局最优路径
☐ Nav2局部规划: DWB/Regulated Pure Pursuit→动态避障→速度平滑
☐ AMCL定位: 蒙特卡洛粒子滤波→已知地图中定位
☐ Behavior Tree导航: Nav2行为树→定位→规划→避障→恢复行为

【去哪学】
📁 slam_toolbox: https://github.com/SteveMacenski/slam_toolbox (2,409⭐)
📖 Nav2文档: https://docs.nav2.org/
📺 B站搜索: "ROS2 SLAM 建图导航"

#### 多机器人协同
```
☐ Open-RMF: 异构机器人互操作→竞标式任务分配→交通调度
☐ Fleet Adapter: 每种机器人→注册到RMF→出价竞标任务
☐ Traffic Schedule: 冲突检测→交通管制→避免碰撞
☐ 基础设施协同: 电梯/自动门→RMF API→自动化联动
```

#### 可视化与调试
```
☐ Foxglove: ROS原生→MCAP格式→20+面板→云端共享→团队协作
☐ Rerun: 代码优先→Rust SDK→WASM浏览器运行→自定义数据管线
☐ RViz2: ROS官方→TF/URDF/Marker→交互式操作机器人
```

#### 嵌入式与中间件
```
☐ micro-ROS: MCU(STM32/ESP32)直接作为ROS2节点→UART/USB/WiFi连接
☐ Zenoh: 下一代RMW→广域网/不稳定WiFi/数千节点→Kilted Kaiju Tier 1
☐ MCAP格式: 模块化容器→自包含消息定义→Foxglove直接播放→推荐替换db3
☐ rosbag2: 录播→MCAP/sqlite3双后端→zstd压缩
```

### 🎯 复刻移动操作项目指南

| 项目 | 必需知识 | 典型流程 |
|------|---------|---------|
| AGV搬运 | SLAM+Nav2 | 建图→AMCL定位→Nav2规划→cmd_vel控制 |
| 移动机械臂 | SLAM+Nav2+MoveIt2 | 导航到工位→视觉定位→机械臂操作 |
| 多机仓库 | Open-RMF | Fleet注册→任务广播→竞标→执行→交通调度 |
