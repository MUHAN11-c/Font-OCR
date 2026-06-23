# ROS2 工业机械臂 + 机器视觉 — 最热门项目与完整学习路线

> 📅 更新：2026-06-18 | 🎯 学习路线图 + 知识清单 + 教程速查 | 📂 [分章节版](chapters/README.md)

---

## 📑 目录

| 1 | [零基础入门](chapters/01-零基础入门.md) |
| 2 | [项目导航与技术全景](chapters/02-项目导航与技术全景.md) |
| 3 | [ROS2核心基础](chapters/03-ROS2核心基础.md) |
| 4 | [计算机视觉与3D感知](chapters/04-计算机视觉与3D感知.md) |
| 5 | [手眼标定与抓取控制](chapters/05-手眼标定与抓取控制.md) |
| 6 | [任务编排与工业通信](chapters/06-任务编排与工业通信.md) |
| 7 | [生产部署与优化](chapters/07-生产部署与优化.md) |
| 8 | [AI大模型与机器人学习](chapters/08-AI大模型与机器人学习.md) |
| 9 | [工业异常检测](chapters/09-工业异常检测.md) |
| 10 | [3DGS与场景重建](chapters/10-3DGS与场景重建.md) |
| 11 | [SLAM导航与工具链](chapters/11-SLAM导航与工具链.md) |
| 12 | [MLOps与数字孪生](chapters/12-MLOps与数字孪生.md) |
| 13 | [Docker与安全合规](chapters/13-Docker与安全合规.md) |
| 14 | [工业场景与全栈汇总](chapters/14-工业场景与全栈汇总.md) |
| 15 | [学习路径与资源大全](chapters/15-学习路径与资源大全.md) |
| 16 | [实操项目合集](chapters/16-实操项目合集.md) |

---

## 零、ROS2 零基础 → 完整知识体系清单

> 🎯 本章目的：明确从零开始需要学什么（WHAT）、按什么顺序学（ORDER）、学完能做什么（OUTPUT）。
> 📌 具体的命令、代码、安装步骤请去各教程网站/视频/B站/书籍中学习，本章只给出 **知识地图**。

---

### 0.1 ROS2 是什么？—— 一句话 + 一张图

ROS2 = 机器人领域的「通信中间件」，让机器人的各个程序（相机、检测、控制、PLC）能互相通信。

**核心通信机制对比（必须理解这四种的区别）：**

| 机制 | 方向 | 有无回复 | 类比 | 典型用途 |
|------|------|---------|------|----------|
| **Topic** | 单向广播 | 无 | 收音机广播 | 相机持续发图像 → 检测程序持续接收 |
| **Service** | 双向一问一答 | 有 | 前台咨询 | 查询当前关节角度 → 返回角度值 |
| **Action** | 带反馈的异步任务 | 有 + 进度 | 外卖配送 | 机械臂移动到目标点（可中途取消） |
| **Parameter** | 读写共享 | 无 | 公告栏 | 运行时修改「最大速度」参数 |

### 0.2 ROS2 vs ROS1 为什么工业界选 ROS2？

| 维度 | ROS1 | ROS2 |
|------|------|------|
| 实时性 | ❌ | ✅ PREEMPT_RT 实时内核 |
| 多机器人 | ❌ 单 Master | ✅ DDS 去中心化 |
| 安全加密 | ❌ | ✅ SROS2 |
| 工业协议 | 需要桥接 | 原生 OPC UA/EtherNet/IP 支持 |
| 维护状态 | 2025.5 终止 | Jazzy LTS 至 2029 |

### 0.3 零基础前置知识清单（进入 ROS2 前必学）

在开始学 ROS2 之前，需要掌握以下 3 项基础技能。**不需要精通**，能看懂、会照做就行：

#### 前置 A：Linux 终端操作 → 约 2 小时

| 必须掌握的技能 | 具体学什么 |
|--------------|-----------|
| 文件系统导航 | `cd` `ls` `pwd` `mkdir` `rm` `cp` `mv` `touch` |
| 文件编辑 | `nano`（最简单）或 `gedit`（图形化）|
| 包管理 | `sudo apt update` `sudo apt install` |
| 环境变量 | `export`、`~/.bashrc`、`source` 的含义 |
| 权限 | `chmod`、`sudo` 的含义 |

> 📖 推荐教程：TU Delft Linux Manual → https://manual.ro47003.me.tudelft.nl/linux_manual/
> 📺 视频搜索：B站搜 "Linux 基础入门"

#### 前置 B：Python 最简语法 → 约 3 小时

| 必须掌握的技能 | 具体学什么 | 在 ROS2 中的用途 |
|--------------|-----------|-----------------|
| 变量与类型 | `int` `float` `str` `list` `dict` | 存储传感器数据、关节角度 |
| 函数 | `def func(args): return val` | 回调函数（收到消息时执行）|
| 类 | `class MyNode(Node):` | ROS2 节点就是一个类 |
| import | `import rclpy` | 导入 ROS2 库 |
| pip | `pip install <package>` | 安装 Python 依赖 |

> 📺 视频搜索：B站搜 "Python 零基础入门"（只看前 5 集即可）

#### 前置 C：Git 最简用法 → 约 1 小时

| 必须掌握的技能 | 具体学什么 |
|--------------|-----------|
| 下载代码 | `git clone <url>` |
| 更新代码 | `git pull` |
| 提交修改 | `git add .` → `git commit -m "说明"` → `git push` |

### 0.4 ROS2 核心知识体系（按学习顺序排列）

#### 阶段 0：环境搭建（1 天）

**需要学的知识：**
- 选 Ubuntu 版本：22.04 → ROS2 Humble | 24.04 → ROS2 Jazzy
- 安装方式：虚拟机（VMware/VirtualBox）或双系统
- ROS2 安装命令（官方文档全程复制粘贴）
- 理解 `source /opt/ros/<distro>/setup.bash` 的作用
- 用 `ros2 run demo_nodes_cpp talker` + `listener` 验证安装

> 📖 推荐：ROS2 官方安装文档 → https://docs.ros.org/en/jazzy/Installation.html
> 📺 视频搜索：B站搜 "ROS2 Jazzy 安装"

#### 阶段 1：ROS2 核心通信（5 天）

**需要学的知识点（按顺序）：**

| 序号 | 知识点 | 要理解的核心问题 | 练习方式 |
|------|--------|----------------|---------|
| 1 | **Node（节点）** | 什么是节点？怎么创建自己的节点？ | 运行 demo 节点，`ros2 node list` 查看 |
| 2 | **Topic + Publisher/Subscriber** | 发布者和订阅者如何通过 Topic 名字连接？消息类型是什么？ | 写一对 Talker/Listener 互相发消息 |
| 3 | **Topic 命令行操作** | 怎么不写代码就能查看和发送数据？ | `ros2 topic echo/pub/hz/info` |
| 4 | **Service** | 和 Topic 的区别？什么场景用 Service？ | 运行加法服务，`ros2 service call` 调用 |
| 5 | **Action** | 和 Service 的区别？什么时候需要反馈和取消？ | 运行 Fibonacci 动作，看实时反馈 |
| 6 | **Launch 文件** | 怎么用一条命令启动多个节点？ | 写 launch 文件一键启动 talker+listener |
| 7 | **Parameter** | 怎么在运行时修改配置？ | `ros2 param get/set` 动态改参数 |
| 8 | **自定义消息** | 怎么定义自己的消息格式（如包含坐标+角度+类别）？ | 创建 `.msg` 文件，编译后在节点间通信 |

> 📖 推荐教程：ROS2 官方 Beginner Tutorials → https://docs.ros.org/en/jazzy/Tutorials/Beginner.html
> 📁 GitHub 练习：https://github.com/ansonJJ/ros2-tutorial
> 📺 视频搜索：B站搜 "ROS2 话题通信 手写代码"

#### 阶段 2：ROS2 开发工具链（3 天）

**需要学的知识点：**

| 序号 | 知识点 | 用途 | 核心命令/工具 |
|------|--------|------|-------------|
| 9 | **Workspace 工作空间** | 管理所有 ROS2 项目代码 | `mkdir -p ~/ros2_ws/src` → `colcon build` |
| 10 | **Package 包管理** | 组织代码的最小单位 | `ros2 pkg create` → `setup.py` → `package.xml` |
| 11 | **colcon 编译系统** | 编译所有包 | `colcon build --symlink-install` |
| 12 | **rosbag2 数据录播** | 录制真实传感器数据用于回放调试 | `ros2 bag record/play/info` |
| 13 | **rqt 工具箱** | 可视化调试工具 | `rqt_graph`（看节点关系图）`rqt_plot`（画数据曲线）|
| 14 | **TF2 坐标变换（基础）** | 管理机器人各部件的坐标系关系 | `tf2_ros` `static_transform_publisher` `tf_echo` |

> 📖 推荐教程：ROS2 官方 Intermediate Tutorials → https://docs.ros.org/en/jazzy/Tutorials/Intermediate.html
> 📁 GitHub 路线图：https://github.com/mmabas77/ROS-2-Practical-Course-Roadmap-2025

#### 阶段 3：机器人建模与仿真（7 天）

**这是从"纯软件"到"看到机器人动"的关键阶段。**

| 序号 | 知识点 | 要理解的核心问题 | 产出物 |
|------|--------|----------------|--------|
| 15 | **URDF 建模** | `<link>`(连杆)和`<joint>`(关节)是什么？怎么描述 6 轴臂？ | 一个能在 RViz2 中显示的机械臂模型文件 |
| 16 | **Xacro 宏** | 怎么用宏简化重复的 URDF 代码？ | 用 xacro 重构 URDF，代码减少 60% |
| 17 | **robot_state_publisher** | 怎么将 URDF + 关节角度 → TF 坐标树？ | RViz2 中看到完整的 TF 树 |
| 18 | **TF2 坐标变换（进阶）** | 基座→关节1→...→末端→工具的坐标变换链怎么维护？ | 理解 `lookupTransform("base","tool0")` |
| 19 | **RViz2** | 怎么在 3D 窗口中显示机器人模型、TF、轨迹？ | RViz2 窗口显示自己的机械臂 |
| 20 | **Gazebo 仿真** | 怎么在仿真物理环境中加载机器人？怎么添加重力、碰撞？ | Gazebo 中看到机械臂因重力下垂 |
| 21 | **ros2_control** | 怎么抽象硬件接口？JointTrajectoryController 怎么工作？ | 通过 `/joint_trajectory` 话题控制仿真关节 |
| 22 | **MoveIt2 基础** | 怎么用 Setup Assistant 生成运动规划配置？ | RViz2 中拖拽机械臂末端 + 自动规划路径 |

> 📖 推荐教程：MoveIt2 官方文档 → https://moveit.picknik.ai/
> 📁 GitHub 练习：JdeRobot IndustrialRobots → https://github.com/JdeRobot/IndustrialRobots
> 📁 GitHub 练习：bcr_arm 7-DOF 仿真 → https://github.com/blackcoffeerobotics/bcr_arm
> 📺 视频搜索：B站搜 "ROS2 URDF 机械臂建模"

#### 阶段 4：TurtleBot3 综合验证（3 天）

**用一个经典项目检验 ROS2 全栈能力。**

| 序号 | 知识点 | 核心能力 |
|------|--------|---------|
| 23 | **TB3 仿真环境搭建** | Gazebo + TB3 模型 + 传感器(LiDAR/相机) |
| 24 | **SLAM 建图** | `slam_toolbox` 实时建图 → 保存地图 |
| 25 | **Nav2 自主导航** | 全局规划器 + 局部避障 + AMCL 定位 |
| 26 | **多节点系统调试** | 理解 10+ 节点如何通过 Topic/Action 协同工作 |

> 📁 GitHub：https://github.com/maponarooo/Cognitive-robotics-turtlebot3-tutorial
> 📁 GitHub：https://github.com/ros-navigation/nav2_minimal_turtlebot_simulation

---

### 0.5 从零到能复刻项目：完整知识清单（总览）

以下是「从零基础到能独立复刻工业视觉抓取项目」所需的 **全部知识模块清单**，按阶段排列。学完一个模块勾选一个 ☐。

```
  阶段 A：前置基础（1周）
  ┤
  ☐ Linux 终端：cd/ls/mkdir/nano/apt/source/.bashrc
  ☐ Python：变量/函数/类/import/list/dict/pip
  ☐ Git：clone/pull/add/commit/push
  ☐ 安装 Ubuntu 22.04 或 24.04 + ROS2 Humble 或 Jazzy
  ┤
  阶段 B：ROS2 核心通信（1周）
  ┤
  ☐ Node：创建自己的节点，理解 rclpy.spin()
  ☐ Topic：Publisher/Subscriber，消息类型（std_msgs）
  ☐ Topic CLI：ros2 topic echo/pub/hz/info
  ☐ Service：.srv 定义 → 服务端 → 客户端
  ☐ Action：.action 定义 → 反馈 → 取消
  ☐ Launch：一键启动多节点，参数配置
  ☐ Parameter：运行时动态读取/修改参数
  ☐ 自定义消息：.msg 文件，colcon 编译
  ┤
  阶段 C：开发工具链（3天）
  ┤
  ☐ Workspace + Package 管理
  ☐ colcon build（--symlink-install 的妙用）
  ☐ rosbag2 录播回放
  ☐ rqt_graph/rqt_console/rqt_plot 调试
  ☐ TF2 基础：static_transform_publisher, tf_echo
  ┤
  阶段 D：机器人建模与仿真（2周）
  ┤
  ☐ URDF：link(visual/collision/inertial) + joint(revolute)
  ☐ Xacro：宏定义、参数化、数学运算
  ☐ robot_state_publisher + joint_state_publisher
  ☐ RViz2：RobotModel + TF + MotionPlanning 显示
  ☐ Gazebo：加载模型、物理参数、传感器插件
  ☐ ros2_control：JointTrajectoryController 配置
  ☐ MoveIt2：Setup Assistant → SRDF → Planning Groups
  ☐ move_group_interface：Python API 控制运动
  ┤
  阶段 E：视觉感知（2周）
  ┤
  ☐ OpenCV 基础：图像读取/处理/显示
  ☐ cv_bridge：ROS2 Image ↔ OpenCV 互转
  ☐ 相机标定：内参矩阵、畸变系数
  ☐ YOLO 目标检测：训练/onnx导出/ROS2推理节点
  ☐ YOLO-OBB 定向框：旋转框角度计算
  ☐ ByteTrack/BoT-SORT 目标跟踪
  ☐ 深度图→3D坐标：相机内参 + 深度值 → 相机坐标系下的(X,Y,Z)
  ☐ TensorRT 部署：ONNX → TensorRT FP16，Jetson 推理加速
  ┤
  阶段 F：3D 视觉与姿态估计（2周）
  ┤
  ☐ PCL 点云基础：VoxelGrid 下采样、法向量、FPFH 特征
  ☐ FoundationPose：CAD 模型 → RGB-D → 6D 姿态（零样本）
  ☐ ICP 精细对齐：FPFH 粗配准 + ICP 精配准
  ☐ SAM2 分割 + 姿态流水线：遮罩→CAD→位姿
  ☐ OctoMap/nvblox：3D 占据栅格地图
  ☐ FoundationStereo v2：基础模型立体深度估计
  ┤
  阶段 G：手眼标定（1周）
  ┤
  ☐ 相机内参标定：camera_calibration 包
  ☐ ArUco 标记：生成标记板、PnP 解算位姿
  ☐ AX=XB 原理：Tsai/Daniilidis 求解器
  ☐ eye-in-hand：相机装末端，easy_handeye2 工具
  ☐ eye-to-hand：相机固定，标定流程
  ☐ 标定验证：重投影误差 < 2px
  ┤
  阶段 H：抓取与运动规划（2周）
  ┤
  ☐ 抓取理论：力闭合/形闭合、抓取质量评估
  ☐ AnyGrasp：RGB-D → 6-DOF 抓取位姿 + 碰撞检测
  ☐ Contact-GraspNet：接触式抓取生成（多指手）
  ☐ MoveIt2 PlanningScene：碰撞对象管理
  ☐ MoveIt Task Constructor (MTC)：Stage 流水线
  ☐ PILZ 工业规划器：PTP/LIN/CIRC 运动模式
  ☐ cuMotion：NVIDIA GPU 加速时间最优规划
  ☐ CRISP Controllers：笛卡尔阻抗/操作空间控制
  ┤
  阶段 I：任务编排（1周）
  ┤
  ☐ BehaviorTree.CPP v4：Sequence/Fallback/Parallel 节点
  ☐ 行为树 + ROS2 Action：BT 调用 MoveIt2 运动
  ☐ NEXUS：多工位产线行为树编排
  ☐ LLM 任务分解：Ollama + DeepSeek → 自然语言 → ROS2 Action
  ☐ VLA 端到端：StarVLA/Hy-VLA/Qwen-VLA 选型与部署
  ┤
  阶段 J：PLC 集成与工业通信（1周）
  ┤
  ☐ EtherNet/IP：与 Allen-Bradley PLC 通信
  ☐ OPC UA：与 Siemens/Beckhoff PLC 通信
  ☐ Modbus TCP/RTU：通用工业协议
  ☐ Snap7：Siemens S7 协议 Python 库
  ☐ 安全联锁：硬件安全回路（独立于 ROS2）
  ┤
  阶段 K：模仿学习与强化学习（2周）
  ┤
  ☐ LeRobot 框架：数据采集→训练→部署全流程
  ☐ ACT (Action Chunking Transformer)：动作块预测
  ☐ Diffusion Policy：扩散去噪生成动作
  ☐ Isaac Lab v3.0：GPU 并行 RL 训练
  ☐ Sim-to-Real：教师-学生蒸馏 + 域随机化
  ☐ 数据采集：SpaceMouse/VR/主从遥操作 + MimicGen 自动生成
  ┤
  阶段 L：生产部署（1周）
  ┤
  ☐ Docker 容器化：ROS2 生产镜像 + docker-compose
  ☐ PREEMPT_RT 实时内核：1kHz 确定性控制
  ☐ DDS 调优：Cyclone DDS + SHM 零拷贝 + QoS 配置
  ☐ NITROS：NVIDIA Isaac ROS GPU 零拷贝管道
  ☐ SROS2：通信加密 + 权限策略
  ☐ 性能监控：ros2 trace + Prometheus + Grafana
  ☐ MLOps 流水线：MLflow + DVC + GitOps + 边缘 K8s
```

### 0.6 28 天零基础学习路线图（前 4 周速通）

| 周 | 阶段 | 天数 | 学习内容 | 验证方式 |
|----|------|------|---------|---------|
| **0** | 前置 | 3 天 | Linux 终端 + Python 语法 + Ubuntu 安装 ROS2 | talker/listener 互通 |
| **1** | 核心通信 | 7 天 | Node→Topic→Service→Action→Launch→Parameter→自定义消息 | 完成 Turtlesim 画五角星 |
| **2** | 工具链 | 7 天 | Workspace→colcon→rosbag2→rqt→TF2 基础→Turtlesim 闯关 | rosbag 录制回放 + rqt_graph 看关系 |
| **3** | 建模仿真 | 7 天 | URDF→Xacro→Gazebo→ros2_control→MoveIt2→RViz2 | 仿真机械臂在 Gazebo 中执行 MoveIt2 规划 |
| **4** | 综合验证 | 7 天 | TurtleBot3 仿真→SLAM 建图→Nav2 导航→MoveIt2 臂控制 | 仿真机器人导航+机械臂联动 |

### 0.7 零基础学习资源速查表

#### 📺 视频教程（B站搜索关键词）
| 搜索关键词 | 内容 |
|-----------|------|
| "ROS2 零基础入门 2026" | 全 100 集保姆级教程（BV1HpFYz2EkA） |
| "古月居 ROS2" | 经典入门系列，讲解清晰 |
| "鱼香ROS" | 实战导向，边学边做 |
| "ROS2 机械臂 MoveIt2" | 机械臂建模+运动规划专项 |
| "3小时快速入门ROS2" | 速成路线（BV18QoNBGEen） |

#### 📖 中文书籍（2025-2026 最新）
| 书名 | 出版社 | 时间 | ISBN | 亮点 |
|------|--------|------|------|------|
| 《ROS2 机器人开发技术基础》 | 化学工业 | 2026.1 | 9787122483362 | 系统全面，含机械臂+视觉 |
| 《ROS 2 机器人开发与 Gazebo 仿真》 | 清华大学 | 2025.9 | 9787302702535 | 899 分钟视频，7 种机器人 |
| 《智能机器人》 | 机械工业 | 2025.6 | 9787111777229 | MoveIt+UR 实例 |
| 《ROS机器人编程与开发》 | 电子工业 | 2025.7 | 9787121507120 | 项目驱动，含 ROS2-Industrial |

#### 📁 GitHub 入门练习项目
| 项目 | 适合阶段 | 链接 |
|------|---------|------|
| ansonJJ/ros2-tutorial | ROS2 核心概念练习 | https://github.com/ansonJJ/ros2-tutorial |
| vicoslab/dis_tutorial1 | 大学课程配套 (Jazzy) | https://github.com/vicoslab/dis_tutorial1 |
| ROS-2-Practical-Course-Roadmap-2025 | 完整学习路线导航 | https://github.com/mmabas77/ROS-2-Practical-Course-Roadmap-2025 |
| Cognitive-robotics-turtlebot3-tutorial | TB3 仿真全流程 | https://github.com/maponarooo/Cognitive-robotics-turtlebot3-tutorial |
| nav2_minimal_turtlebot_simulation | Nav2 官方最小化仿真 | https://github.com/ros-navigation/nav2_minimal_turtlebot_simulation |

#### 🎓 在线课程
| 课程 | 平台 | 链接 |
|------|------|------|
| ROS 2 from Scratch (14 模块) | Coursera | 搜 "ROS 2 from Scratch" |
| 传智教育 ROS2+LLM 工业机械臂 | 传智播客 | https://yun.itheima.com/course/1090.html |
| Getting Started with ROS2 | Ubuntu 官方 | https://ubuntu.com/tutorials/getting-started-with-ros-2 |
| TU Delft ROS2 Manual | 代尔夫特理工 | https://manual.ro47003.me.tudelft.nl/ros2_manual/ |

#### 📝 中文博客教程
| 内容 | 链接 |
|------|------|
| ROS2 零基础·4周从小白到实战 | CSDN 搜索 "ROS2 零基础入门 手把手教学 4周" |
| ROS2 Humble + TurtleBot3 仿真（避坑） | CSDN 搜索 "turtlebot3仿真全流程 避坑指南" |
| 具身智能-31: ROS2 学习路径(2026版) | CSDN 搜索 "具身智能 ROS2学习路径" |
| Ubuntu + ROS2 安装与基础操作 | CSDN 搜索 "Ubuntu22.04下安装ROS2及其基础操作" |

---



---

## 一、顶级热门项目排名

### 🥇 视觉感知核心 — 必学项目

| 排名 | 项目 | Stars | 定位 | 关键能力 |
|------|------|-------|------|----------|
| ⭐1 | **[mgonzs13/yolo_ros](https://github.com/mgonzs13/yolo_ros)** | **1056** | ROS2 视觉感知「标配」 | YOLOv3~v12 全家桶：目标检测/实例分割/姿态估计/OBB/3D检测/跟踪 |
| ⭐2 | **[graspnet/anygrasp_sdk](https://github.com/graspnet/anygrasp_sdk)** | **817** | 工业抓取检测 SOTA | 任意物体 6-DOF 抓取位姿，碰撞检测内置 |
| ⭐3 | **[NVIDIA-ISAAC-ROS/isaac_ros_pose_estimation](https://github.com/NVIDIA-ISAAC-ROS/isaac_ros_pose_estimation)** | **436** | NVIDIA GPU 加速 3D 姿态估计 | FoundationPose（零样本 6D 姿态）/ DOPE / CenterPose，>120 FPS on Thor |
| ⭐4 | **[ammar-n-abbas/FoundationPoseROS2](https://github.com/ammar-n-abbas/FoundationPoseROS2)** | **283** | SAM2 + 6D 姿态估计跟踪 | ROS2 原生封装，8GB GPU 即可运行 |
| ⭐5 | **[NVIDIA-ISAAC-ROS/isaac_ros_cumotion](https://github.com/NVIDIA-ISAAC-ROS/isaac_ros_cumotion)** | **236** | GPU 加速运动规划 | MoveIt2 替代方案，时间最优轨迹 + 碰撞检测 |
| ⭐6 | **[blackcoffeerobotics/bcr_arm](https://github.com/blackcoffeerobotics/bcr_arm)** | **NEW** | 7-DOF 仿真臂 | ROS2 Humble/Jazzy + Gazebo Fortress/Harmonic + Isaac Sim，2026 活跃更新 |

### 🥈 完整系统项目 — 工业场景标杆

| 项目 | 场景 | 技术栈 | 行业价值 |
|------|------|--------|----------|
| **[silanus23/hold_and_weld](https://github.com/silanus23/hold_and_weld)** | 双臂协作焊接 | CAD 焊缝提取 + Yaskawa + MoveIt2 + 约束抓取 | 船舶/钢结构焊接自动化 |
| **[hpcbg/AMROPick](https://github.com/hpcbg/AMROPick)** | 散乱料箱拣选 | YOLOv12-OBB + SAM2 + ICP 位姿，<1mm 精度，300ms | 汽车/物流零配件分拣 |
| **[Cedric-Loic/ros2-ur3e-vision-sorting](https://github.com/Cedric-Loic/ros2-ur3e-vision-sorting)** | 传送带零件分拣 | YOLO-OBB + D435i 眼在手上 + MoveIt2 手眼标定 | 3C/电子产线分拣 |
| **[sahilrajpurkar03/nlp-pnp-robotic-arm](https://github.com/sahilrajpurkar03/nlp-pnp-robotic-arm)** ⭐54 | 自然语言抓取 | YOLOv8-OBB + Isaac Sim + Ollama LLM + UR5/Franka | 零编程切换产品线 |
| **[IFRA-Cranfield/irb120_PoseEstimation](https://github.com/IFRA-Cranfield/irb120_PoseEstimation)** | ABB 工业分拣 | YOLOv8 + OpenCV + IRB-120 + Gazebo/MoveIt2 真机部署 | ABB 设备快速上线 |
| **[Ahmedhazemm29/Human-Robot-Collaboration](https://github.com/Ahmedhazemm29/Human-Robot-Collaboration---Industrial-Robotics-Project)** | 人机协作去围栏 | UR5e + Kinect + MediaPipe + MoveIt2 动态碰撞区 + BehaviorTree.CPP v4 | 产线安全人机协作 |
| **[darshmenon/UR3_ROS2_PICK_AND_PLACE](https://github.com/darshmenon/UR3_ROS2_PICK_AND_PLACE)** ⭐33 | UR3 完整抓取 | Robotiq 夹爪 + MTC + LLM 任务规划 + SAC 强化学习 | 科研/教育参考 |
| **[JdeRobot/IndustrialRobots](https://github.com/JdeRobot/IndustrialRobots)** | 教育参考 | UR5 + Robotiq 85，含线性轴 Pick&Place，PILZ 规划器 | ROS2 Humble 教育首选 |

### 🥉 底层工具链 — 工业必备

| 项目 | 用途 | 备注 |
|------|------|------|
| **[ros-industrial/easy_perception_deployment](https://github.com/ros-industrial/easy_perception_deployment)** | CV 模型训练+部署加速 | ONNX Runtime 一键部署 |
| **[cvar-vision-dl/yolo-ros2-inference](https://github.com/cvar-vision-dl/yolo-ros2-inference)** | C++ 高性能推理 | TensorRT/ONNX，Jetson 优化 |
| **[shengyangzhuang/handeye_calibration_ros2](https://github.com/shengyangzhuang/handeye_calibration_ros2)** | 硬件无关手眼标定 | eye-in-hand / eye-to-hand |
| **[giuschio/ros2_handeye_calibration](https://github.com/giuschio/ros2_handeye_calibration)** | easy_handeye ROS2 移植 | ArUco 标定 |
| **[moveit/moveit_calibration](https://github.com/moveit/moveit_calibration)** | MoveIt 官方标定工具 | 与 MoveIt2 无缝集成 |
| **[ChrnyaevEK/open-aoi](https://github.com/ChrnyaevEK/open-aoi)** | ROS2 工业 AOI 检测框架 | PCB 光学检测 |
| **[DLR-MO/vinspect](https://github.com/DLR-MO/vinspect)** | DLR 工业检测可视化 | RGB-D 3D 重建 + RViz2 |
| **[zhaohuajing/contact_graspnet_ros2](https://github.com/zhaohuajing/contact_graspnet_ros2)** | Contact-GraspNet ROS2 封装 | 接触式抓取生成 |
| **[CollaborativeRoboticsLab/anygrasp_ros](https://github.com/CollaborativeRoboticsLab/anygrasp_ros)** | AnyGrasp SDK ROS2 接口 | 工业抓取一站集成 |
| **[sebbyjp/dgl_ros](https://github.com/sebbyjp/dgl_ros)** | 深度抓取库 ROS2 封装 | GPD + Contact-GraspNet 统一接口 |
| **[osrf/nexus](https://github.com/osrf/nexus)** | 多工位产线编排 | 行为树，硬件无关 |
| **[Seyi-roboticist/_controller_](https://github.com/Seyi-roboticist/_controller_)** ⭐12 | PLC 桥接 | EtherNet/IP + OPC UA |
| **[learnsyslab/crisp_controllers](https://github.com/learnsyslab/crisp_controllers)** ⭐ **NEW** | 柔顺 ROS2 控制器 | 笛卡尔阻抗控制、操作空间控制，支持 Franka FR3/Panda，含 Gym 环境 |

### 🏅 2026 年新兴开源机械臂项目

| 项目 | Stars | 特点 | 适用场景 |
|------|-------|------|----------|
| **[brukg/SO-100-arm](https://github.com/brukg/SO-100-arm)** | — | 3D 打印 5-DOF 开源臂，Gazebo Harmonic + ROS2 Control | 教育/原型验证 |
| **[vidalperezbohoyo/g-arm](https://github.com/vidalperezbohoyo/g-arm)** | — | 全开源 3D 打印臂，ROS2 Humble + MoveIt2 + GRBL | DIY/创客 |
| **[ycheng517/ar4_ros_driver](https://github.com/ycheng517/ar4_ros_driver)** | — | AR4 臂 ROS2 Jazzy 驱动，手眼标定+语音控制 | 教育/实验室 |
| **[YahboomTechnology/DOFBOT-SE](https://github.com/YahboomTechnology/DOFBOT-SE)** | — | 6-DOF AI 视觉臂，ROS2 Python + MoveIt 仿真 | 教学/竞赛 |
| **[innovator-zero/piper-aio](https://github.com/innovator-zero/piper-aio)** | — | AgileX Piper 臂模仿学习全栈 | 机器人学习科研 |

### 🏅 各厂商 ROS 2 驱动

| 厂商 | 仓库 | 说明 |
|------|------|------|
| **Universal Robots** | [UniversalRobots/Universal_Robots_ROS2_Driver](https://github.com/UniversalRobots/Universal_Robots_ROS2_Driver) | ⭐783，官方驱动，CB3/e-Series/PolyScope X |
| **FANUC** | [FANUC-CORPORATION/fanuc_driver](https://github.com/FANUC-CORPORATION/fanuc_driver) | 官方驱动，CRX 系列 |
| **KUKA** | [kroshu/kuka_drivers](https://github.com/kroshu/kuka_drivers) | 社区驱动，RSI/Sunrise.FRI/iiQKA.ECI |
| **ABB** | [PickNikRobotics/abb_ros2](https://github.com/PickNikRobotics/abb_ros2) | EGM/RWS 协议支持 |
| **RealMan 睿尔曼** | [RealManRobot/ros2_rm_robot](https://github.com/RealManRobot/ros2_rm_robot) | 国产超轻量臂，MoveIt2 + Gazebo |
| **Franka** | [frankaemika/franka_ros2](https://github.com/frankaemika/franka_ros2) | Research 3 官方支持 |

### 🗂️ 资源导航

| 项目 | Stars | 描述 |
|------|-------|------|
| **[fkromer/awesome-ros2](https://github.com/fkromer/awesome-ros2)** | ⭐2.1k | ROS 2 精选资源大全 |
| **[Exokern/awesome-ros2-robot-drivers](https://github.com/Exokern/awesome-ros2-robot-drivers)** | — | ROS 2 硬件驱动数据库 |
| **[ros-industrial](https://github.com/ros-industrial)** | — | ROS-Industrial 官方组织 |
| **[msadowski/awesome-weekly-robotics](https://github.com/msadowski/awesome-weekly-robotics)** | — | 含开源臂分类 (DeXter, Faze4, SO-ARM100) |
| **[Pointcept/SegmentAnything3D](https://github.com/Pointcept/SegmentAnything3D)** | ⭐1.3k | SAM→3D 分割 |
| **[j3soon/nvidia-isaac-summary](https://github.com/j3soon/nvidia-isaac-summary)** | — | NVIDIA Isaac 汇总 |

---


## 二、工业视觉系统技术栈全景图

### 工业视觉系统 9 层架构

**层级关系（自底向上）：硬件 → 标定 → 感知 → 理解 → 抓取 → 规划 → 控制 → 编排 → 孪生**

**数据流方向：**
```
L1 图像采集 → L2 相机标定 → L3 2D/3D感知 → L4 场景理解 → L5 抓取规划 → L6 运动规划 → L7 控制执行 → L8 任务编排 → L9 数字孪生

L1: 相机驱动/图像传输    L2: 内外参标定/AX=XB求解  L3: YOLO/SAM/FoundationPose
L4: PCL/OctoMap/nvblox   L5: AnyGrasp/GPD          L6: MoveIt2/cuMotion
L7: ros2_control/PLC通信  L8: BehaviorTree/LLM/VLA   L9: Isaac Sim/Gazebo
```

![工业视觉9层技术栈](diagrams/01-tech-stack.png)

| 层级 | 名称 | 输入 → 输出 | 核心技术 |
|------|------|------------|---------|
| **L1** | 图像采集 | 物理光信号 → ROS2 Image Topic | RealSense D435/D455, ZED 2i, Basler/Cognex, `realsense-ros` |
| **L2** | 相机标定 | 棋盘格图像 → 内参矩阵K + 手眼变换X | `camera_calibration`, `easy_handeye2`, AX=XB (Tsai/Daniilidis) |
| **L3** | 2D/3D 感知 | Image → 检测框/分割遮罩/6D位姿 | YOLOv8~v12, RT-DETR, SAM2, FoundationPose, DOPE, ICP |
| **L4** | 3D 场景理解 | 深度图/点云 → 占据地图/TSDF网格 | PCL, Open3D, nvblox, OctoMap, FoundationStereo v2 |
| **L5** | 抓取规划 | 物体位姿 → 6-DOF抓取位姿列表 | AnyGrasp, Contact-GraspNet, GPD, FCL碰撞检测 |
| **L6** | 运动规划 | 抓取位姿 → 关节轨迹 | MoveIt2 (OMPL/PILZ/STOMP), cuMotion, MTC, CRISP Controllers |
| **L7** | 控制执行 | 关节轨迹 → 电机电流/PWM | `ros2_control`, JointTrajectoryController, EtherNet/IP, OPC UA, micro-ROS |
| **L8** | 任务编排 | 产线需求 → 节点级任务序列 | BehaviorTree.CPP v4, NEXUS, Ollama+LLM, StarVLA/Qwen-VLA |
| **L9** | 数字孪生 | CAD模型 → 仿真验证 → 真机部署 | Isaac Sim 4.4, Gazebo Harmonic, MuJoCo, MimicGen, Sim-to-Real |

### ② 相机标定层（旧编号保留兼容）
| 类别 | 工具/方法 |
|------|----------|
| 内参标定 | `camera_calibration` 包 |
| 手眼标定 | MoveIt Calibration, `easy_handeye2` |
| 配置方式 | eye-in-hand（相机装末端）, eye-to-hand（相机固定） |
| 求解器 | AX=XB: Tsai, Daniilidis, Park, Andreff |

### ③ 2D/3D 感知层
| 能力 | 技术选型 |
|------|---------|
| 目标检测 | YOLOv8~v12, RT-DETR, OBB定向框 |
| 实例分割 | YOLO-Seg, SAM/SAM2, Mask-RCNN, EfficientSAM |
| 姿态估计 | FoundationPose, DOPE, CenterPose, MegaPose |
| 视觉基础模型 | DINOv2/ViT, SAM-6D |
| 精确对齐 | ICP (Point-to-Plane) |

### ④ 3D 场景理解层
| 类别 | 技术选型 |
|------|---------|
| 点云处理 | PCL, Open3D, CUDA-PCL |
| 3D 重建 | nvblox (NVIDIA GPU), OctoMap, TSDF 体素融合 |
| 2D→3D 分割 | SAM3D 投影, Pointcept/SegmentAnything3D |
| 立体深度 | FoundationStereo v2 (NVIDIA 基础模型) |

### ⑤ 抓取规划层
| 类别 | 技术选型 |
|------|---------|
| 抓取检测 | AnyGrasp, Contact-GraspNet, GPD |
| 碰撞检测 | FCL (Flexible Collision Library) |
| 抓取筛选 | 可达性分析, 力闭合判断, 质量排序 |
| 3DGS 抓取 | Splat-MOVER, GraspSplats |

### ⑥ 运动规划层
| 类别 | 技术选型 |
|------|---------|
| 通用规划 | MoveIt 2 (OMPL/PILZ/STOMP) |
| GPU 加速 | cuMotion (NVIDIA), 时间最优轨迹 |
| 任务流水线 | MoveIt Task Constructor (MTC), 多阶段串并行 |
| 笛卡尔路径 | `computeCartesianPath()`, 直线/圆弧/Z 字形 |
| 柔顺控制 | CRISP Controllers (2026 NEW), 阻抗/操作空间 |

### ⑦ 控制执行层
| 类别 | 技术选型 |
|------|---------|
| 核心框架 | `ros2_control`, JointTrajectoryController |
| PLC 通信 | EtherNet/IP, OPC UA, Modbus, Profinet, Snap7 |
| MCU 集成 | micro-ROS (STM32/ESP32/Arduino) |

### ⑧ 任务编排层
| 类别 | 技术选型 |
|------|---------|
| 行为树 | BehaviorTree.CPP v4, NEXUS 产线编排 |
| 状态机 | SMACH |
| LLM 规划 | Ollama + DeepSeek/Llama3 → 自然语言 → JSON → 行为树 |
| VLA 端到端 | StarVLA, Qwen-VLA, Hy-VLA, π0 |

### ⑨ 数字孪生层
| 类别 | 技术选型 |
|------|---------|
| 仿真平台 | Isaac Sim (Omniverse), Gazebo, MuJoCo, Unity |
| Sim-to-Real | 域随机化 + 教师-学生蒸馏 + 残差 RL |
| 合成数据 | NVIDIA Sensor RTX, MimicGen 自动生成 |

### 典型工业项目架构（实际部署参考）
![工业项目6层架构](diagrams/03-industrial-arch.png)


**6 层架构 + 双向数据流：**

```
【命令流：自上而下】
任务层(L6) ──下达任务──→ 规划层(L5) ──发送轨迹──→ 感知层(L4) ──发布位姿──→ 控制层(L3) ──输出指令──→ 通信层(L2) ──协议转换──→ 硬件层(L1)
  BehaviorTree           MoveIt2/cuMotion       YOLO+AnyGrasp      ros2_control         EtherNet/IP         ABB/UR+PLC

【数据流：自下而上】
硬件层(L1) ──传感器数据──→ 通信层(L2) ──Topic转发──→ 感知层(L3) ──检测结果──→ 规划层(L4) ──规划反馈──→ 任务层(L5)
  Camera/Encoder          OPC UA/Topic          Image→Detection      PlanningScene         BT Condition
```

| 层级 | 名称 | 向下游输出 | 从上游接收 |
|------|------|-----------|-----------|
| **L6** | 任务层 | 任务指令(焊接/分拣/装配) | 执行结果(成功/失败/状态) |
| **L5** | 规划层 | 关节轨迹/末端路径 | 物体位姿/碰撞场景 |
| **L4** | 感知层 | 物体位姿/抓取点/缺陷结果 | RGB-D图像/点云 |
| **L3** | 控制层 | 关节力矩/位置指令 | 关节目标轨迹 |
| **L2** | 通信层 | 协议数据包(EtherNet/IP等) | 传感器原始信号 |
| **L1** | 硬件层 | 传感器读数/编码器值 | 电机电流/IO信号 |

**关键数据链路（视觉引导抓取完整路径）：**
![视觉引导抓取数据流](diagrams/02-vision-grasp-flow.png)

```
相机(L1) → Topic:/image(L2) → YOLO检测(L4) → Topic:/detection → 手眼变换(L4)
→ 基座坐标 → move_group规划(L5) → Action:/follow_joint(L3) → ros2_control(L3)
→ JointTrajectory(L2) → 关节电机(L1) → 夹爪闭合 → 提起 → 放置
```

---


---

### 📋 本章知识速查

#### 选项目指南：我应该先 clone 哪个？

| 你的水平 | 推荐第一个项目 | 预计时间 |
|---------|-------------|---------|
| 零基础 | [JdeRobot/IndustrialRobots](https://github.com/JdeRobot/IndustrialRobots) — UR5 仿真 | 1周 |
| 有ROS2基础 | [yolo_ros](https://github.com/mgonzs13/yolo_ros) — YOLO+ROS2 | 3天 |
| 要做视觉抓取 | [anygrasp_ros](https://github.com/CollaborativeRoboticsLab/anygrasp_ros) | 2周 |
| 要做产线 | [nexus](https://github.com/osrf/nexus) + [_controller_](https://github.com/Seyi-roboticist/_controller_) | 3周 |
| 要做AI机器人 | [LeRobot](https://github.com/huggingface/lerobot) + [starVLA](https://github.com/starVLA/starVLA) | 4周+ |

#### 技术栈选型速查

| 需求 | 推荐方案 | 备选 |
|------|---------|------|
| 目标检测 | YOLOv11-OBB | RT-DETR |
| 实例分割 | SAM2 | YOLO-Seg |
| 6D姿态 | FoundationPose(零样本) | MegaPose |
| 抓取检测 | AnyGrasp | Contact-GraspNet |
| 运动规划 | MoveIt2(MTC+PILZ) | cuMotion(GPU) |
| 任务编排 | BehaviorTree.CPP v4 | NEXUS |
| 仿真 | Isaac Sim 4.4 | Gazebo Harmonic |
| PLC通信 | Snap7(S7) / OPC UA | EtherNet/IP |
| 边缘推理 | TensorRT FP16 | ONNX Runtime |
| 数据录播 | MCAP + rosbag2 | db3 |
| 可视化 | Foxglove(团队) + Rerun(调试) | RViz2 |
| 中间件 | Cyclone DDS(工业) | Zenoh(下一代) |
| IL/RL | LeRobot + Isaac Lab | robomimic |
| 异常检测 | PatchCore(精密) / SuperADD(免训练) | EfficientAD |


---

## 三、ROS2 核心基础学习路线

> 📅 学习周期：2-3 周 | 🎯 目标：掌握 ROS2 核心概念 + 机械臂建模 + 仿真

### 3.1 知识点清单

| 序号 | 知识点 | 核心概念 | 关键库/工具 | 练习任务 |
|------|--------|----------|------------|----------|
| 1.1 | ROS2 核心架构 | Node、Topic、Service、Action、Parameter | `rclpy`, `rclcpp` | 手写 Talker/Listener 节点 |
| 1.2 | Launch 系统 | XML/Python Launch、生命周期管理 | `ros2 launch`, lifecycle | 编写 3 节点协同 launch 文件 |
| 1.3 | URDF/Xacro 建模 | 连杆(Link)、关节(Joint)、惯性参数 | `robot_state_publisher`, `joint_state_publisher` | 建模 6 轴机械臂 URDF |
| 1.4 | TF2 坐标变换 | 静态/动态变换树、lookupTransform | `tf2_ros`, `tf2_geometry_msgs` | 发布基座→末端 TF 链 |
| 1.5 | Gazebo 仿真 | 物理引擎、传感器插件、控制器 | `gazebo_ros2_control` | 仿真机械臂自由落体 |
| 1.6 | MoveIt Setup Assistant | 生成 SRDF、Planning Groups | MoveIt2 Setup Assistant | 为自己的 URDF 生成 MoveIt 配置 |
| 1.7 | ros2_control 框架 | 硬件接口抽象、控制器管理 | `JointTrajectoryController` | 实现虚拟硬件接口 |
| 1.8 | RViz2 可视化 | TF 显示、Marker、Interactive Marker | `rviz2` | 显示机械臂模型+运动轨迹 |
| 1.9 | Docker 开发环境 | 容器化 ROS2、依赖隔离 | Docker, `docker-compose` | 构建 ROS2 开发容器 |
| 1.10 | Colcon 编译系统 | 包依赖管理、编译选项 | `colcon build`, `ament_cmake` | 创建多包工作空间 |

---

### 📋 3.A 知识清单：复刻项目必学（逐项勾选）

#### 3.A.1 通信机制（必须 100% 掌握）

```
☐ Node: 理解节点生命周期，能用 rclpy.spin() 或 rclcpp::spin()
☐ Topic: 手写 Publisher + Subscriber，理解消息类型和 QoS 策略
☐ Topic CLI: ros2 topic list/echo/pub/hz/info/bw 全部会用
☐ Service: 自定义 .srv 文件 → Server 端 → Client 端，理解同步阻塞
☐ Action: 自定义 .action 文件 → Server 端 → Client 端，理解反馈+取消
☐ Parameter: ros2 param 命令行 + 代码中 declare_parameter/get_parameter
☐ Launch: 编写 Python Launch 文件，传参、条件启动、生命周期管理
☐ 自定义消息: 创建 .msg → CMakeLists.txt → colcon build → 跨节点通信
```

> 📖 去哪学：[ROS2 Beginner Tutorials](https://docs.ros.org/en/jazzy/Tutorials/Beginner.html) + [ansonJJ/ros2-tutorial](https://github.com/ansonJJ/ros2-tutorial)
> 📺 B站搜索："ROS2 话题通信 手写代码"

#### 3.A.2 机器人建模（机械臂核心）

```
☐ URDF <link>: 理解 visual(显示)/collision(碰撞)/inertial(惯性) 三个子标签
☐ URDF <joint>: 理解 revolute/continuous/prismatic/fixed 类型区别
☐ URDF <origin>: 理解 xyz 偏移 和 rpy 旋转（欧拉角顺序 R→P→Y）
☐ URDF <axis>: 旋转轴定义（绕Z轴最常用）
☐ URDF <limit>: effort(力矩)/velocity(速度)/lower-upper(角度范围)
☐ Xacro 宏: 用 <xacro:macro> 复用连杆定义，${} 做参数化
☐ Xacro 数学: 用 ${pi} ${radians(90)} 等内置函数简化计算
☐ robot_state_publisher: 订阅 /joint_states → 发布 TF 树
☐ joint_state_publisher_gui: 拖动滑块控制关节角度（调试神器）
☐ RViz2: 添加 RobotModel + TF 显示 → 看到完整机械臂运动
```

> 📖 去哪学：[ROS2 URDF Tutorials](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/URDF/URDF-Main.html)
> 📺 B站搜索："ROS2 URDF 机械臂建模"、"ROS2 Xacro 宏"

#### 3.A.3 仿真与控制

```
☐ Gazebo + URDF: 添加 <gazebo> 标签 → 物理属性(质量/摩擦系数)
☐ gazebo_ros2_control: 配置 plugin → 桥接 ros2_control
☐ ros2_control YAML: 定义 controller_manager + JointTrajectoryController 参数
☐ JointTrajectoryController: 理解 command_interfaces (position/velocity/effort)
☐ MoveIt2 Setup Assistant: 8步生成配置（Self-Collisions→Planning Groups→Controllers→保存）
☐ SRDF: 理解 planning groups / end effectors / virtual joints 的作用
☐ move_group_interface (Python): set_joint_value_target → go() → 关节运动
☐ move_group_interface (Python): set_pose_target → go() → 笛卡尔末端运动
☐ PlanningScene: 添加碰撞对象(桌子/箱子) → 规划自动避障
☐ PILZ 工业规划器: PTP(点到点) vs LIN(直线) vs CIRC(圆弧) 三种工业运动模式
```

> 📖 去哪学：[MoveIt2 文档](https://moveit.picknik.ai/) + [control.ros.org](https://control.ros.org/)
> 📺 B站搜索："MoveIt2 机械臂 从零搭建"

#### 3.A.4 开发工具链

```
☐ Workspace: mkdir -p ~/ws/src → 理解 src/build/install/log 四个目录
☐ colcon build: --symlink-install(Python) / --cmake-args(C++) / --packages-select
☐ ros2 run vs ros2 launch: 单个节点 vs 多节点一键启动
☐ ros2 bag: record -a / record topic / play / info / convert(db3→mcap)
☐ rqt_graph: 可视化节点+Topic 关系图（调试最常用！）
☐ rqt_plot: 画出任意 Topic 数据的时序曲线（看速度/位置变化）
☐ rqt_console: 查看所有节点日志（按 DEBUG/INFO/WARN/ERROR 过滤）
☐ ros2 doctor: 一键检查 ROS2 环境配置是否正确
☐ ros2 interface: list/show/proto 查看消息/服务/动作的类型定义
```

> 📖 去哪学：[ROS2 Intermediate Tutorials](https://docs.ros.org/en/jazzy/Tutorials/Intermediate.html)
> 📺 B站搜索："ROS2 rqt 工具箱"、"ROS2 rosbag 录播回放"

---

### 🎯 3.B 复刻项目指南：这些知识在项目中的作用

| 你要复刻的项目 | 需要的知识（勾选3.A对应项） | 关键流程 |
|-------------|----------------------|---------|
| **仿真机械臂 Pick & Place** | 3.A.1(通信) + 3.A.2(建模) + 3.A.3(仿真) 全部 | URDF→MoveIt2→ros2_control→Gazebo→Python控制 |
| **视觉引导抓取** | 3.A.1(Topic) + 3.A.2(TF2) + 3.A.3(move_group) | 相机发Topic→检测发Topic→TF2变换→move_group规划抓取 |
| **人机协作安全** | 3.A.1(Action可取消) + 3.A.3(PlanningScene碰撞) | 人体检测→碰撞禁区→Action异步运动→安全PLC监控 |
| **传送带同步抓取** | 3.A.1(全部通信) + 3.A.2(TF2动态) + 3.A.3(笛卡尔) | 编码器→TF2动态发布→物体位姿实时变换→computeCartesianPath跟踪 |
| **多机器人产线** | 3.A.1(Topic/Service) + 3.A.4(Launch多节点) | N个机器人节点通过Topic/Service协同→Launch一键启动 |

---

### 3.2 基础实例：从零搭建 6 轴机械臂仿真（流程速览）

```bash
# 1. 创建工作空间
mkdir -p ~/robot_ws/src && cd ~/robot_ws

# 2. 创建 URDF 描述包
ros2 pkg create --build-type ament_cmake my_arm_description

# 3. 编写 URDF/Xacro（定义 6 关节 + 7 连杆 + tool0）
# 4. 创建 MoveIt 配置包（Setup Assistant 生成）
# 5. 启动仿真
ros2 launch my_arm_moveit_config demo.launch.py

# 6. Python 编程控制
from moveit_commander import MoveGroupCommander
arm = MoveGroupCommander('arm_group')
arm.go([0.0, -0.785, 0.0, -1.571, 0.0, 0.0])
```

> 📖 完整 URDF + YAML + Launch + Python 代码见 [第16章：实操项目合集](16-实操项目合集.md) 三十一节

### 3.3 推荐实践项目（由浅入深）

| 级别 | 项目 | 技能点 | 链接 |
|------|------|--------|------|
| 🌱 入门 | TurtleBot3 仿真导航 | Topic/Service/Launch/TF2 | [ROBOTIS](https://emanual.robotis.com/docs/en/platform/turtlebot3/ros2/) |
| 🌱 入门 | 简单双连杆臂 | URDF + RViz2 + Joint State | [ROS2 URDF](https://docs.ros.org/en/humble/Tutorials/Intermediate/URDF/URDF-Main.html) |
| 🌿 进阶 | UR5 + MoveIt2 仿真 | MoveIt2 配置 + 运动规划 | [JdeRobot](https://github.com/JdeRobot/IndustrialRobots) |
| 🌿 进阶 | bcr_arm 7-DOF 仿真 | 多仿真器 + ros2_control | [bcr_arm](https://github.com/blackcoffeerobotics/bcr_arm) |
| 🌳 高级 | SO-100 开源 3D 打印臂 | 全栈硬件 + ROS2 Control | [SO-100-arm](https://github.com/brukg/SO-100-arm) |
| 🌳 高级 | G-Arm 全开源臂 | FreeCAD 设计 + GRBL + ROS2 | [g-arm](https://github.com/vidalperezbohoyo/g-arm) |


---

## 四、计算机视觉 + 工业检测学习路线

> 📅 学习周期：3-4 周 | 🎯 目标：掌握 2D 视觉检测 + ROS2 集成 + 模型部署

### 4.1 知识点清单

| 序号 | 知识点 | 核心概念 | 关键库/工具 | 练习任务 |
|------|--------|----------|------------|----------|
| 2.1 | **相机模型与内参标定** | 针孔模型、畸变模型(K1,K2,P1,P2,K3)、去畸变 | `camera_calibration`, OpenCV | 用棋盘格标定 USB 相机 |
| 2.2 | **深度相机原理** | 结构光(RealSense)/Stereo(ZED)/ToF(Kinect) | RealSense D435, ZED 2i | 获取并可视化 RGB-D 点云 |
| 2.3 | ROS2 图像管道 | `image_transport`, 压缩传输(JPEG/PNG/theora) | `cv_bridge`, `image_proc` | 发布/订阅图像 Topic |
| 2.4 | **2D 目标检测** | YOLO 架构演进(v3→v12)、Anchor-Free、损失函数 | `ultralytics`, `yolo_ros` | 训练自定义数据集 → ROS2 推理 |
| 2.5 | **实例分割** | YOLO-Seg、Mask-RCNN、SAM/SAM2 提示式分割 | `segment-anything` | 用 SAM2 分割任意物体 |
| 2.6 | **OBB 定向检测** | 旋转框 vs 水平框、角度表示(θ/4点/DOTA) | YOLO-OBB | 检测倾斜零件并计算抓取角度 |
| 2.7 | **目标跟踪** | ByteTrack(BoT-SORT)、DeepSORT、StrongSORT | `yolo_ros` tracking | 视频流多目标 ID 跟踪 |
| 2.8 | **模型部署优化** | ONNX 导出、TensorRT 构建(FP16/INT8)、Jetson 优化 | `onnxruntime`, `TensorRT` | 模型量化 → Jetson 部署 → 延迟对比 |

### 4.2 YOLO 全系列能力对比 (ROS2 集成)

| 能力 | YOLOv8 | YOLOv11 | YOLOv12 | 工业应用 |
|------|--------|---------|---------|----------|
| 目标检测 | ✅ | ✅ (SOTA) | ✅ (SOTA) | 零件定位、来料检测 |
| 实例分割 | ✅ | ✅ | ✅ | 缺陷区域分割 |
| OBB 定向框 | ✅ | ✅ | ✅ (最强) | 倾斜零件抓取角度 |
| 姿态估计 | ✅ | ✅ | ✅ | 人体/机械手臂关键点 |
| 分类 | ✅ | ✅ | ✅ | OK/NG 产品分类 |
| 3D 目标检测 | ❌ | ❌ | ✅ (NEW) | 3D 空间物体定位 |
| 跟踪 | ✅ (BoT-SORT) | ✅ | ✅ (BoT-SORT) | 传送带多目标跟踪 |

### 4.3 模型部署优化流程（实战）

```python
# 1. 训练 → 导出 ONNX
from ultralytics import YOLO
model = YOLO('yolov11n.pt')
model.export(format='onnx', imgsz=640, half=True)  # FP16

# 2. ONNX → TensorRT (Jetson Orin)
# trtexec --onnx=yolov11n.onnx --fp16 --saveEngine=yolov11n_fp16.engine

# 3. ROS2 节点集成 (C++ 高性能)
# yolo_ros 项目已集成 TensorRT 后端:
#   - ROS2 原生 topic 发布检测结果 (Detection2DArray)
#   - GPU 加速 NMS
#   - 目标延迟 <30ms (Jetson Orin, FP16)
```

### 4.4 推荐实践项目

| 级别 | 项目 | 技能点 | 链接 |
|------|------|--------|------|
| 🌱 入门 | OpenCV + ROS2 颜色检测 | cv_bridge + 图像处理基础 | [ROS2 + OpenCV 教程](https://docs.ros.org/en/humble/Tutorials/Beginner-Client-Libraries/Writing-A-Simple-Py-Publisher-And-Subscriber.html) |
| 🌿 进阶 | YOLOv11 + ROS2 目标检测 | yolo_ros 集成 + 3D 框投影 | [yolo_ros](https://github.com/mgonzs13/yolo_ros) |
| 🌿 进阶 | YOLO-OBB + 旋转框检测 | 倾斜零件角度计算 | [yolo_ros OBB 示例](https://github.com/mgonzs13/yolo_ros) |
| 🌳 高级 | TensorRT 部署优化 | ONNX→TRT→Jetson 端到端 | [yolo-ros2-inference](https://github.com/cvar-vision-dl/yolo-ros2-inference) |

---


## 五、3D 视觉与姿态估计学习路线

> 📅 学习周期：3-4 周 | 🎯 目标：掌握点云处理 + 6D 姿态估计 + 3D 重建

### 5.1 知识点清单

| 序号 | 知识点 | 核心概念 | 关键库/工具 | 练习任务 |
|------|--------|----------|------------|----------|
| 3.1 | **点云基础** | PCL 滤波(VoxelGrid/Statistical)、法向量估计、FPFH 特征 | `pcl_ros`, `sensor_msgs/PointCloud2` | 从深度图生成点云 → 滤波 → 可视化 |
| 3.2 | **3D 场景重建** | TSDF 融合、OctoMap 占据栅格、nvblox GPU 加速 | `octomap`, `nvblox_ros` | RGB-D 序列 → TSDF 网格重建 |
| 3.3 | **FoundationPose (零样本)** | CAD 模型 → RGB-D → 6D Pose，无需微调 | `FoundationPose`, `FoundationPoseROS2` | CAD 模型 → 真实场景位姿估计 |
| 3.4 | **ICP 精细对齐** | Point-to-Point/Plane ICP、全局→局部配准流程 | Open3D, `point_cloud_registration` | FPFH 粗配准 + ICP 精细对齐 |
| 3.5 | **SAM2 + 位姿流水线** | 分割→遮罩→CAD 匹配→位姿解算 | SAM2 + FoundationPose | 多物体场景→分割→逐个位姿 |
| 3.6 | **FoundationStereo v2** | 基础立体深度模型，零样本泛化 | `isaac_ros_dnn_stereo_depth` | 双目→深度图→3D 点云 (NVIDIA) |
| 3.7 | **3DGS 重建** | 3D Gaussian Splatting 多视角场景重建 | `gsplat`, `diff-gaussian-rasterization` | 手机拍 50 张图 → 3D 高斯场景 |

### 5.2 6D 姿态估计主流方法对比

| 方法 | 需要训练 | 输入 | 精度 | 速度 | 适用场景 |
|------|---------|------|------|------|----------|
| **FoundationPose** | ❌ (零样本) | RGB-D + CAD | ⭐⭐⭐⭐⭐ | >120 FPS (Thor) | 新型号快速上线 |
| **DOPE** | ✅ (合成数据) | RGB | ⭐⭐⭐ | 30 FPS | 已知物体快速检测 |
| **CenterPose** | ✅ | RGB | ⭐⭐⭐⭐ | 15 FPS | 单 RGB 相机场景 |
| **MegaPose** | ❌ (零样本) | RGB + CAD | ⭐⭐⭐⭐ | 5 FPS | 无深度相机场景 |
| **SAM-6D** | ❌ (零样本) | RGB-D + SAM | ⭐⭐⭐⭐ | 10 FPS | 分割+位姿联合 |

### 5.3 推荐实践项目

| 级别 | 项目 | 技能点 | 链接 |
|------|------|--------|------|
| 🌱 入门 | PCL 点云滤波+可视化 | pcl_ros + VoxelGrid | [pcl_ros 教程](https://pcl.readthedocs.io/) |
| 🌿 进阶 | FoundationPoseROS2 6D 估计 | SAM2 分割 + 姿态跟踪 | [FoundationPoseROS2](https://github.com/ammar-n-abbas/FoundationPoseROS2) |
| 🌿 进阶 | NVIDIA Isaac 姿态估计 | GPU 加速 FoundationPose | [isaac_ros_pose_estimation](https://github.com/NVIDIA-ISAAC-ROS/isaac_ros_pose_estimation) |
| 🌳 高级 | AMROPick 散乱拣选 | YOLOv12-OBB + SAM2 + ICP | [AMROPick](https://github.com/hpcbg/AMROPick) |

---


---

### 📋 知识清单：复刻视觉引导项目必学

#### 2D 视觉检测（传送带分拣/来料检测基础）
```
☐ OpenCV 图像基础: 读取/色彩转换/滤波/轮廓/ROI
☐ cv_bridge: ROS2 Image ↔ OpenCV ndarray 互转
☐ image_transport: 理解 raw/compressed/theora 三种传输模式
☐ 相机内参标定: 棋盘格拍照→camera_calibration→内参矩阵K+畸变D
☐ YOLO 模型选型: v8n(轻量)/v11n(推荐)/v12n(最强)，理解 mAP vs 速度权衡
☐ YOLO 自定义训练: 收集图片→LabelImg标注→ultralytics训练→best.pt
☐ YOLO→ONNX导出: model.export(format='onnx', half=True)
☐ YOLO→TensorRT: trtexec --onnx→engine --fp16，Jetson推理<10ms
☐ YOLO-OBB定向框: 旋转框4点坐标→中心+角度→用于抓取角度计算
☐ ByteTrack/BoT-SORT跟踪: 给每个检测框分配稳定ID，传送带多目标跟踪
☐ 深度图→3D坐标: 像素(u,v)+深度d+内参K→相机坐标系(Xc,Yc,Zc)
☐ ROS2检测节点: 订阅Image→YOLO推理→发布Detection2DArray

【去哪学】
📖 ultralytics官方文档: https://docs.ultralytics.com/
📺 B站搜索: "YOLOv11 自定义数据集训练" "YOLO OBB 旋转框"
📁 yolo_ros项目: https://github.com/mgonzs13/yolo_ros
📁 TensorRT部署: https://github.com/cvar-vision-dl/yolo-ros2-inference
```

#### 3D 视觉与姿态估计（散乱拣选/装配核心）
```
☐ PCL点云基础: VoxelGrid下采样/StatisticalOutlierRemoval去噪/NormalEstimation法向量
☐ PCL特征: FPFH(快速点特征直方图)用于粗配准
☐ Open3D: 比PCL更Pythonic，点云读写/可视化/ICP
☐ FoundationPose原理: CAD模型→渲染合成图→对比真实RGB-D→迭代优化6D位姿
☐ FoundationPose部署: isaac_ros_foundationpose→>120FPS on Jetson Thor
☐ ICP精细对齐: Point-to-Plane ICP→全局FPFH粗配准+局部ICP精配准
☐ SAM2+位姿流水线: SAM2分割出物体遮罩→遮罩内深度→CAD匹配→6D位姿
☐ FoundationStereo v2: 双目图像→基础模型→视差图→3D点云（NVIDIA 2026）
☐ OctoMap/nvblox: 深度图序列→3D占据栅格地图（用于碰撞检测）
☐ 3D重建: TSDF体素融合→Marching Cubes→网格模型

【去哪学】
📖 PCL教程: https://pcl.readthedocs.io/
📖 NVIDIA Isaac Pose Estimation: https://nvidia-isaac-ros.github.io/
📁 FoundationPoseROS2: https://github.com/ammar-n-abbas/FoundationPoseROS2
📁 AMROPick完整链路: https://github.com/hpcbg/AMROPick
📺 B站搜索: "FoundationPose 6D姿态估计" "点云配准 ICP"
```

#### 模型部署优化（Jetson边缘推理必学）
```
☐ ONNX导出: torch→onnx，输入输出shape验证
☐ TensorRT构建: onnx→trtexec→.engine(Fp16/INT8量化)
☐ TensorRT推理: Python/C++加载engine→GPU显存优化→CUDA Stream流水线
☐ NITROS加速: NVIDIA Isaac ROS GPU零拷贝管道(图像预处理+推理+后处理)
☐ 延迟分析: ros2 trace→LTTng→分析每个环节耗时
☐ 精度验证: FP32 vs FP16 vs INT8 精度对比，确认量化损失可接受
```

### 🎯 复刻项目指南

| 项目类型 | 必需知识 | 性能指标 |
|---------|---------|---------|
| 传送带零件分拣 | 2D检测全部 + 深度→3D + 跟踪 | <50ms检测延迟 |
| 散乱料箱拣选 | 3D姿态估计 + SAM2分割 + ICP对齐 | <1mm定位精度 |
| PCB AOI检测 | YOLO自定义训练 + TensorRT部署 + PLC触发 | <100ms推理 |
| 焊接视觉引导 | 相机标定 + 手眼标定 + 焊缝检测 | <0.5mm焊缝偏差 |



---

## 六、手眼标定与相机标定

> 📅 学习周期：1-2 周 | 🎯 目标：掌握眼在手上/眼在手外标定全流程

### 6.1 知识点清单

| 序号 | 知识点 | 核心原理 | 关键库/工具 |
|------|--------|----------|------------|
| 4.1 | **AX=XB 方程** | 相机-机器人变换闭环、Tsai/Daniilidis/Park 求解器 | OpenCV `calibrateHandEye()` |
| 4.2 | **眼在手上 (Eye-in-Hand)** | 相机装在末端执行器，随手臂运动 | `easy_handeye2`, `MoveIt Calibration` |
| 4.3 | **眼在手外 (Eye-to-Hand)** | 相机固定安装，观察工作区域 | 同上 |
| 4.4 | **ArUco 标记** | 正方形二进制标记，PnP 解算 6D 位姿 | `ros2_aruco`, `aruco_ros` |
| 4.5 | **标定验证** | 重投影误差、绝对精度测试 | Python + OpenCV |

### 6.2 手眼标定实战流程

```
1. 固定 ArUco 标记在工作台上
2. 机器人运动到 N 个不同位姿 (N ≥ 15，覆盖工作空间)
3. 每个位姿记录: 机器人末端位姿(正向运动学) + 相机检测到的标记位姿
4. 求解 AX=XB → 得到相机-末端(eye-in-hand) 或 相机-基座(eye-to-hand) 变换矩阵
5. 验证: 用标定结果将相机检测的物体坐标变换到机器人基座坐标系
```

### 6.3 推荐实践项目

| 项目 | 说明 | 链接 |
|------|------|------|
| handeye_calibration_ros2 | 硬件无关，eye-in-hand + eye-to-hand | [GitHub](https://github.com/shengyangzhuang/handeye_calibration_ros2) |
| ros2_handeye_calibration | easy_handeye ROS2 移植，ArUco | [GitHub](https://github.com/giuschio/ros2_handeye_calibration) |
| MoveIt Calibration | MoveIt 官方标定工具 | [moveit_calibration](https://github.com/moveit/moveit_calibration) |
| AR4 ROS Driver | 含手眼标定示例 | [ar4_ros_driver](https://github.com/ycheng517/ar4_ros_driver) |

---


## 七、抓取规划与运动控制

> 📅 学习周期：2-3 周 | 🎯 目标：掌握抓取检测 + MoveIt2 运动规划 + MTC 任务编排

### 7.1 知识点清单

| 序号 | 知识点 | 核心概念 | 关键库/工具 |
|------|--------|----------|------------|
| 5.1 | **抓取理论** | 力闭合(Force Closure)、形闭合、抓取质量 ε-metric | GraspIt!, 力螺旋分析 |
| 5.2 | **AnyGrasp** | RGB-D → 6-DOF 抓取位姿 + 碰撞检测 + 排序 | `anygrasp_sdk`, `anygrasp_ros` |
| 5.3 | **Contact-GraspNet** | 接触点→抓取位姿生成，适合多指手 | `contact_graspnet`, `contact_graspnet_ros2` |
| 5.4 | **抓取位姿筛选** | 碰撞检测(FCL)、可达性检查(IK求解率)、质量排序 | MoveIt PlanningScene |
| 5.5 | **夹爪适配** | 平行爪(Robotiq 2F-85/140)、吸盘(Schunk)、多指手 | `robotiq_ros2`, `schunk_ros2` |
| 6.1 | **MoveIt 2 深度** | PlanningScene 管理、碰撞对象、约束规划 | `move_group_interface` (C++/Python) |
| 6.2 | **MTC** | Stage-based 任务流水线：接近→抓取→后退→放置 | `moveit_task_constructor` |
| 6.3 | **PILZ 工业规划器** | PTP(点到点)、LIN(直线)、CIRC(圆弧) | `pilz_industrial_motion_planner` |
| 6.4 | **笛卡尔路径** | 直线/圆弧/Z 字形，保持末端姿态 | `computeCartesianPath()` |
| 6.5 | **cuMotion (NVIDIA)** | GPU 加速时间最优规划，替代 OMPL | `isaac_ros_cumotion` |
| 6.6 | **CRISP 控制器** | 笛卡尔阻抗/操作空间控制，学习策略接口 | `crisp_controllers` |

### 7.2 MTC Pick & Place 实例

```python
# MoveIt Task Constructor — 结构化抓取放置任务
from moveit.task_constructor import core, stages

task = core.Task()
task.name = "pick_and_place"

# Stage 1: 移动到预抓取位姿 (关节空间)
move_to_pick = stages.MoveTo("move_to_pick", planner)
move_to_pick.setGroup("arm_group")
move_to_pick.setGoal(pick_pose_above)  # 抓取点上方 10cm

# Stage 2: 接近目标 (笛卡尔直线)
approach = stages.MoveRelative("approach", planner)
approach.setGroup("arm_group")
approach.setDirection([0, 0, -1])  # 向下 -Z 方向
approach.setMaxDistance(0.10)       # 10cm

# Stage 3: 闭合夹爪
grasp = stages.MoveTo("grasp", gripper_planner)
grasp.setGroup("gripper_group")

# Stage 4: 提起 (笛卡尔直线)
lift = stages.MoveRelative("lift", planner)
lift.setGroup("arm_group")
lift.setDirection([0, 0, 1])
lift.setMaxDistance(0.15)

# Stage 5: 移动到放置位姿
move_to_place = stages.MoveTo("move_to_place", planner)
move_to_place.setGroup("arm_group")
move_to_place.setGoal(place_pose_above)

# Stage 6: 释放
release = stages.MoveTo("release", gripper_planner)
release.setGroup("gripper_group")

# 连接各阶段
task.add(move_to_pick)
task.add(approach)
task.add(grasp)
task.add(lift)
task.add(move_to_place)
task.add(release)

# 执行
task.plan()
task.execute()
```

### 7.3 推荐实践项目

| 项目 | 技能点 | 链接 |
|------|--------|------|
| UR3 Pick & Place | MTC + LLM 规划 + SAC RL | [UR3_ROS2_PICK_AND_PLACE](https://github.com/darshmenon/UR3_ROS2_PICK_AND_PLACE) |
| AnyGrasp + MoveIt2 | 抓取检测 + 运动规划完整链路 | [anygrasp_ros](https://github.com/CollaborativeRoboticsLab/anygrasp_ros) |
| NVIDIA Isaac 抓取 | cuMotion + FoundationPose + Assembly | [Isaac for Manipulation](https://nvidia-isaac-ros.github.io/reference_workflows/isaac_for_manipulation/) |

---


---

### 📋 知识清单：复刻抓取项目必学

#### 手眼标定
```
☐ 相机内参标定: 棋盘格→camera_calibration→内参矩阵K(3×3)+畸变系数D(5×1)
☐ ArUco标记: 生成标记板→PnP解算→相机到标记的6D变换
☐ AX=XB原理: 理解封闭方程的含义，A是机器人运动，B是相机观测，X是待求的相机-末端变换
☐ Tsai求解器: 旋转和平移解耦→先解R(最小二乘)→再解t→精度最高
☐ Daniilidis求解器: 对偶四元数→同时求解R+t→数学上更优雅
☐ eye-in-hand标定: 相机装末端→机器人运动15+次→easy_handeye2→求解X
☐ eye-to-hand标定: 相机固定→机器人末端装标记→15+次拍照→求解X
☐ 标定验证: 重投影误差<2px为优秀→用标定结果变换物体坐标到基座→实际抓取验证

【去哪学】
📁 handeye_calibration_ros2: https://github.com/shengyangzhuang/handeye_calibration_ros2
📁 ros2_handeye_calibration(easy_handeye2): https://github.com/giuschio/ros2_handeye_calibration
📺 B站搜索: "手眼标定 原理 AX=XB" "easy_handeye ROS2"
```

#### 抓取检测
```
☐ 抓取定义: 6-DOF抓取位姿(位置+朝向)+夹爪开合宽度
☐ 力闭合条件: 接触力锥体包含原点→抓取稳定
☐ AnyGrasp: RGB-D输入→提取候选抓取点→碰撞过滤→质量排序→最佳抓取位姿
☐ Contact-GraspNet: 场景点云→接触点预测→抓取位姿生成（适合多指手）
☐ GPD(Grasp Pose Detection): 点云→采样→分类打分→6-DOF抓取
☐ 抓取筛选: FCL碰撞检测→IK求解率→可达性评分→排序取Top5
☐ 平行爪适配: Robotiq 2F-85/140夹爪的抓取位姿约束
☐ 吸盘适配: Schunk真空吸盘的吸附点选择（平面+法向量）

【去哪学】
📁 anygrasp_ros: https://github.com/CollaborativeRoboticsLab/anygrasp_ros
📁 contact_graspnet_ros2: https://github.com/zhaohuajing/contact_graspnet_ros2
📁 dgl_ros: https://github.com/sebbyjp/dgl_ros
```

#### 运动规划与控制
```
☐ MoveIt2 PlanningScene: 添加/移除碰撞对象→更新规划场景
☐ MTC(MoveIt Task Constructor): Stage流水线→串行+并行阶段→错误恢复
☐ PILZ工业规划器: PTP(快速点到点)/LIN(直线笛卡尔)/CIRC(圆弧笛卡尔)
☐ Cartesian Path: computeCartesianPath→直线/圆弧/Z字形路径→waypoints插值
☐ cuMotion(NVIDIA): GPU加速时间最优规划→替代OMPL→10倍速度提升
☐ CRISP Controllers: 笛卡尔阻抗控制→操作空间控制→学习策略接口
☐ 实时控制: JointTrajectoryController→FollowJointTrajectory Action→1kHz控制循环

【去哪学】
📖 MoveIt2官方: https://moveit.picknik.ai/
📖 MTC文档: https://moveit.picknik.ai/main/doc/examples/mtc/mtc_tutorial.html
📁 NVIDIA cuMotion: https://github.com/NVIDIA-ISAAC-ROS/isaac_ros_cumotion
📁 CRISP Controllers: https://github.com/learnsyslab/crisp_controllers
📺 B站搜索: "MoveIt Task Constructor" "MoveIt2 运动规划"
```

### 🎯 复刻项目指南

| 项目 | 核心知识链 | 典型流程 |
|------|----------|---------|
| 传送带分拣 | 标定+检测→抓取 | 相机触发→YOLO检测→手眼变换→抓取位姿→MTC Pick&Place |
| 散乱料箱拣选 | 3D姿态+AnyGrasp+避障 | RGB-D→FoundationPose→AnyGrasp→碰撞过滤→MoveIt2规划 |
| 焊接 | CAD焊缝提取+路径规划 | CAD导入→焊缝路径生成→PILZ LIN运动→焊枪姿态保持 |
| 装配 | 力控+MTC+接触检测 | MTC接近阶段→力控插入阶段→力矩监控→接触确认 |



---

## 八、任务编排与 AI 规划

> 📅 学习周期：2-3 周 | 🎯 目标：掌握行为树 + VLA/LLM 任务规划

### 8.1 知识点清单

| 序号 | 知识点 | 核心概念 | 关键库/工具 |
|------|--------|----------|------------|
| 7.1 | **行为树基础** | Sequence/Fallback/Parallel/Decorator 节点 | `BehaviorTree.CPP` v4 |
| 7.2 | **行为树 + ROS2** | Action 节点、条件节点(读取 Topic)、BT → MoveIt2 | `BehaviorTree.ROS2` |
| 7.3 | **NEXUS 产线编排** | 多工位行为树，硬件无关任务分配 | `osrf/nexus` |
| 7.4 | **LLM 任务分解** | 自然语言→子任务序列→行为树/ROS2 Action | Ollama + DeepSeek/Llama3 |
| 7.5 | **VLA 端到端** | 视觉输入→自然语言指令→动作输出(单模型) | StarVLA, Qwen-VLA, π0 |
| 7.6 | **VLM 场景理解** | 图像+文本→语义场景图→任务规划 | GPT-4V, Qwen-VL |

### 8.2 行为树示例：工业拣选任务

```xml
<!-- pick_and_inspect.xml — 行为树定义 -->
<root>
  <BehaviorTree ID="PickAndInspect">
    <Sequence>
      <!-- 1. 检测托盘是否有零件 -->
      <DetectParts camera_topic="/camera/color" min_confidence="0.7"/>
      <!-- 2. 移动到预抓取位姿 -->
      <MoveToPose target="pre_grasp"/>
      <!-- 3. 抓取 -->
      <PickObject grasp_force="10.0"/>
      <!-- 4. 移动到检测工位 -->
      <MoveToPose target="inspection_station"/>
      <!-- 5. 触发 AOI 检测 -->
      <TriggerInspection result_topic="/aoi/result"/>
      <!-- 6. 根据检测结果分拣 -->
      <Fallback>
        <Sequence>
          <Condition topic="/aoi/result" value="PASS"/>
          <MoveToPose target="pass_bin"/>
        </Sequence>
        <MoveToPose target="reject_bin"/>
      </Fallback>
      <!-- 7. 释放 -->
      <PlaceObject/>
    </Sequence>
  </BehaviorTree>
</root>
```

### 8.3 推荐实践项目

| 项目 | 技能点 | 链接 |
|------|--------|------|
| NLP Pick & Place | Ollama LLM + 行为树 → 多步抓取 | [nlp-pnp-robotic-arm](https://github.com/sahilrajpurkar03/nlp-pnp-robotic-arm) |
| NEXUS 产线编排 | 多工位行为树 | [osrf/nexus](https://github.com/osrf/nexus) |
| StarVLA 微调 | VLA 模型自定义训练 | [starVLA](https://github.com/starVLA/starVLA) |

---


## 九、PLC 集成与工业通信

> 📅 学习周期：1-2 周 | 🎯 目标：ROS2 ↔ PLC 双向实时通信

### 9.1 知识点清单

| 序号 | 知识点 | 适用 PLC | 关键库/工具 |
|------|--------|---------|------------|
| 8.1 | **EtherNet/IP** | Allen-Bradley (Rockwell) | `plc_ros2_bridge`, `cpppo` |
| 8.2 | **OPC UA** | Siemens S7-1500, Beckhoff | `opcua_ros2`, `open62541` |
| 8.3 | **Modbus TCP/RTU** | 通用 PLC / 传感器 | `libmodbus`, `pymodbus` |
| 8.4 | **Profinet** | Siemens S7-1200/1500 | Intel Motion-Control Gateway |
| 8.5 | **Snap7 (S7 协议)** | Siemens S7-300/400/1200/1500 | `python-snap7` |
| 8.6 | **安全联锁** | 安全 PLC (Pilz, Sick) | 硬件安全回路 + ROS2 状态监控 |

### 9.2 典型 PLC 集成场景
![PLC集成架构](diagrams/06-plc-integration.png)


```
  EtherNet/IP / OPC UA
  ROS2 主控    ←→   PLC (产线)
       ▼                                              ▼
   机械臂控制                                     传送带/传感器
   (ros2_control)                                 (PLC I/O)
```

### 9.3 推荐实践项目

| 项目 | 说明 | 链接 |
|------|------|------|
| _controller_ | ROS2 ↔ PLC 桥接 (EtherNet/IP + OPC UA) | [GitHub](https://github.com/Seyi-roboticist/_controller_) |
| AI Surface Inspection | YOLOv8 检测 → Snap7 → Siemens PLC 停机 | [GitHub](https://github.com/enesuslu15/AI-Powered-Surface-Inspection-System) |
| STAI 传送带检测 | PatchCore + FastAPI → ABB GoFa 抓取 | [GitHub](https://github.com/kocaemre/stai) |

---


---

### 📋 知识清单：复刻多工位产线必学

#### 行为树任务编排
```
☐ BehaviorTree.CPP v4: Sequence→/Fallback?/Parallel⇉/Decorator◇四种核心节点
☐ 行为树+ROS2: Action节点(调用ROS2 Action)→Condition节点(订阅Topic)→Decorator(超时/重试)
☐ NEXUS产线编排: 多工位行为树→硬件无关任务分配→产线级协调
☐ 行为树vs状态机: 行为树适合复杂条件分支/可复用子树，状态机适合线性流程
☐ Groot2可视化: 拖拽编辑行为树→实时监控运行状态→导出XML

【去哪学】
📖 BehaviorTree.CPP: https://www.behaviortree.dev/
📁 NEXUS: https://github.com/osrf/nexus
📺 B站搜索: "行为树 机器人 任务编排"
```

#### LLM/VLA 任务规划
```
☐ LLM任务分解: Ollama本地部署→DeepSeek/Llama3→自然语言→JSON任务序列
☐ LLM→ROS2: 自然语言"抓红色螺丝"→LLM解析→{"action":"pick","target":"red_screw","bin":"A"}
☐ VLA端到端: StarVLA/Qwen-VLA→视觉+语言输入→直接输出动作序列
☐ VLM场景理解: GPT-4V/Qwen-VL→图像描述→物体关系图→任务可行性判断
☐ 反馈闭环: 相机验证→检测结果→LLM决策调整→重新规划

【去哪学】
📁 starVLA: https://github.com/starVLA/starVLA
📁 nlp-pnp-robotic-arm: https://github.com/sahilrajpurkar03/nlp-pnp-robotic-arm
📺 B站搜索: "Ollama 机器人" "LLM 机械臂控制"
```

#### PLC 工业通信
```
☐ EtherNet/IP: Allen-Bradley PLC通信→cpppo库→读写PLC Tag
☐ OPC UA: Siemens/Beckhoff→open62541→发现节点→读写变量→订阅事件
☐ Modbus TCP: 通用工业协议→pymodbus→读写保持寄存器(地址40001+)/线圈
☐ Profinet: Siemens S7-1200/1500→Intel Motion-Control Gateway
☐ Snap7: Siemens S7协议Python库→直接读写DB块
☐ 安全联锁: 安全PLC(Pilz/Sick)→硬件安全回路→独立于ROS2的紧急停止

【去哪学】
📁 _controller_ PLC桥接: https://github.com/Seyi-roboticist/_controller_
📁 AI检测+Snap7+PLC: https://github.com/enesuslu15/AI-Powered-Surface-Inspection-System
📺 B站搜索: "OPC UA Python" "Siemens Snap7 Python"
```

### 🎯 复刻项目指南

| 产线类型 | 编排方式 | 通信方式 |
|---------|---------|---------|
| 单工位视觉分拣 | 行为树: 检测→抓取→检测→分拣→释放 | Topic+Action |
| 多工位产线 | NEXUS编排: 工位1上料→工位2加工→工位3检测 | EtherNet/IP+OPC UA |
| 自然语言操作 | LLM→JSON→行为树→ROS2 Action | Ollama HTTP API |
| PLC集成产线 | ROS2处理视觉→PLC控制传送带→机器人执行 | OPC UA/Modbus + Snap7 |



---

## 十、生产部署与优化

> 📅 学习周期：2-3 周 | 🎯 目标：实时内核 + 性能优化 + 容器化部署 + Sim-to-Real

### 10.1 知识点清单

| 序号 | 知识点 | 核心要点 | 关键工具 |
|------|--------|----------|----------|
| 9.1 | **PREEMPT_RT 实时内核** | 1kHz 控制循环、确定性延迟 | Linux RT Kernel 6.x |
| 9.2 | **性能分析** | 推理延迟分析、ROS2 trace、流水线并行 | `ros2 trace` (LTTng), `perf` |
| 9.3 | **多传感器同步** | 时间戳对齐(硬件触发/软件插值)、ApproximateTime | `message_filters` |
| 9.4 | **DAG 优化** | DDS QoS 配置、Zero-copy、SHM (共享内存) | Cyclone DDS / Fast DDS |
| 9.5 | **NITROS 加速** | NVIDIA Isaac ROS GPU 零拷贝管道 | `isaac_ros_nitros` |
| 9.6 | **Sim-to-Real 迁移** | 仿真训练→域随机化→真实部署 | Isaac Sim, Domain Rand. |

### 10.2 性能优化清单（工业部署必查）

```
☐ DDS 配置: 使用 Cyclone DDS (工业场景最稳定)
☐ QoS 策略: 控制信号用 RELIABLE, 传感器用 BEST_EFFORT + KEEP_LAST
☐ SHM 零拷贝: 大图像/点云使用 Shared Memory 传输
☐ TensorRT 量化: FP16 → 推理延迟减半, INT8 → 再减半
☐ CUDA Streams: 视觉预处理 + 推理 + 后处理流水线并行
☐ 实时线程: ros2_control 节点绑定 CPU 核心 + SCHED_FIFO
☐ 时间同步: 传感器硬件触发或 message_filters::ApproximateTime
☐ GPU 显存: 监控 nvidia-smi，避免 OOM
☐ DDS Discovery: 限制 Discovery 流量，避免多机网络风暴
☐ MCAP 压缩: 使用 zstd 压缩降低存储 90%
```

---


---

### 📋 知识清单：工业部署必学

```
☐ PREEMPT_RT内核: 打实时补丁→内核配置→验证确定性延迟<100μs
☐ CPU隔离: isolcpus→ros2_control节点绑定专用核心→SCHED_FIFO调度
☐ DDS选型: Cyclone DDS(工业推荐)/Fast DDS(广泛支持)/Connext(商业)
☐ QoS配置: RELIABLE(控制信号不丢包)/BEST_EFFORT(传感器允许丢帧)/KEEP_LAST(队列长度)
☐ SHM零拷贝: 大图像/点云→Shared Memory→避免序列化开销
☐ NITROS加速: NVIDIA Isaac ROS→GPU零拷贝管道→预处理+推理+后处理流水线
☐ 传感器同步: 硬件触发(编码器/光电)→message_filters::ApproximateTime→时间戳对齐
☐ ros2 trace: LTTng→记录所有回调耗时→找出瓶颈
☐ TensorRT优化: FP16量化→延迟减半/INT8量化→再减半→精度验证
☐ CUDA Streams: 图像预处理(Stream1)+推理(Stream2)+后处理(Stream3)→流水线并行
☐ MCAP压缩: rosbag2→zstd压缩→存储减少90%
☐ 多机时间同步: PTP(IEEE 1588)→chrony→所有机器<1ms时间偏差
☐ DDS Discovery限制: ROS_LOCALHOST_ONLY/ROS_DISCOVERY_SERVER→减少网络风暴

【去哪学】
📖 PREEMPT_RT: https://wiki.linuxfoundation.org/realtime/start
📖 Cyclone DDS: https://cyclonedds.io/
📖 ros2_tracing: https://github.com/ros2/ros2_tracing
📺 B站搜索: "ROS2 实时内核" "ROS2 性能优化"

### 🎯 复刻项目指南

| 部署场景 | 关键配置 | 性能目标 |
|---------|---------|---------|
| 仿真开发 | 普通Ubuntu + Fast DDS + symlink-install | 迭代速度优先 |
| 单机真机 | Cyclone DDS + SHM + ROS_LOCALHOST_ONLY | <5ms控制延迟 |
| 多机产线 | PREEMPT_RT + PTP同步 + Cyclone DDS | 1kHz控制+<100μs抖动 |
| Jetson边缘 | TensorRT FP16 + NITROS + SHM | <30ms端到端延迟 |


---

## 十一、机器人 AI 大模型（VLA/VLM）

### 11.1 为什么机器人行业需要 AI 大模型？

传统机器人编程需要针对每个任务、每种机器人、每个环境单独编写代码。VLA (Vision-Language-Action) 改变了这一范式：**一个模型可跨多种机器人、多种任务、多种环境泛化**。

- **零样本/少样本切换任务**：自然语言指令即可改变行为，无需重新编程
- **跨机器人型号迁移**：同一模型适配 UR、ABB、Franka、人形等不同机器人
- **适应非结构化环境**：处理料箱散乱、光照变化、物体位姿不确定

### 11.2 2026 年最热门 VLA 项目排名

| 排名 | 项目 | Stars | 核心能力 | 机器人行业应用 |
|------|------|-------|----------|---------------|
| ⭐1 | **[Tencent-Hunyuan/Hy-Embodied-0.5-VLA](https://github.com/Tencent-Hunyuan/Hy-Embodied-0.5-VLA)** | **NEW** | 流匹配动作专家，10000+小时 UMI 示教 | RoboTwin 2.0 SOTA (90.9%) |
| ⭐2 | **[jonyzhang2023/awesome-embodied-vla](https://github.com/jonyzhang2023/awesome-embodied-vla-va-vln)** | **3252** | VLA/VA/VLN 论文+项目最全收录 | 行业全景导航 |
| ⭐3 | **[starVLA/starVLA](https://github.com/starVLA/starVLA)** | **2841** | 模块化 VLA，可换 Backbone/Action Head | 统一训练框架，快速原型 |
| ⭐4 | **[open-gigaai/giga-brain-0](https://github.com/open-gigaai/giga-brain-0)** | **NEW** | 世界模型增强 VLA，减少真实数据依赖 | CVPR 2026 挑战赛冠军 |
| ⭐5 | **[AgibotTech/ACoT-VLA](https://github.com/AgibotTech/ACoT-VLA)** | **NEW** | CVPR 2026，动作链式思维推理 | LIBERO 98.5% 成功率 |
| ⭐6 | **[baaivision/UniVLA](https://github.com/baaivision/UniVLA)** | **NEW** | ICLR 2026，统一机器人+自动驾驶 VLA | 跨领域通用策略 |
| ⭐7 | **[microsoft/VITRA](https://github.com/microsoft/VITRA)** | **NEW** | ICRA 2026，从人类活动视频预训练 VLA | 无需机器人数据训练 |
| ⭐8 | **[OpenDriveLab/WholebodyVLA](https://github.com/OpenDriveLab/WholebodyVLA)** | **NEW** | ICLR 2026，全身运动操纵统一 VLA | 人形机器人控制 |
| ⭐9 | **[Robbyant/lingbot-vla](https://github.com/Robbyant/lingbot-vla)** | **NEW** | 20000 小时真实数据，9 种双臂配置 | 工业双臂操作 |
| ⭐10 | **[unitreerobotics/unifolm-vla](https://github.com/unitreerobotics/unifolm-vla)** | — | 宇树人形机器人 VLA，12 类复杂任务 | 人形机器人操作 |

### 11.3 VLA 核心模型对比（2025-2026 标杆）

| 模型 | 组织 | 参数 | 开放度 | 动作解码 | 适用场景 |
|------|------|------|--------|----------|----------|
| **Hy-VLA** | 腾讯混元 | — | 开源 (HuggingFace) | 流匹配 | 双臂精细操作 |
| **ACoT-VLA** | 智元机器人 | — | 开源 | 动作 CoT + 自回归 | 通用操作 (CVPR 2026) |
| **OpenVLA** | Stanford/TRI | 7B | 开源 | 自回归离散 | 最广泛开源基线 |
| **Octo** | Berkeley | Octo-base/small | Apache 2.0 | 扩散 | 通用操作基础策略 |
| **π0 / π0.5** | Physical Intelligence | 3B | 开源 | 流匹配 | 精细操作 |
| **GR00T N1.6** | NVIDIA | — | NVIDIA 生态 | 扩散/流匹配 | 人形+工业臂 |
| **Qwen-VLA** | 阿里通义 | 5.35B | 开源 | DiT 扩散 | 操作+导航统一 |
| **X-VLA** | 清华 | 0.9B | Apache 2.0 | Soft-Prompt | 轻量跨机器人泛化 |
| **GigaBrain-0** | GigaAI | — | 开源 | 世界模型增强 | 少数据训练 |

### 11.4 VLA 技术架构两大流派

| 对比维度 | ① 自回归派 (Auto-regressive) | ② 扩散/流匹配派 (Diffusion/Flow) |
|---------|--------------------------|-------------------------------|
| **核心思想** | 将连续动作离散化为Token，逐Token预测 | 从噪声逐步去噪/流变换生成连续动作 |
| **代表模型** | RT-2, OpenVLA, Octo | π0, Hy-VLA, Qwen-VLA |
| **动作表示** | 离散Token（如256个bin） | 连续值（直接输出关节角度） |
| **优势** | 强域内性能、推理快 | 精细操作精度高、多模态分布自然建模 |
| **劣势** | 离散化损失精度 | 推理需多步去噪、速度较慢 |
| **2026代表** | ACoT-VLA（动作链式思维） | StarVLA-Flow, GR00T N1.6 |

**VLA 推理数据流：**
![VLA推理数据流](diagrams/04-vla-flow.png)

```
相机图像 ──→ 视觉编码器(CLIP/DINOv3/SigLIP) ──→ 视觉Token
                                                      ↓
自然语言指令 ──→ 文本编码器(LLM Tokenizer) ──→ 文本Token
                                                      ↓
                              跨模态融合(LLM Backbone: Llama/Qwen)
                                                      ↓
                              动作解码器(Flow Matching / DiT / 自回归)
                                                      ↓
                              动作序列 [joint1, joint2, ..., gripper] → ros2_control
```

> 📌 2026 趋势：流匹配(Flow Matching)成为主流，Hy-VLA、π0.5、GigaBrain-0 均采用此方案。

### 11.5 VLA 在工业中的典型部署流程

```
用户自然语言指令 ("把红色螺丝放到蓝色托盘")
        ↓
VLM 视觉语言理解 (CLIP/Qwen-VL 编码 → 场景语义理解)
        ↓
VLA 动作生成 (流匹配/自回归 → 末端轨迹/关节角度序列)
        ↓
ros2_control 执行 (JointTrajectoryController / CRISP 控制器)
        ↓
反馈闭环 (相机实时检测 → FoundationPose 位姿验证 → 动作调整)
        ↓
PLC 信号联动 (传送带启停/安全门/报警灯)
```

---


## 十二、机器人学习：模仿学习与强化学习

### 12.1 为什么工业机器人需要 IL + RL？

VLA 大模型提供了通用感知-决策-行动能力，但要让机器人在真实工业环境中稳定执行精细操作，**模仿学习 (IL)** 和 **强化学习 (RL)** 是不可替代的训练范式：

- **IL**：从人类示教数据直接学习策略，快速上手，适合抓取、装配、焊接
- **RL**：通过试错优化策略，适合灵巧操作、力控、动态适应
- **Sim-to-Real**：仿真训练 → 真实迁移，大幅降低试错成本

### 12.2 最热门机器人学习项目

| 排名 | 项目 | Stars | 核心能力 | 工业应用 |
|------|------|-------|----------|----------|
| ⭐1 | **[huggingface/lerobot](https://github.com/huggingface/lerobot)** | **25,000** | HuggingFace 官方端到端机器人学习库 | IL + RL + VLA 统一框架 |
| ⭐2 | **[isaac-sim/IsaacLab](https://github.com/isaac-sim/IsaacLab)** | **7,364** | NVIDIA GPU 加速机器人学习仿真 | RL 训练 + Sim-to-Real |
| ⭐3 | **[real-stanford/diffusion_policy](https://github.com/real-stanford/diffusion_policy)** | **3,969** | 扩散策略：去噪生成机器人动作 | 精细操作模仿学习 |
| ⭐4 | **[MarkFzp/act-plus-plus](https://github.com/MarkFzp/act-plus-plus)** | **3,620** | ACT + Mobile ALOHA 双臂操作 | 双臂移动操作 IL |
| ⭐5 | **[ARISE-Initiative/robosuite](https://github.com/ARISE-Initiative/robosuite)** | **2,344** | MuJoCo 仿真 + 标准化基准 | 机器人学习研究 |
| ⭐6 | **[ARISE-Initiative/robomimic](https://github.com/ARISE-Initiative/robomimic)** | **1,361** | 示教学习模块化框架 | IL 算法对比基准 |
| ⭐7 | **[NVlabs/COMPASS](https://github.com/NVlabs/COMPASS)** | **NEW** | ICRA 2026，跨机器人策略迁移 | IL预训练+残差RL+蒸馏 |
| ⭐8 | **[Renforce-Dynamics/MultiModalWBC](https://github.com/Renforce-Dynamics/MultiModalWBC)** | **NEW** | RA-L 2026，多模态全身控制 | 人形模仿学习 |
| ⭐9 | **[NVlabs/mimicgen](https://github.com/NVlabs/mimicgen)** | **562** | 自动数据生成：10 示教 → 50000+ 轨迹 | 规模化训练数据 |
| ⭐10 | **[innovator-zero/piper-aio](https://github.com/innovator-zero/piper-aio)** | **NEW** | AgileX Piper 臂全流程 IL 栈 | 真实机器人学习 |

### 12.3 LeRobot — 机器人学习的「PyTorch」

**LeRobot** (ICLR 2026, ⭐25K) 是 HuggingFace 推出的机器人学习统一框架：

| 类别 | 算法 | 特点 | 工业场景 |
|------|------|------|----------|
| **模仿学习** | ACT | 预测动作序列块，减少累积误差 | 装配动作序列学习 |
| | Diffusion Policy | 扩散去噪生成动作，15 任务提升 47% | 精细抓取/插拔操作 |
| | VQ-BeT | 向量量化行为 Transformer | 离散动作任务 |
| | Multitask DiT Policy | 多任务扩散 Transformer | 多产品线共享策略 |
| **强化学习** | HIL-SERL | 人机交互 RL | 力控装配 |
| | TDMPC | 时域模型预测控制 | 动态操作 |
| **VLA** | 多种 VLA 策略 | 视觉-语言-动作统一 | 端到端操作 |

**LeRobot 全流程：**
```
数据采集 (遥操作/VR/SpaceMouse) → 训练 (PyTorch + Wandb)
    → 部署 (ONNX/TRT + ROS2 集成) → 评估 (仿真+真机)
```

### 12.4 Diffusion Policy — 模仿学习的革命

| 对比维度 | 传统 BC (行为克隆) | Diffusion Policy |
|----------|-------------------|-----------------|
| 动作预测 | 单点估计 | 分布采样，自然建模多模态 |
| 多模态处理 | 取平均（失败） | 多可行方案共存 |
| 平滑性 | 需额外后处理 | 天然时序平滑 |
| 性能提升 | 基线 | 平均提升 **46.9%** |
| Push-T 成功率 | — | **95%** (人类 100%) |

![Sim-to-Real流程](diagrams/07-sim2real.png)

### 12.5 Isaac Lab v3.0 — 工业级 RL 训练

```
  Isaac Lab v3.0 核心能力
  ┤
  • 16+ 机器人模型（臂/足/人形）
  • 30+ 预置训练环境
  • 支持: RSL RL / SKRL / SB3 / RL Games
  • 多智能体 RL
  • GPU 并行: 100K+ FPS 训练速度
  • 域随机化 + 教师-学生蒸馏
  • Sim-to-Real: 仿真训练→真实部署
  • 遥操作数据采集: SpaceMouse/VR/手机
  • Isaac Sim 4.0 集成 (2026)
```

### 12.6 工业机器人 Sim-to-Real 典型流程

```
第1步: Isaac Lab 仿真环境搭建
  导入机器人 URDF + 工件 CAD
  配置物理参数（质量/摩擦/执行器动态）
  域随机化（光照/纹理/位置 ±10%）

第2步: RL 训练（教师策略）
  PPO/SAC 算法
  使用仿真专属观测（真实速度/力矩/碰撞信息）
  GPU 并行 100K+ FPS

第3步: 教师-学生蒸馏
  学生只使用真实传感器观测（RGB-D/关节编码器）
  行为克隆: MSE(教师动作, 学生动作)
  残差 RL 微调

第4步: 策略导出与部署
  ONNX/TensorRT 导出
  ROS2 节点集成 + CRISP 控制器
  真实机器人推理执行
```

### 12.7 模仿学习数据采集方案对比

| 方案 | 硬件 | 成本 | 精度 | 适用场景 |
|------|------|------|------|----------|
| **Mobile ALOHA** | 双臂 + 移动底座 | ~$32K | 高 | 科研/高质量数据 |
| **SpaceMouse** | 3D 鼠标 | ~$300 | 中 | 入门/原型验证 |
| **VR 手柄** | Quest/Index | ~$500 | 中高 | 直观遥操作 |
| **主从遥操作** | 同构机械臂 | ~$5K | 最高 | 工业级精准示教 |
| **MimicGen 自动生成** | 仅需 GPU | 免费 | 大规模 | 数据增强/规模化 |

---


## 十三、机器人数据集与仿真基准

### 13.1 顶级机器人数据集

| 数据集 | 规模 | 机器人类型 | 适用场景 | 获取 |
|--------|------|-----------|----------|------|
| **Open X-Embodiment (OXE)** | 1M+ 轨迹，22 种机器人，527 技能 | 单臂/双臂/四足 | 跨机器人泛化训练 | [Website](https://robotics-transformer-x.github.io/) |
| **DROID** | 76K 演示，564 场景，86 任务 | Franka Panda ×64 | 高质量操作策略 | [Website](https://droid-dataset.github.io/) |
| **Bridge V2** | 60K 集 | WidowX | 日常操作研究 | [Website](https://rail-berkeley.github.io/bridgedata/) |
| **LIBERO** | 130 任务 ×4 套件 | 多种机械臂 | 终身学习基准 | [GitHub](https://github.com/Lifelong-Robot-Learning/LIBERO) |
| **RoboTwin 2.0** | 双臂操作基准 | 双臂机器人 | VLA 评估 (Hy-VLA SOTA) | — |
| **GenBot-1K** | 1000 场景程序化生成 | 人形/四足/六足 | 运动控制 | — |

### 13.2 仿真基准平台

| 平台 | Stars | 特点 | 工业应用 |
|------|-------|------|----------|
| **[NVlabs/RoboLab](https://github.com/NVlabs/RoboLab)** | — | NVIDIA 官方，120 任务，Isaac Lab 构建 | 通用策略大规模评估 |
| **[Lifelong-Robot-Learning/LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO)** | **1830** | 130 任务程序化生成，终身学习 | 多任务策略验证 |
| **[robfiras/loco-mujoco](https://github.com/robfiras/loco-mujoco)** | — | 12 人形+4 四足，22000+ MoCap 数据 | 全身运动 IL 基准 |
| **[NVlabs/dexmimicgen](https://github.com/NVlabs/dexmimicgen)** | — | 双臂灵巧操作数据生成 | 高难度操作任务 |
| **[InternRobotics/GenManip](https://github.com/InternRobotics/GenManip)** | — | CVPR 2025，Isaac Sim 规模化 | 泛化操作基准 |

---


---

### 📋 知识清单：复刻 AI 驱动机器人必学

#### VLA 大模型（视觉-语言-动作）
```
☐ VLA架构理解: 视觉编码器(CLIP/DINOv3)→语言模型(Llama/Qwen)→动作解码器(Flow/DiT)
☐ 自回归派: RT-2/OpenVLA/Octo→离散动作Token预测→推理快、强域内性能
☐ 流匹配派: π0/Hy-VLA/Qwen-VLA→连续动作分布→精细操作精度高（2026主流）
☐ StarVLA框架: 模块化→可换Backbone/Action Head→快速原型验证
☐ VLA微调: LoRA/QLoRA→用自己的机器人数据微调→100条示教即可
☐ VLA部署: ONNX/TensorRT导出→ROS2节点集成→Jetson推理
☐ LLM任务规划: Ollama+DeepSeek→自然语言→JSON任务序列→行为树→ROS2 Action
☐ VLM场景理解: GPT-4V/Qwen-VL→图像→物体关系图→任务可行性判断

【去哪学】
📁 starVLA: https://github.com/starVLA/starVLA (2,841⭐)
📁 awesome-embodied-vla: https://github.com/jonyzhang2023/awesome-embodied-vla (3,252⭐)
📁 Hy-VLA(腾讯): https://github.com/Tencent-Hunyuan/Hy-Embodied-0.5-VLA
📁 ACoT-VLA(智元CVPR'26): https://github.com/AgibotTech/ACoT-VLA
📺 B站搜索: "VLA 机器人" "具身智能大模型"
```

#### 模仿学习（从示教中学习）
```
☐ LeRobot框架: HuggingFace→数据采集(遥操作/VR)→训练(ACT/Diffusion)→部署(ONNX)
☐ ACT原理: Action Chunking Transformer→预测未来K步动作块→时序集成减少抖动
☐ Diffusion Policy原理: 扩散去噪→逐步从噪声生成动作→多模态自然建模
☐ Diffusion Policy训练: 30+示教→U-Net→DDIM采样→推理30Hz控制
☐ 数据采集方案: SpaceMouse($300)/VR手柄($500)/主从遥操作($5K)/MimicGen自动生成(免费)
☐ Sim-to-Real流程: Isaac Lab训练教师策略→域随机化→学生蒸馏(只用真实传感器)→真机部署

【去哪学】
📁 LeRobot: https://github.com/huggingface/lerobot (25,000⭐)
📁 Diffusion Policy: https://github.com/real-stanford/diffusion_policy (3,969⭐)
📁 act-plus-plus: https://github.com/MarkFzp/act-plus-plus (3,620⭐)
📺 B站搜索: "LeRobot 模仿学习" "Diffusion Policy 机器人"
```

#### 强化学习（从试错中学习）
```
☐ PPO算法: 策略梯度→GAE优势估计→clip裁剪→稳定训练
☐ SAC算法: 最大熵RL→自动温度调节→连续动作空间最优
☐ Isaac Lab v3.0: GPU并行4096环境→100K FPS→PPO/SAC训练→教师-学生蒸馏
☐ 域随机化: 质量/摩擦/光照/纹理随机→提高Sim-to-Real泛化
☐ 教师-学生蒸馏: 教师(全状态)→学生(仅传感器)→行为克隆→残差RL微调
☐ COMPASS(ICRA'26): IL预训练→残差RL跨机器人泛化→策略蒸馏→零样本迁移

【去哪学】
📁 Isaac Lab: https://github.com/isaac-sim/IsaacLab (7,364⭐)
📁 COMPASS: https://github.com/NVlabs/COMPASS
📁 robosuite: https://github.com/ARISE-Initiative/robosuite (2,344⭐)
📺 B站搜索: "Isaac Lab 强化学习" "机器人 Sim-to-Real"
```

#### 数据集
```
☐ Open X-Embodiment(OXE): 1M+轨迹/22种机器人/527技能→跨机器人预训练
☐ DROID: 76K演示/564场景/64台Franka→高质量操作策略
☐ LIBERO: 130任务×4套件→终身学习基准评估
☐ RoboTwin 2.0: 双臂操作基准→VLA评估(Hy-VLA SOTA 90.9%)

【去哪学】
📁 LIBERO: https://github.com/Lifelong-Robot-Learning/LIBERO (1,830⭐)
📖 OXE: https://robotics-transformer-x.github.io/
📖 DROID: https://droid-dataset.github.io/
```

### 🎯 复刻 AI 机器人项目指南

| 项目 | 技术路线 | 成本 |
|------|---------|------|
| 自然语言抓取 | Ollama + StarVLA + MoveIt2 | GPU(>=8GB) |
| 示教学习装配 | LeRobot + Diffusion Policy + SpaceMouse | 机械臂+$300 |
| Sim-to-Real 操作 | Isaac Lab训练 → 教师-学生蒸馏 → 真机 | GPU(>=16GB) |
| 跨机器人泛化 | COMPASS: IL预训练 → 残差RL → 蒸馏 | GPU(>=24GB) |


---

## 十四、工业异常检测与机器视觉质量检测

### 14.1 为什么机器人行业需要机器视觉检测？

在智能制造中，视觉检测是机器人自动化闭环的关键环节：
- **来料检测**：确保抓取对象质量合格
- **过程检测**：焊接质量、装配精度实时判断
- **成品检测**：AOI 光学检测替代人工目检
- **机器人视觉引导闭环**：检测结果直接反馈给机器人调整动作

### 14.2 2026 年最热门工业异常检测项目

| 排名 | 项目 | Stars | 核心能力 | 工业应用 |
|------|------|-------|----------|---------|
| ⭐1 | **[M-3LAB/awesome-industrial-anomaly-detection](https://github.com/M-3LAB/awesome-industrial-anomaly-detection)** | — | 最全论文+数据集收录 | 行业研究起点 |
| ⭐2 | **[LukasRoom/SuperADD](https://github.com/LukasRoom/SuperADD)** | **NEW** | CVPR 2026，免训练跨类别异常分割 | 一套参数跑所有产品线 |
| ⭐3 | **[gaobb/UniADet](https://github.com/gaobb/UniADet)** | **188** | 语言无关通用异常检测 SOTA | 零/少样本缺陷检测 |
| ⭐4 | **[jam-cc/AD-Copilot](https://github.com/jam-cc/AD-Copilot)** | — | MLLM 工业检测，超人类 82.3% | AI 替代人工目检 |
| ⭐5 | **[amazon-science/patchcore-inspection](https://github.com/amazon-science/patchcore-inspection)** | — | PatchCore 官方，99.6% AUROC | 精密缺陷定位 |
| ⭐6 | **[NinaNeon/IMDD-1M](https://github.com/NinaNeon/IMDD-1M-Towards-Open-Vocabulary-Industrial-Defect-)** | **18** | 124 万工业缺陷图文对 | 63 领域 421 缺陷训练 |
| ⭐7 | **[Georgekeepmoving/MMVIAD](https://github.com/Georgekeepmoving/MMVIAD)** | **NEW** | 多视角视频工业异常检测 | 产线视频流检测 |

### 14.3 2026 年顶会异常检测前沿方向

| 方向 | 代表工作 (CVPR/AAAI/ICLR 2026) | 技术路线 |
|------|-------------------------------|----------|
| **零样本免训练** | SuperADD, VisualAD, AnomalyVFM | DINOv3/ViT + Memory Bank |
| **VLM 驱动** | MoECLIP, FB-CLIP, UniMMAD | CLIP/MLLM + Prompt Learning |
| **3D 异常检测** | GS-CLIP, MambaAlign | 点云 + RGB-D + SSM |
| **MLLM 通用检测** | DifferAD-R1, Glove-MLLM, MMR-AD | MLLM + RL/Retrieval |
| **检索增强** | RAID, MRAD | 记忆库 + 检索 → 定位缺陷 |

### 14.4 工业检测主流算法对比

| 算法 | 原理 | LoC. AUROC | 推理速度 | 适用场景 |
|------|------|-----------|----------|----------|
| **PatchCore** | 特征记忆库 + KNN | 98.4% | 中等 | 半导体、PCB 精密检测 |
| **EfficientAD** | 师生知识蒸馏 | 97.1% | <100ms | 高速产线实时检测 |
| **FastFlow** | 标准化流 | 96.5% | 快 | 多品类混合产线 |
| **SuperADD (2026)** | DINOv3 Memory Bank | SOTA | 快 | 零样本跨产品线 |
| **UniADet** | 语言无关解耦 | SOTA | 中等 | 新产品快速上线 |
| **AD-Copilot** | MLLM 对比编码 | 82.3% (超人类) | 较慢 | 复杂场景替代人工 |

### 14.5 工业视觉检测 + 机器人系统集成项目

| 项目 | 场景 | 技术栈 | 链接 |
|------|------|--------|------|
| AI 表面检测 → PLC 停机 | 传送带检测 → Siemens PLC | YOLOv8 + Snap7 S7 | [GitHub](https://github.com/enesuslu15/AI-Powered-Surface-Inspection-System) |
| 传送带检测 → ABB 抓取 | 检测→分拣→剔除 | PatchCore + FastAPI + RobotStudio | [GitHub](https://github.com/kocaemre/stai) |
| Jetson 边缘 QC | ToF+RGB 多模态 | <47ms 推理 | [GitHub](https://github.com/Olib-AI/olib-jet-qc) |
| ROS2 AOI 框架 | PCB 光学检测 | GPIO 触发 | [open-aoi](https://github.com/ChrnyaevEK/open-aoi) |
| DLR 3D 检测 | RGB-D 重建 + 检测 | RViz2 可视化 | [vinspect](https://github.com/DLR-MO/vinspect) |

### 14.6 关键数据集

| 数据集 | 规模 | 类别数 | 用途 | 获取 |
|--------|------|--------|------|------|
| **MVTec AD** | 5.4K | 15 | 纹理+物体缺陷标准基准 | [Website](https://www.mvtec.com/company/research/datasets/mvtec-ad) |
| **VisA** | 10.8K | 12 | 更多样化缺陷类型 | [GitHub](https://github.com/amazon-science/spot-diff) |
| **Real-IAD** | 67K | 30 | 真实工业场景 | [Website](https://realiad4ad.github.io/) |
| **IMDD-1M** | 1.24M | 63 领域 421 缺陷 | 大规模多模态训练 | [GitHub](https://github.com/NinaNeon/IMDD-1M) |
| **BTAD** | 2.5K | 3 | 工业零部件缺陷 | [GitHub](https://github.com/YoungGodZ/BTAD) |

---


---

### 📋 知识清单：复刻工业检测项目必学

```
☐ 异常检测vs目标检测: 异常检测=判断"是不是正常"，目标检测=判断"是什么物体"
☐ MVTec AD数据集: 15类(5纹理+10物体)→理解缺陷标注格式→下载训练
☐ PatchCore原理: 正常图像→WideResNet50特征→Memory Bank→Coreset采样→KNN异常打分
☐ PatchCore训练: anomalib→backbone选型→coreset_sampling_ratio调优→保存checkpoint
☐ EfficientAD: 教师网络(大)→学生网络(小)→知识蒸馏→学生无法重建异常→推理最快<10ms
☐ FastFlow: 标准化流(Normalizing Flow)→正常分布建模→异常区域概率密度低→泛化最稳
☐ SuperADD(2026): DINOv3-ViT→Memory Bank→免训练→一套参数跑所有产品（CVPR 2026）
☐ UniADet: 语言无关解耦→零/少样本→新产品上线不需要重新训练
☐ AD-Copilot: MLLM多模态大模型→对比编码→超人类准确率(82.3%)→替代人工目检
☐ Anomalib框架: 23种算法统一API→训练→测试→部署→OpenVINO/TensorRT导出
☐ 3D异常检测: GS-CLIP→3D点云+CLIP→零样本3D缺陷检测
☐ PLC集成: 检测结果→Snap7→PLC停机→不良品剔除

【去哪学】
📁 anomalib: https://github.com/openvinotoolkit/anomalib
📁 PatchCore: https://github.com/amazon-science/patchcore-inspection
📁 awesome-industrial-anomaly-detection: https://github.com/M-3LAB/awesome-industrial-anomaly-detection
📁 SuperADD(CVPR'26): https://github.com/LukasRoom/SuperADD
📁 AD-Copilot: https://github.com/jam-cc/AD-Copilot
📺 B站搜索: "工业异常检测 PatchCore" "MVTec AD anomalib"

### 🎯 复刻项目指南

| 产线类型 | 推荐算法 | 部署方式 | 性能指标 |
|---------|---------|---------|---------|
| 高速产线(>100件/min) | EfficientAD | TensorRT FP16 + Jetson | <10ms推理 |
| 精密检测(半导体/PCB) | PatchCore | OpenVINO + x86 | 99.6% AUROC |
| 多品类混合产线 | FastFlow | ONNX Runtime | 单模型多类 |
| 新产品快速上线 | SuperADD(免训练) | DINOv3 + GPU | 零样本 |
| 复杂场景替代人工 | AD-Copilot | MLLM + GPU | 超人类准确率 |


---

## 十五、3D 视觉与新型场景表示

### 15.1 为什么机器人行业需要 3DGS/NeRF？

传统 3D 视觉依赖稀疏点云或深度图，3D Gaussian Splatting (3DGS) 和 NeRF 带来了革命性变化：
- **高保真场景重建**：从稀疏 RGB 图像生成照片级 3D 场景
- **语义+几何统一**：将 CLIP 语义、抓取 affordance 嵌入 3D 表示
- **语言可查询场景**：自然语言查询 → 3D 区域 → 机器人操作
- **碰撞网格生成**：直接输出 MoveIt 可用碰撞模型

### 15.2 最热门 3DGS + 机器人项目

| 项目 | Stars | 核心能力 | 工业应用 | 链接 |
|------|-------|----------|----------|------|
| **Splat-MOVER** | — | 语义+抓取 affordance 3DGS | 开放词汇操作 | [GitHub](https://github.com/StanfordMSL/Splat-MOVER) |
| **3DGS-Digital-Twin** | — | 3DGS→Unity 数字孪生 + ROS2 | 零样本 Pick&Place | [GitHub](https://github.com/535A59/3DGS-Digital-Twin) |
| **GraspSplats** | — | 3D Feature Splatting + 抓取 | 文本查询→语义分割→抓取 | [GitHub](https://github.com/jimazeyu/GraspSplats) |

### 15.3 3D 视觉技术栈

```
RGB 图像 (手机多视角拍摄) → COLMAP/InstantSplat → 3DGS 场景
              ↓                              ↓
        SAM2 语义分割                CLIP/VLM 特征嵌入
              ↓                              ↓
        3D 语义高斯                 语言可查询 3D 场景
              ↓                              ↓
        碰撞网格 (MoveIt)           抓取 affordance
              ↓                              ↓
        机器人运动规划              抓取位姿生成
```

---


---

### 📋 知识清单：3DGS/NeRF 在机器人中的应用

```
☐ NeRF原理: 5D函数(x,y,z,θ,φ)→(RGB,σ)→体渲染→新视角合成
☐ NeRFStudio: 统一框架→训练→可视化→多种NeRF变体
☐ Instant-NGP: 哈希编码→加速1000倍→秒级训练
☐ 3DGS原理: 3D高斯点→投影到2D→α混合→可微光栅化→实时渲染>30FPS
☐ 3DGS训练: COLMAP稀疏重建→初始化高斯→迭代优化→压缩/剪枝
☐ COLMAP: SfM(Structure from Motion)→相机位姿+稀疏点云→3DGS前置步骤
☐ Splat-MOVER: 3DGS+CLIP语义+抓取affordance→开放词汇操作
☐ GraspSplats: 3D Feature Splatting→文本查询→语义分割→抓取生成
☐ 3DGS-Digital-Twin: 3DGS→Unity→ROS2→零样本Pick&Place
☐ 语义嵌入: CLIP/SAM特征→蒸馏到3D高斯→语言可查询场景
☐ 碰撞网格生成: 3DGS→密度筛选→Marching Cubes→MoveIt2可用碰撞模型

【去哪学】
📖 NeRFStudio: https://docs.nerf.studio/
📖 3DGS论文+代码: https://github.com/graphdeco-inria/gaussian-splatting
📁 Splat-MOVER: https://github.com/StanfordMSL/Splat-MOVER
📁 GraspSplats: https://github.com/jimazeyu/GraspSplats
📁 3DGS-Digital-Twin: https://github.com/535A59/3DGS-Digital-Twin
📺 B站搜索: "3D Gaussian Splatting 原理" "NeRF 机器人"

### 🎯 在机器人项目中的应用

3DGS让机器人能从几张RGB照片中"理解"整个场景：直接生成Where(碰撞模型)+What(语义标签)+How(抓取位姿)，实现零样本操作。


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


---

## 二十二、MLOps for Robotics

### 22.1 为什么机器人行业需要 MLOps？

机器人 AI 策略 (VLA/IL/RL) 需要持续迭代：采集新数据 → 重新训练 → 仿真验证 → 分阶段推送 → 监控性能漂移。没有 MLOps，规模化部署不可行。

### 22.2 核心技术栈

| 环节 | 工具/项目 | 说明 |
|------|----------|------|
| **实验跟踪** | MLflow, Weights & Biases, Neptune.ai | 记录训练超参+结果 |
| **模型注册** | MLflow Model Registry, HuggingFace Hub | 版本化模型管理 |
| **数据版本** | DVC (Data Version Control), LakeFS | 数据集+标注版本控制 |
| **CI/CD** | GitHub Actions, GitLab CI, Jenkins | 自动化测试+部署 |
| **GitOps 部署** | FluxCD, Rancher Fleet | 边缘 K8s 集群声明式部署 |
| **边缘推理** | TensorRT, ONNX, OpenVINO | 模型优化+推理 |
| **监控告警** | Prometheus + Grafana, Azure Monitor | 性能漂移检测 |
| **参考架构** | microsoft/physical-ai-toolchain | Azure 物理 AI 工具链 |

### 22.3 典型 MLOps 流水线
![MLOps流水线](diagrams/08-mlops.png)


```
数据采集 (ROS2 Bag/MCAP/OXE)
  → DVC 版本管理 → MLflow 实验跟踪
  → Isaac Lab 仿真训练 → SIL/HIL 验证 (软件/硬件在环)
  → 模型打包 (ONNX/TensorRT) → Docker 镜像
  → FluxCD GitOps 推送 → 边缘 K8s 集群
  → 金丝雀部署 (1-2 台机器人验证) → 全量推送
  → Prometheus 实时监控 → 性能漂移告警 → 触发重训练
```

---


## 二十三、数字孪生平台

### 23.1 为什么需要数字孪生？

数字孪生让企业在虚拟环境中设计、测试和优化整个工厂的机器人系统，大幅降低硬件试错成本和停机风险。

### 23.2 最热门平台

| 平台 | Stars | 核心能力 | 链接 |
|------|-------|----------|------|
| **Isaac Sim** | **3,400** | NVIDIA Omniverse，物理级仿真 + 合成数据 + Sensor RTX | [GitHub](https://github.com/isaac-sim/IsaacSim) |
| **Unity Robotics Hub** | **2,500** | URDF 导入、ROS/ROS2 桥接、多平台部署 | [GitHub](https://github.com/Unity-Technologies/Unity-Robotics-Hub) |
| **robot-simulators 大全** | — | 含 Isaac Sim、Unity、Webots、CoppeliaSim 等 | [GitHub](https://github.com/knmcguire/best-of-robot-simulators) |

### 23.3 Isaac Sim 工业数字孪生能力

```
NVIDIA Omniverse (USD 场景)
  ovrtx (RTX 渲染) → 照片级传感器仿真
  ovphysx (PhysX 物理) → 刚体/柔体/流体
  ovstorage (数据管线) → 合成数据自动化生成
  Mega Blueprint → 工厂级多机器人协同仿真
         ↓
    Sensor RTX → LiDAR/Radar/Camera 传感器数据流
         ↓
    Isaac Lab v3.0 → 强化学习训练 → Sim-to-Real 部署
```

### 23.4 工业应用案例

- **Amazon**：零触摸制造 + Isaac Sim 数字孪生
- **BMW**：MoveIt Pro + 数字孪生产线验证（已投产）
- **Universal Robots**：Isaac + Jetson 加速协作机器人 AI 开发

---


---

### 📋 知识清单：机器人 AI 工程化必学

#### MLOps 流水线
```
☐ 实验跟踪(MLflow): 记录超参/指标/模型→对比实验→选择最优
☐ 模型注册(MLflow Registry): 版本管理→Staging/Production阶段→回滚
☐ 数据版本(DVC): 数据集+标注→Git-like版本控制→S3/本地存储
☐ CI/CD(GitHub Actions): 代码推送→自动测试→自动构建Docker→自动部署
☐ GitOps(FluxCD): 声明式部署→Git仓库=期望状态→自动同步到K8s集群
☐ 边缘推理(TensorRT/ONNX/OpenVINO): 模型优化→导出→量化→边缘部署
☐ 监控(Prometheus+Grafana): 推理延迟/CPU/GPU/内存→仪表盘→告警规则
☐ 金丝雀部署: 先推1-2台机器人→验证24小时→全量推送→自动回滚

【去哪学】
📖 MLflow: https://mlflow.org/
📖 DVC: https://dvc.org/
📁 microsoft/physical-ai-toolchain: https://github.com/microsoft/physical-ai-toolchain
```

#### 数字孪生
```
☐ Isaac Sim基础: NVIDIA Omniverse平台→USD场景→物理仿真→RTX渲染
☐ Isaac Sim机器人: URDF导入→配置物理参数→传感器仿真(RGB-D/LiDAR)
☐ Isaac Sim合成数据: Sensor RTX→照片级合成图像→自动标注→训练数据集
☐ Isaac Lab v3.0: 16+机器人→30+环境→PPO/SAC训练→100K FPS并行
☐ Sim-to-Real: 域随机化(光照/纹理/位置)→教师策略→学生蒸馏→真实部署
☐ Unity Robotics: URDF→Unity→ROS2桥接→多平台部署
☐ Mega Blueprint: 工厂级多机器人协同仿真→产线布局验证→碰撞/效率分析

【去哪学】
📖 Isaac Sim文档: https://docs.isaacsim.omniverse.nvidia.com/
📖 Isaac Lab: https://github.com/isaac-sim/IsaacLab
📁 Unity Robotics: https://github.com/Unity-Technologies/Unity-Robotics-Hub
📺 B站搜索: "NVIDIA Isaac Sim 教程" "数字孪生 机器人"

### 🎯 复刻项目指南

| 场景 | 关键技术 | 工具链 |
|------|---------|--------|
| 机器人策略持续迭代 | MLOps全流水线 | MLflow+DVC+GitHub Actions+FluxCD |
| 新产线验证(无实物) | 数字孪生 | Isaac Sim→合成数据→策略训练→Sim-to-Real |
| 工厂级多机器人 | 数字孪生+Mega Blueprint | Omniverse→布局优化→碰撞验证 |
| 模型持续更新 | MLOps金丝雀部署 | 新模型→1台验证→监控24h→全量推送 |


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


---

## 二十六、工业应用场景全景

### 26.1 场景技术矩阵

| 应用场景 | 核心技术栈 | 代表性项目 | 技术难度 |
|----------|-----------|-----------|----------|
| **焊接** | CAD 焊缝提取 + 路径规划 + 多臂协作 | hold_and_weld | ⭐⭐⭐⭐⭐ |
| **散乱拣选** | 6D 姿态 + 抓取检测 + 碰撞避免 | AMROPick, AnyGrasp | ⭐⭐⭐⭐⭐ |
| **传送带分拣** | YOLO + 传送带同步 + 手眼标定 | ros2-ur3e-vision-sorting | ⭐⭐⭐⭐ |
| **装配** | 力控 + MTC + 接触式操作 | Isaac Manipulation (Gear Assembly) | ⭐⭐⭐⭐⭐ |
| **AOI 检测** | 相机触发 + 缺陷检测 + PLC 联动 | open-aoi, STAI | ⭐⭐⭐⭐ |
| **人机协作** | 安全区 + 人体检测 + 动态避障 | Human-Robot-Collaboration | ⭐⭐⭐⭐ |
| **码垛/拆垛** | 笛卡尔路径 + 真空吸盘 + 托盘规划 | PILZ + MTC | ⭐⭐⭐ |
| **打磨/抛光** | 力控 + 轨迹跟踪 + 在线校正 | CRISP Controllers | ⭐⭐⭐⭐ |
| **AGV+机械臂** | Nav2 + MoveIt2 + Open-RMF | NEXUS | ⭐⭐⭐⭐⭐ |
| **自然语言操作** | LLM/VLA + 行为树 + 视觉 | nlp-pnp-robotic-arm | ⭐⭐⭐⭐⭐ |

### 26.2 工业案例详解

#### 案例 1：BMW MoveIt Pro 产线 (参考)

- **背景**：BMW 将 MoveIt Pro (PickNik 商用版) 部署到实际产线
- **技术**：MoveIt Pro + 深度相机 + 力控 + PLC 集成
- **关键指标**：成功替代多个手工工位，实现 24/7 无人运行
- **学习价值**：证明开源方案可达工业级可靠性

#### 案例 2：Universal Robots + NVIDIA Isaac

- **背景**：UR 与 NVIDIA 合作，用 Isaac ROS 加速协作机器人 AI 开发
- **技术**：FoundationPose + cuMotion + Isaac Sim 数字孪生
- **关键创新**：零样本抓取新零件，无需重新训练

#### 案例 3：钢铁厂 ROS 2 集成 (iFactory)

- **背景**：传统钢铁厂用 ROS 2 改造产线自动化和质量检测
- **技术**：ROS2 + OPC UA + Siemens PLC + 工业相机
- **架构文档**：https://ifactoryapp.com/blog/ros-2-architecture-for-industrial-automation

---


## 二十七、工业机器人视觉全技术栈汇总

**14 层全栈架构（自顶向下）：**
![全技术栈14层架构](diagrams/05-full-stack.png)


```
AI大模型(VLA/VLM/LLM) ──语义指令──→ 机器人学习(IL/RL) ──策略输出──→ 数据集(OXE/DROID)
                                                   ↓
2D/3D感知(YOLO/SAM/FoundationPose) ←── 传感器数据 ←── 仿真环境(Isaac Sim/Gazebo)
        ↓ 检测/位姿
异常检测(PatchCore/SuperADD)    抓取规划(AnyGrasp/GPD)
        ↓ OK/NG                        ↓ 抓取位姿
运动规划(MoveIt2/cuMotion/MTC) ←── 碰撞场景 ←── 3DGS场景重建
        ↓ 关节轨迹
控制执行(ros2_control) ──→ 工业通信(EtherNet/IP, OPC UA) ──→ PLC/机器人硬件
        ↓
导航协同(SLAM/Nav2/Open-RMF)    可视化(Foxglove/Rerun)    录播(MCAP/rosbag2)
        ↓
MLOps(MLflow/DVC/GitOps) ──→ 数字孪生(Isaac Sim/Omniverse) ──→ Docker/K8s部署
```

| 层级 | 技术栈 | 核心项目(⭐) | 在机器人中的作用 |
|------|--------|------------|----------------|
| **AI 大模型** | VLA/VLM/LLM | Hy-VLA, ACoT-VLA(CVPR'26), StarVLA(2.8K), Qwen-VLA | 自然语言→动作端到端 |
| **机器人学习** | IL/RL | LeRobot(25K), Diffusion Policy(3.9K), Isaac Lab(7.3K) | 示教学习+试错优化策略 |
| **数据** | 训练数据集 | OXE(1M+轨迹), LIBERO(1.8K), DROID(76K) | 预训练+基准评估 |
| **2D/3D 感知** | 检测/分割/姿态 | YOLOv12, SAM2, FoundationPose, FoundationStereo v2 | 物体在哪、朝向如何 |
| **异常检测** | 工业质检 | PatchCore(99.6%), SuperADD(CVPR'26), Anomalib | 产品质量OK/NG判断 |
| **抓取规划** | 抓取检测 | AnyGrasp, Contact-GraspNet, Splat-MOVER | 从哪抓、怎么抓 |
| **运动规划** | 轨迹生成 | MoveIt2, cuMotion, MTC, CRISP Controllers | 怎么运动过去 |
| **控制执行** | 硬件控制 | ros2_control, JointTrajectoryController | 精确执行运动 |
| **工业通信** | PLC桥接 | EtherNet/IP, OPC UA, Modbus, Snap7, NEXUS | 产线设备互通 |
| **导航协同** | SLAM+Nav2 | slam_toolbox(2.4K), Nav2, Open-RMF, cuVSLAM | 自主移动+多机调度 |
| **数据中间件** | DDS/Zenoh/MCAP | Zenoh(451⭐,Tier1), Cyclone DDS, rosbag2(403⭐) | 高性能通信+录播 |
| **可视化** | 调试监控 | Foxglove(ROS原生), Rerun(代码优先), RViz2 | 看数据、调bug |
| **MLOps** | 模型工程化 | MLflow, DVC, GitOps(FluxCD), 边缘K8s | 持续训练→部署→监控 |
| **数字孪生** | 虚拟验证 | Isaac Sim 4.4(3.4K), Unity Robotics(2.5K), Mega Blueprint | 仿真验证→真实部署 |
| **安全合规** | 工业安全 | SROS2, IEC 62443, ISO 10218/13849, 安全PLC | 加密+功能安全 |
| **部署** | 容器化+加速 | Docker, TensorRT, NITROS, PREEMPT_RT | 生产环境运行 |



---

## 二十八、推荐学习路径
![12周学习路线图](diagrams/09-learning-path.png)


### 28.1 六阶段学习路径（6 个月）

```
第1个月: ROS2 + URDF + MoveIt2 + Gazebo          ← 基础必会
  目标: 能用代码控制仿真机械臂完成简单运动
  项目: UR5 + MoveIt2 仿真 Pick&Place
  资源: JdeRobot IndustrialRobots + ROS2 官方教程

第2个月: YOLOv11 + yolo_ros + 相机标定             ← 视觉入门
  目标: 检测物体 → 3D 坐标 → 机器人抓取点
  项目: YOLO ROS2 实时目标检测 + 3D 框投影
  资源: yolo_ros + OpenCV 相机标定教程

第3个月: 手眼标定 + 3D 点云 + FoundationPose       ← 3D 核心
  目标: 相机→机器人坐标变换 + 6D 姿态估计
  项目: eye-in-hand 标定 + FoundationPose 位姿估计
  资源: handeye_calibration_ros2 + FoundationPoseROS2

第4个月: AnyGrasp + MTC + 完整抓取链路             ← 抓取实战
  目标: 视觉→抓取→放置完整流水线
  项目: AnyGrasp + MoveIt2 MTC Pick&Place
  资源: anygrasp_ros + UR3 Pick&Place

第5个月: BehaviorTree + LLM/VLA + Isaac Lab       ← 前沿进阶
  目标: 行为树编排 + LLM 任务分解 + IL/RL 训练
  项目: Ollama 自然语言抓取 + LeRobot 模仿学习
  资源: starVLA + LeRobot + nlp-pnp-robotic-arm

第6个月: PLC 集成 + Docker + 真机部署              ← 工业落地
  目标: 完整工业视觉检测+机器人系统量产部署
  项目: YOLO 检测 → PLC 联动 → 机器人分拣(真机)
  资源: NEXUS + _controller_ + STAI
```

### 28.2 推荐的工业项目上手路线（由浅入深）

| 序号 | 阶段 | 项目 | Stars/GitHub | 技能收获 |
|------|------|------|-------------|----------|
| 1 | 🌱 入门 | [JdeRobot/IndustrialRobots](https://github.com/JdeRobot/IndustrialRobots) | — | UR5 Pick&Place 仿真，Humble |
| 2 | 🌿 基础 | [bcr_arm](https://github.com/blackcoffeerobotics/bcr_arm) | NEW | 7-DOF 仿真 + MoveIt2 + 多仿真器 |
| 3 | 👁️ 视觉 | [mgonzs13/yolo_ros](https://github.com/mgonzs13/yolo_ros) | ⭐1056 | ROS2 YOLO 全能力集成 |
| 4 | 📐 3D | [ammar-n-abbas/FoundationPoseROS2](https://github.com/ammar-n-abbas/FoundationPoseROS2) | ⭐283 | SAM2 + 6D 姿态 + 跟踪 |
| 5 | ✋ 抓取 | [CollaborativeRoboticsLab/anygrasp_ros](https://github.com/CollaborativeRoboticsLab/anygrasp_ros) | — | 6-DOF 工业抓取检测 |
| 6 | 🏭 产线 | [osrf/nexus](https://github.com/osrf/nexus) | — | 多工位行为树编排 |
| 7 | 🔧 焊接 | [silanus23/hold_and_weld](https://github.com/silanus23/hold_and_weld) | — | 双臂 CAD 焊缝提取焊接 |
| 8 | 🏗️ 生产级 | [MoveIt Pro](https://picknik.ai) | 商用 | BMW 产线级部署参考 |

---


## 二十九、关键学习资源大全

### 29.1 官方文档

| 资源 | 链接 | 说明 |
|------|------|------|
| ROS2 官方文档 (Humble) | https://docs.ros.org/en/humble/ | LTS 至 2027，最广泛使用 |
| ROS2 官方文档 (Jazzy) | https://docs.ros.org/en/jazzy/ | LTS 至 2029，推荐新项目 |
| MoveIt 2 文档 | https://moveit.picknik.ai/ | MoveIt2 完整教程+API |
| ros2_control 文档 | https://control.ros.org/ | 控制框架+硬件接口 |
| NVIDIA Isaac ROS Manipulation | https://nvidia-isaac-ros.github.io/reference_workflows/isaac_for_manipulation/ | GPU 加速全栈操作 |
| ROS-Industrial 官网 | https://rosindustrial.org/ | 工业 ROS 资源+案例 |
| Navigation2 文档 | https://docs.nav2.org/ | 导航栈完整文档 |
| BehaviorTree.CPP | https://www.behaviortree.dev/ | 行为树框架文档 |

### 29.2 在线课程

| 资源 | 平台 | 说明 |
|------|------|------|
| **ROS 2 from Scratch** (14 模块) | Coursera | 零基础到 Gazebo 仿真，免费旁听 |
| **ROS 2 Foundations** | Coursera | 架构+DDS+QoS 深入 |
| **传智教育 ROS2+LLM 工业机械臂** | 传智 (yun.itheima.com) | 中文，DeepSeek/GPT + ROS2 Jazzy |
| **The Construct** | YouTube/自有平台 | 交互式 ROS 学习平台 |
| **Articulated Robotics** | YouTube | 通俗易懂的 ROS2 系列 |
| **RO47003 ROS2 Manual** | TU Delft | 大学课程级别教材 |

### 29.3 中文书籍（2025-2026 最新）

| 书籍 | 出版社 | 时间 | ISBN | 特点 |
|------|--------|------|------|------|
| **《ROS2 机器人开发技术基础》** | 化学工业出版社 | 2026.1 | 9787122483362 | 全面系统，含机械臂+视觉 |
| **《智能机器人》** | 机械工业出版社 | 2025.6 | 9787111777229 | 人文+技术双视角，MoveIt+UR实例 |
| **《ROS机器人编程与开发》** | 电子工业出版社 | 2025.7 | 9787121507120 | 项目导向，含 ROS2-Industrial |
| **《ROS 2 机器人开发与 Gazebo 仿真》** | 清华大学出版社 | 2025.9 | 9787302702535 | 899 分钟视频，7 种机器人 |

### 29.4 教程与中文文章

| 资源 | 链接 | 说明 |
|------|------|------|
| **ROS-Industrial 基础培训 (ROS2)** | https://industrial-training-master.readthedocs.io/en/humble/ | 工业 ROS2 培训 |
| **AutomaticAddison MoveIt2 Jazzy** | https://automaticaddison.com/configure-moveit-2-for-a-simulated-robot-arm-ros-2-jazzy/ | MoveIt2 配置教程 |
| **ROS2+MoveIt2 控制 ABB 全流程** | https://blog.csdn.net/2601_94871597/article/details/161089937 | CSDN 中文 |
| **ROS2/MoveIt 工业机械臂开发全攻略** | https://www.cnblogs.com/TS86/p/18888159 | 博客园中文 |
| **ROS2 MoveIt2 操控 6 轴臂** | https://theitzy.net/ros2-moveit2/ | 图文教程 |
| **ROS2 MoveIt2 环境搭建到实战** | https://zeeklog.com/ji-qi-ren-ros2-ji-jie-bi-kong-zhi-moveit2-cong-ru-men-dao-shi-zhan-7 | 中文实战 |
| **UR12e + ROS2 + MoveIt2 实战** | https://www.cnblogs.com/gssl/p/19099922 | 中文真机 |
| **ROS2 实战路线图 2025 (Python/Jazzy)** | https://github.com/mmabas77/ROS-2-Practical-Course-Roadmap-2025 | GitHub 10+ 阶段 |
| **卢布尔雅那大学 DIS 教程** | https://github.com/vicoslab/dis_tutorial1 | ROS2 Jazzy |
| **Yantrix Bin Picking 案例** | https://www.yantrixtechnologies.com/case-studies/vision-guided-bin-picking | 工业案例 |

### 29.5 学术论文与行业报告

| 资源 | 会议/组织 | 链接 |
|------|----------|------|
| **Hy-Embodied-0.5-VLA** (腾讯, 2026) | — | https://github.com/Tencent-Hunyuan/Hy-Embodied-0.5-VLA |
| **ACoT-VLA** (智元, CVPR 2026) | CVPR 2026 | https://github.com/AgibotTech/ACoT-VLA |
| **VITRA** (微软, ICRA 2026) | ICRA 2026 | https://github.com/microsoft/VITRA |
| **UniVLA** (BAAI, ICLR 2026) | ICLR 2026 | https://github.com/baaivision/UniVLA |
| **COMPASS** (NVIDIA, ICRA 2026) | ICRA 2026 | https://github.com/NVlabs/COMPASS |
| **ros2_fanuc_interface** (2025) | arXiv | https://arxiv.org/html/2506.14487v2 |
| **Pickalo: 低成本工业 Bin Picking** (2025) | arXiv | https://arxiv.org/html/2604.04690 |
| **Give-me-scissors** ICRA 2026 (双臂+VLM) | ICRA 2026 | https://github.com/XuejinLuo/Give-me-scissors-ICRA2026 |
| **ROS2 工业部署经验 (PDF)** | ROS-Industrial | https://rosindustrial.squarespace.com/s/Lessons-Learned-in-Deploying-ROS2-in-Industrial-Apps-Robinson-March-25-no-animation.pdf |
| **BMW + MoveIt Pro 案例** | PickNik | https://picknik.ai/case-study-automotive/ |
| **钢铁厂 ROS 2 集成案例** | iFactory | https://ifactoryapp.com/blog/ros-2-architecture-for-industrial-automation |
| **Intel Motion-Control ROS2 Gateway** | Intel | https://docs.openedgeplatform.intel.com/2026.0/edge-ai-suites/robotics-ai-suite/embodied/packages/mc_gateway.html |
| **NVIDIA Isaac GR00T N1.6** | NVIDIA | https://developer.nvidia.com/blog/building-generalist-humanoid-capabilities-with-nvidia-isaac-gr00t-n1-6/ |

### 29.6 VLA/IL/RL GitHub 资源合集

| 资源 | Stars | 链接 |
|------|-------|------|
| awesome-embodied-vla | ⭐3,252 | https://github.com/jonyzhang2023/awesome-embodied-vla-va-vln |
| awesome-industrial-anomaly-detection | — | https://github.com/M-3LAB/awesome-industrial-anomaly-detection |
| Awesome Machine Vision and AD | — | https://github.com/djene-mengistu/Awesome-Machine-Vision-and-Anomaly-Detection |
| awesome-ros2 | ⭐2,100 | https://github.com/fkromer/awesome-ros2 |
| awesome-weekly-robotics | — | https://github.com/msadowski/awesome-weekly-robotics |
| best-of-robot-simulators | — | https://github.com/knmcguire/best-of-robot-simulators |

---


## 三十、2025-2026 技术趋势总结

### 30.1 核心技术趋势

| 趋势 | 代表技术/项目 | 影响力 | 关键变化 |
|------|--------------|--------|----------|
| **VLA 流匹配统一** | Hy-VLA, ACoT-VLA, π0.5, GigaBrain-0 | 🔥🔥🔥🔥🔥 | 自回归→流匹配成为主流动作解码 |
| **零样本免训练检测** | SuperADD, VisualAD (CVPR 2026 多篇) | 🔥🔥🔥🔥🔥 | 一套参数跑所有产品线 |
| **Foundation Model 全栈** | FoundationPose + FoundationStereo v2 | 🔥🔥🔥🔥🔥 | 零样本泛化至新物体/场景 |
| **GPU 加速全栈** | Isaac ROS 4.4, cuMotion, NITROS | 🔥🔥🔥🔥🔥 | Isaac for Manipulation 完整工作流 |
| **VLA 世界模型** | GigaBrain-0, VITRA (人类视频预训练) | 🔥🔥🔥🔥 | 减少真实机器人数据依赖 |
| **LLM/VLM 驱动操作** | DeepSeek + Ollama + StarVLA | 🔥🔥🔥🔥 | 自然语言→机器人动作端到端 |
| **Sim-to-Real 蒸馏** | COMPASS (IL+残差RL+蒸馏), Isaac Lab v3.0 | 🔥🔥🔥🔥 | 跨机器人策略零样本迁移 |
| **边缘 AI 推理** | Jetson Thor/Orin + NITROS GPU 零拷贝 | 🔥🔥🔥🔥 | >120 FPS 姿态估计 |
| **AI 散乱拣选** | AI 系统占市场 27.6%，CAGR 16.3% | 🔥🔥🔥🔥 | OBB+SAM2+ICP 精度 <1mm |
| **Mamba/SSM 视觉** | MambaAlign (3D AD), Vision Mamba | 🔥🔥🔥 | 线性复杂度长程建模 |
| **数字孪生产线** | Isaac Sim 4.4 + Mega Blueprint + Omniverse | 🔥🔥🔥🔥 | 工厂级多机器人协同仿真 |
| **人形机器人** | GR00T N1.6 + UnifoLM-VLA + WholeBodyVLA | 🔥🔥🔥🔥 | 人形机器人元年 (2026) |
| **柔顺控制** | CRISP Controllers v2.3.1 (2026) | 🔥🔥🔥 | 阻抗/操作空间控制标准化 |
| **Zenoh 中间件** | ROS 2 Kilted Kaiju Tier 1 支持 | 🔥🔥🔥🔥 | 下一代跨云边端 RMW |
| **开源 3D 打印臂** | SO-100, G-Arm, AR4 ROS2 驱动 | 🔥🔥🔥 | DIY 机械臂 ROS2 化浪潮 |

### 30.2 行业关键数据

- **约 85% 的机械臂品牌已有 ROS 2 驱动**（来源：Open Robotics Discourse 2026）
- **AI 拣选系统**：2025 年占技术市场 27.6%，2026-2034 年 CAGR 16.3%
- **ROS 1 Noetic 已终止维护**（2025 年 5 月），所有新项目必须基于 ROS 2
- **BMW 已将 MoveIt Pro 投入产线**，从实验室迁移到量产
- **ROS 2 Jazzy** (Ubuntu 24.04, LTS 至 2029) 成为新项目推荐版本
- **VLA 模型训练数据从 K 级跨入万小时级**（Hy-VLA: 10000+小时, LingBot: 20000+小时）
- **2026 顶会爆炸**：CVPR/ICLR/ICRA/AAAI 2026 收录大量 VLA + 异常检测论文

### 30.3 推荐开发环境（2026 最新）

```
操作系统:   Ubuntu 24.04 LTS (推荐) 或 Ubuntu 22.04 LTS
ROS 2 版本: Jazzy Jalisco (24.04, LTS 至 2029) 或 Humble (22.04)
实时内核:   PREEMPT_RT (Linux 6.x RT)
仿真:       Gazebo Harmonic / Isaac Sim 4.4 / MuJoCo
视觉:       OpenCV 4.10 + Intel RealSense D435/D456 / ZED 2i
规划:       MoveIt 2 + cuMotion (GPU 加速) / PILZ Industrial Motion Planner
AI 编排:    BehaviorTree.CPP v4 + VLA (StarVLA/Hy-VLA/Qwen-VLA)
GPU:        NVIDIA Jetson Orin/Thor / RTX 4060+
加速:       TensorRT FP16 + NITROS (GPU 零拷贝管道)
部署:       Docker + docker-compose / K8s (边缘集群)
中间件:     Cyclone DDS (工业) / Zenoh (下一代，Tier 1)
录播:       rosbag2 + MCAP (默认格式)
安全:       SROS2 + DDS-Security + 安全 PLC 硬件回路
```

---

> **总结**：当前 ROS2 工业机械臂视觉领域已经从传统的「YOLO 检测 + MoveIt 规划」发展为 **AI 大模型驱动的全栈智能系统**。涵盖 **40+ 核心技术能力**：
>
> - **ROS2 基础**：节点/通信/TF2/URDF/MoveIt2/ros2_control/Docker
> - **VLA 大模型**：Hy-VLA、ACoT-VLA (CVPR'26)、StarVLA (2,841⭐)、GigaBrain-0、VITRA (ICRA'26)、UniVLA (ICLR'26)
> - **模仿学习与强化学习**：LeRobot (25,000⭐)、Diffusion Policy (3,969⭐)、Isaac Lab v3.0 (7,364⭐)、COMPASS (ICRA'26)
> - **数据集**：Open X-Embodiment (1M+轨迹)、LIBERO (1,830⭐)、DROID (76K)、RoboTwin 2.0
> - **机器视觉检测**：SuperADD (CVPR'26 免训练)、PatchCore (99.6%)、AD-Copilot (超人类)、UniADet (188⭐)
> - **3D 视觉**：FoundationPose (零样本 6D)、FoundationStereo v2、Splat-MOVER (3DGS+语义+抓取)
> - **SLAM/导航**：slam_toolbox (2,409⭐)、Nav2、cuVSLAM+Nvblox
> - **多机协同**：Open-RMF — 异构机器人竞标式调度
> - **可视化**：Foxglove (ROS 原生全栈)、Rerun (代码优先)
> - **嵌入式**：micro-ROS (Arduino + ESP32 + STM32)
> - **中间件**：Zenoh (451⭐) — Kilted Kaiju Tier 1 RMW
> - **MLOps**：MLflow + DVC + GitOps + 边缘 K8s
> - **数字孪生**：Isaac Sim 4.4 (3,400⭐)、Unity Robotics (2,500⭐)、Mega Blueprint
> - **工业安全**：SROS2 + IEC 62443 + ISO 10218/13849
> - **工业集成**：Anomalib、open-aoi、STAI、PLC/OPC UA 实时通信
> - **柔顺控制**：CRISP Controllers v2.3.1 (2026 NEW)
> - **开源硬件**：SO-100、G-Arm、AR4、DOFBOT SE（3D 打印臂 ROS2 化）
>
> 整个领域正从传统规则方法快速向 **流匹配 VLA + IL/RL + Foundation Model 零样本泛化 + GPU 加速全栈 + 3DGS 数字孪生 + 人形机器人** 方向演进。AI 拣选系统市场预计 2026-2034 年 CAGR 达 16.3%，是工业机器人视觉领域增长最快的方向。在机器人行业中，**掌握以上全技术栈已成为构建下一代智能工厂的必要条件**。

---


---

### 📋 总知识清单：从零到完整复刻项目（全部勾选）

```
  阶段 A：前置基础（1周）
  ┤
  ☐ Linux 终端：cd/ls/mkdir/nano/apt/source/.bashrc
  ☐ Python：变量/函数/类/import/list/dict/pip
  ☐ Git：clone/pull/add/commit/push
  ☐ 安装 Ubuntu 24.04 + ROS2 Jazzy
  ☐ talker/listener 验证安装
  ┤
  阶段 B：ROS2 核心通信（1周）
  ┤
  ☐ Topic：Publisher + Subscriber，std_msgs
  ☐ Service：.srv定义 → Server → Client
  ☐ Action：.action定义 → 反馈 → 取消
  ☐ Launch：Python Launch 一键启动多节点
  ☐ Parameter：declare/get/set 运行时改配置
  ☐ 自定义消息：.msg → colcon build
  ☐ Turtlesim 画五角星（检验通信掌握度）
  ┤
  阶段 C：开发工具链（3天）
  ┤
  ☐ Workspace 管理 + colcon build（--symlink-install）
  ☐ rosbag2 record/play/info/convert
  ☐ rqt_graph/rqt_plot/rqt_console 调试
  ☐ TF2 基础：static_transform_publisher, tf_echo
  ┤
  阶段 D：机器人建模与仿真（2周）
  ┤
  ☐ URDF：link(visual/collision/inertial) + joint(revolute)
  ☐ Xacro：宏定义、参数化、数学运算
  ☐ robot_state_publisher + RViz2 RobotModel
  ☐ Gazebo：加载模型、物理参数、传感器插件
  ☐ ros2_control：JointTrajectoryController YAML
  ☐ MoveIt2：Setup Assistant → SRDF → Planning Groups
  ☐ move_group Python API：关节运动 + 笛卡尔运动
  ┤
  阶段 E：视觉感知（2周）
  ┤
  ☐ OpenCV + cv_bridge：ROS2 Image ↔ OpenCV
  ☐ 相机内参标定：camera_calibration 包
  ☐ YOLO 自定义训练 + ONNX 导出 + ROS2 推理节点
  ☐ YOLO-OBB 定向框 + ByteTrack 跟踪
  ☐ 深度图 → 3D 坐标转换（相机坐标系）
  ☐ TensorRT FP16 部署（Jetson 推理加速）
  ┤
  阶段 F：3D 视觉（2周）
  ┤
  ☐ PCL 点云滤波/下采样/法向量/FPFH 特征
  ☐ FoundationPose：CAD → RGB-D → 6D 姿态（零样本）
  ☐ ICP 精细对齐：粗配准 + 精配准
  ☐ SAM2 分割 + 位姿流水线
  ┤
  阶段 G：手眼标定（1周）
  ┤
  ☐ ArUco 标记生成 + PnP 位姿解算
  ☐ AX=XB 原理：Tsai/Daniilidis 求解器
  ☐ easy_handeye2：eye-in-hand/eye-to-hand 标定
  ☐ 标定验证：重投影误差 < 2px
  ┤
  阶段 H：抓取与运动规划（2周）
  ┤
  ☐ AnyGrasp：RGB-D → 6-DOF 抓取位姿 + 碰撞检测
  ☐ MoveIt2 PlanningScene：碰撞对象管理
  ☐ MTC：Stage 流水线（接近→抓取→后退→放置→释放）
  ☐ PILZ：PTP/LIN/CIRC 工业运动模式
  ☐ cuMotion：GPU 加速规划
  ┤
  阶段 I：任务编排（1周）
  ┤
  ☐ BehaviorTree.CPP v4：Sequence/Fallback/Parallel/Decorator
  ☐ BT + ROS2 Action：行为树调用运动控制
  ☐ LLM 任务分解：Ollama → DeepSeek → JSON → ROS2 Action
  ┤
  阶段 J：PLC 集成（1周）
  ┤
  ☐ EtherNet/IP / OPC UA / Modbus / Snap7 选型
  ☐ PLC 触发拍照 + OK/NG 信号
  ┤
  阶段 K：模仿学习（可选，2周）
  ┤
  ☐ LeRobot：数据采集→训练→部署
  ☐ ACT / Diffusion Policy / Isaac Lab RL
  ┤
  阶段 L：生产部署（1周）
  ┤
  ☐ Docker：ROS2 镜像 + docker-compose
  ☐ PREEMPT_RT + DDS 调优 + TensorRT
  ☐ SROS2 安全 + IEC/ISO 合规
  ☐ MLOps：MLflow + DVC + GitOps
  ☐ 完整项目复刻（选定一个场景从头实现）
```

### 🗺️ 去哪学：一页速查

| 学什么 | 去哪（关键词/链接） |
|--------|-------------------|
| Linux基础 | B站搜 "Linux 基础入门" + TU Delft Linux Manual |
| Python基础 | B站搜 "Python 零基础入门"（看前5集即可） |
| ROS2安装+入门 | [ROS2官方文档](https://docs.ros.org/en/jazzy/) + B站搜 "ROS2 零基础 2026" |
| ROS2核心通信 | [ansonJJ/ros2-tutorial](https://github.com/ansonJJ/ros2-tutorial) + B站搜 "ROS2 话题通信" |
| URDF+Xacro建模 | [ROS2 URDF Tutorials](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/URDF/) |
| Gazebo仿真 | [Gazebo ROS2文档](https://gazebosim.org/docs/latest/ros_installation/) |
| MoveIt2 | [moveit.picknik.ai](https://moveit.picknik.ai/) + B站搜 "MoveIt2 机械臂" |
| YOLO训练+部署 | [ultralytics文档](https://docs.ultralytics.com/) + B站搜 "YOLOv11 训练" |
| 手眼标定 | [handeye_calibration_ros2](https://github.com/shengyangzhuang/handeye_calibration_ros2) |
| 6D姿态估计 | [FoundationPoseROS2](https://github.com/ammar-n-abbas/FoundationPoseROS2) |
| 工业异常检测 | [anomalib](https://github.com/openvinotoolkit/anomalib) + B站搜 "PatchCore 工业检测" |
| 行为树 | [BehaviorTree.CPP](https://www.behaviortree.dev/) |
| PLC通信 | [_controller_](https://github.com/Seyi-roboticist/_controller_) |
| LeRobot模仿学习 | [LeRobot](https://github.com/huggingface/lerobot) |
| Isaac Lab RL训练 | [IsaacLab](https://github.com/isaac-sim/IsaacLab) |
| VLA大模型 | [starVLA](https://github.com/starVLA/starVLA) + [awesome-embodied-vla](https://github.com/jonyzhang2023/awesome-embodied-vla) |
| Docker生产部署 | [Docker文档](https://docs.docker.com/) + B站搜 "ROS2 Docker" |
| 完整学习路线 | [ROS-2-Practical-Course-Roadmap-2025](https://github.com/mmabas77/ROS-2-Practical-Course-Roadmap-2025) |


---

## 三十一、实操项目：从零搭建 ROS2 仿真机械臂系统

> 🎯 目标：手把手完成 URDF 建模 → MoveIt2 配置 → Gazebo 仿真 → Python 运动控制
> ⏱️ 预计时间：4-6 小时（首次）
> 💻 环境：Ubuntu 22.04 + ROS2 Humble（或 Ubuntu 24.04 + ROS2 Jazzy）

### 31.1 项目总览与架构

```
  最终效果（仿真环境）
  RViz2 窗口              Gazebo 窗口
  机械臂模型             带物理的臂
  可拖拽末端             含重力/碰撞
  轨迹显示               传感器数据
  ↑                      ↑
  MoveIt2 + ros2_control
  ↑
  Python 控制脚本
  move_group.set_named_target
  move_group.go()
```

### 31.2 第一步：创建工作空间与包结构

```bash
# === 1. 创建工作空间 ===
mkdir -p ~/my_arm_ws/src
cd ~/my_arm_ws

# === 2. 创建三个核心包 ===
# 机械臂描述包 (URDF/Xacro)
ros2 pkg create --build-type ament_cmake my_arm_description \
  --dependencies urdf xacro robot_state_publisher joint_state_publisher_gui

# MoveIt2 配置包 (由 Setup Assistant 生成后手动创建)
ros2 pkg create --build-type ament_cmake my_arm_moveit_config

# Gazebo 仿真包
ros2 pkg create --build-type ament_cmake my_arm_gazebo \
  --dependencies gazebo_ros gazebo_ros2_control

# 控制包（Python）
ros2 pkg create --build-type ament_python my_arm_control \
  --dependencies rclpy moveit_commander geometry_msgs

# === 3. 安装必要依赖 ===
sudo apt install -y ros-humble-moveit \
  ros-humble-ros2-control \
  ros-humble-ros2-controllers \
  ros-humble-gazebo-ros2-control \
  ros-humble-joint-state-publisher-gui \
  ros-humble-xacro
```

### 31.3 第二步：编写 URDF 机械臂模型（核心细节）

创建文件 `my_arm_description/urdf/my_arm.urdf.xacro`：

```xml
<?xml version="1.0"?>
<robot xmlns:xacro="http://www.ros.org/wiki/xacro" name="my_6dof_arm">

  <!-- === 材料定义 === -->
  <material name="black">
    <color rgba="0.2 0.2 0.2 1.0"/>
  </material>
  <material name="blue">
    <color rgba="0.0 0.0 1.0 1.0"/>
  </material>
  <material name="red">
    <color rgba="1.0 0.0 0.0 1.0"/>
  </material>
  <material name="gray">
    <color rgba="0.6 0.6 0.6 1.0"/>
  </material>

  <!-- === 连杆宏：复用圆柱+颜色 === -->
  <xacro:macro name="cylinder_link" params="name length radius mass color">
    <link name="${name}">
      <visual>
        <geometry>
          <cylinder length="${length}" radius="${radius}"/>
        </geometry>
        <material name="${color}"/>
        <!-- 调整圆柱朝向（默认沿Z轴，需要旋转到沿X/Y） -->
        <origin xyz="0 0 ${length/2}" rpy="0 0 0"/>
      </visual>
      <collision>
        <geometry>
          <cylinder length="${length}" radius="${radius}"/>
        </geometry>
        <origin xyz="0 0 ${length/2}" rpy="0 0 0"/>
      </collision>
      <inertial>
        <mass value="${mass}"/>
        <!-- 圆柱体惯性矩阵：绕轴 I=m*r²/2, 绕直径 I=m*(3r²+L²)/12 -->
        <inertia
          ixx="${mass*(3*radius*radius+length*length)/12}"
          ixy="0.0" ixz="0.0"
          iyy="${mass*(3*radius*radius+length*length)/12}"
          iyz="0.0"
          izz="${mass*radius*radius/2}"/>
      </inertial>
    </link>
  </xacro:macro>

  <!-- === 基座 === -->
  <link name="base_link">
    <visual>
      <geometry><box size="0.15 0.15 0.05"/></geometry>
      <material name="gray"/>
    </visual>
    <collision>
      <geometry><box size="0.15 0.15 0.05"/></geometry>
    </collision>
    <inertial>
      <mass value="5.0"/>
      <inertia ixx="0.01" ixy="0.0" ixz="0.0"
               iyy="0.01" iyz="0.0" izz="0.01"/>
    </inertial>
  </link>

  <!-- 基座→第一个关节（固定） -->
  <joint name="base_to_world" type="fixed">
    <parent link="base_link"/>
    <child link="link_1"/>
    <origin xyz="0 0 0.05" rpy="0 0 0"/>
  </joint>

  <!-- === 6个旋转关节 + 6个连杆 === -->
  <!-- 关节1: 绕Z轴旋转（腰部回转） -->
  <xacro:cylinder_link name="link_1" length="0.15" radius="0.05" mass="1.0" color="blue"/>

  <joint name="joint_1" type="revolute">
    <parent link="base_link"/>
    <child link="link_1"/>
    <origin xyz="0 0 0.05" rpy="0 0 0"/>
    <axis xyz="0 0 1"/>
    <limit lower="-3.14" upper="3.14" effort="50" velocity="3.14"/>
    <dynamics damping="0.1" friction="0.1"/>
  </joint>

  <!-- 关节2: 绕Y轴旋转（大臂俯仰） -->
  <xacro:cylinder_link name="link_2" length="0.30" radius="0.04" mass="2.0" color="red"/>

  <joint name="joint_2" type="revolute">
    <parent link="link_1"/>
    <child link="link_2"/>
    <origin xyz="0 0 0.15" rpy="1.5708 0 0"/>  <!-- 绕X旋转90度，使圆柱平放 -->
    <axis xyz="0 1 0"/>
    <limit lower="-2.0" upper="2.0" effort="50" velocity="3.14"/>
  </joint>

  <!-- 关节3: 绕Y轴旋转（小臂俯仰） -->
  <xacro:cylinder_link name="link_3" length="0.25" radius="0.035" mass="1.5" color="blue"/>

  <joint name="joint_3" type="revolute">
    <parent link="link_2"/>
    <child link="link_3"/>
    <origin xyz="0 0 0.30" rpy="0 0 0"/>
    <axis xyz="0 1 0"/>
    <limit lower="-2.0" upper="2.0" effort="30" velocity="3.14"/>
  </joint>

  <!-- 关节4: 绕Z轴旋转（手腕回转） -->
  <xacro:cylinder_link name="link_4" length="0.12" radius="0.03" mass="0.8" color="red"/>

  <joint name="joint_4" type="revolute">
    <parent link="link_3"/>
    <child link="link_4"/>
    <origin xyz="0 0 0.25" rpy="1.5708 0 0"/>
    <axis xyz="0 0 1"/>
    <limit lower="-3.14" upper="3.14" effort="20" velocity="6.28"/>
  </joint>

  <!-- 关节5: 绕Y轴旋转（手腕俯仰） -->
  <xacro:cylinder_link name="link_5" length="0.10" radius="0.025" mass="0.5" color="blue"/>

  <joint name="joint_5" type="revolute">
    <parent link="link_4"/>
    <child link="link_5"/>
    <origin xyz="0 0 0.12" rpy="0 0 0"/>
    <axis xyz="0 1 0"/>
    <limit lower="-2.0" upper="2.0" effort="15" velocity="6.28"/>
  </joint>

  <!-- 关节6: 绕Z轴旋转（末端旋转） -->
  <xacro:cylinder_link name="link_6" length="0.08" radius="0.02" mass="0.3" color="red"/>

  <joint name="joint_6" type="revolute">
    <parent link="link_5"/>
    <child link="link_6"/>
    <origin xyz="0 0 0.10" rpy="1.5708 0 0"/>
    <axis xyz="0 0 1"/>
    <limit lower="-3.14" upper="3.14" effort="10" velocity="6.28"/>
  </joint>

  <!-- === 末端执行器（工具点） === -->
  <link name="tool0">
    <visual>
      <geometry><sphere radius="0.01"/></geometry>
      <material name="black"/>
    </visual>
  </link>

  <joint name="joint_tool" type="fixed">
    <parent link="link_6"/>
    <child link="tool0"/>
    <origin xyz="0 0 0.08" rpy="0 0 0"/>
  </joint>

  <!-- === ros2_control 仿真标签 === -->
  <xacro:macro name="gazebo_ros2_control" params="name">
    <gazebo>
      <plugin filename="libgazebo_ros2_control.so" name="gazebo_ros2_control">
        <robot_param>robot_description</robot_param>
      </plugin>
    </gazebo>
  </xacro:macro>
  <xacro:gazebo_ros2_control/>

</robot>
```

### 31.4 第三步：配置 ros2_control（硬件接口）

创建文件 `my_arm_description/config/my_arm_controllers.yaml`：

```yaml
controller_manager:
  ros__parameters:
    update_rate: 100  # Hz

    # 声明一个 JointTrajectoryController 控制器
    joint_trajectory_controller:
      type: joint_trajectory_controller/JointTrajectoryController

    # 声明 JointStateBroadcaster（必须，发布关节状态）
    joint_state_broadcaster:
      type: joint_state_broadcaster/JointStateBroadcaster

# 轨迹控制器参数
joint_trajectory_controller:
  ros__parameters:
    joints:
      - joint_1
      - joint_2
      - joint_3
      - joint_4
      - joint_5
      - joint_6
    command_interfaces:
      - position        # 位置控制接口
    state_interfaces:
      - position        # 反馈位置
      - velocity        # 反馈速度
    state_publish_rate: 50.0
    action_monitor_rate: 20.0
    allow_partial_joints_goal: false
    constraints:
      stopped_velocity_tolerance: 0.01
      goal_time: 0.0
```

### 31.5 第四步：启动文件（Launch）

创建文件 `my_arm_description/launch/display.launch.py`（RViz2 显示）：

```python
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    pkg_share = get_package_share_directory('my_arm_description')
    xacro_file = os.path.join(pkg_share, 'urdf', 'my_arm.urdf.xacro')

    # 处理 Xacro → URDF
    robot_description = ParameterValue(
        Command(['xacro ', xacro_file]), value_type=str
    )

    # 机器人状态发布器
    robot_state_pub = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description,
                     'use_sim_time': False}]
    )

    # 关节状态 GUI（拖动滑块控制关节角度）
    joint_state_pub_gui = Node(
        package='joint_state_publisher_gui',
        executable='joint_state_publisher_gui'
    )

    # RViz2
    rviz_config = os.path.join(pkg_share, 'rviz', 'display.rviz')
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': False}]
    )

    return LaunchDescription([
        robot_state_pub,
        joint_state_pub_gui,
        rviz,
    ])
```

### 31.6 第五步：编译与测试

```bash
# === 回到工作空间根目录 ===
cd ~/my_arm_ws

# === 安装 xacro 依赖 ===
sudo apt install ros-humble-xacro

# === 编译 ===
colcon build --symlink-install

# === 加载工作空间 ===
source install/setup.bash

# === 启动 RViz2 可视化（仅模型显示，无仿真） ===
ros2 launch my_arm_description display.launch.py

# 此时 RViz2 窗口中：
#   1. 设置 Fixed Frame 为 "base_link"
#   2. 添加 "RobotModel" 显示
#   3. 添加 "TF" 显示
#   4. joint_state_publisher_gui 窗口可拖动滑块控制 6 个关节
```

### 31.7 第六步：MoveIt2 配置

```bash
# === 启动 MoveIt Setup Assistant ===
ros2 launch moveit_setup_assistant setup_assistant.launch.py

# === 在 GUI 中操作： ===
# 1. "Load Files" → 选择 my_arm.urdf.xacro
# 2. "Self-Collisions" → "Generate Collision Matrix"
# 3. "Virtual Joints" → 添加 virtual_joint (base_link → world, fixed)
# 4. "Planning Groups" → 添加 "arm_group" (Kinematic Chain)
#    - Base Link: base_link
#    - Tip Link: tool0
#    - Solver: KDL Kinematics Plugin
# 5. "Robot Poses" → 添加几个预设位姿:
#    - "home": [0, 0, 0, 0, 0, 0]
#    - "forward": [0, -0.5, 0.5, 0, 0.5, 0]
# 6. "End Effectors" → 添加 "gripper" (Parent Link: link_6)
# 7. "ROS2 Controllers" → 添加 "joint_trajectory_controller" (FollowJointTrajectory)
# 8. "Configuration Files" → 保存到 ~/my_arm_ws/src/my_arm_moveit_config
```

### 31.8 第七步：Python 运动控制

创建文件 `my_arm_control/my_arm_control/move_to_pose.py`：

```python
#!/usr/bin/env python3
""" 控制机械臂运动到指定关节角度或末端位姿 """

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Pose
from moveit_commander import MoveGroupCommander, PlanningSceneInterface
import sys

class ArmController(Node):
    def __init__(self):
        super().__init__('arm_controller')
        self.arm = MoveGroupCommander('arm_group')
        self.scene = PlanningSceneInterface()

        # 设置运动参数
        self.arm.set_max_velocity_scaling_factor(0.5)   # 最大速度 50%
        self.arm.set_max_acceleration_scaling_factor(0.3) # 最大加速度 30%
        self.arm.set_planning_time(5.0)                  # 规划超时 5s
        self.arm.set_num_planning_attempts(10)           # 重试 10 次

        self.get_logger().info('机械臂控制器已就绪！')

    def move_to_named(self, target_name: str):
        """移动到预设位姿(如home/forward)"""
        self.get_logger().info(f'移动到预设位姿: {target_name}')
        self.arm.set_named_target(target_name)
        success = self.arm.go(wait=True)
        self.arm.stop()
        if success:
            self.get_logger().info(f'✅ 成功到达: {target_name}')
        else:
            self.get_logger().error(f'❌ 运动失败: {target_name}')
        return success

    def move_to_joints(self, joint_values: list):
        """移动到指定关节角度（弧度）"""
        self.get_logger().info(f'关节目标: {[f"{v:.2f}" for v in joint_values]}')
        self.arm.set_joint_value_target(joint_values)
        success = self.arm.go(wait=True)
        self.arm.stop()
        if success:
            current = self.arm.get_current_joint_values()
            self.get_logger().info(f'✅ 当前关节值: {[f"{v:.2f}" for v in current]}')
        return success

    def move_to_pose(self, x, y, z, roll=0.0, pitch=3.14, yaw=0.0):
        """移动到指定末端位姿 (x,y,z 米, roll/pitch/yaw 弧度)"""
        from geometry_msgs.msg import Quaternion
        import math

        target_pose = Pose()
        target_pose.position.x = x
        target_pose.position.y = y
        target_pose.position.z = z

        # 欧拉角 → 四元数
        cy = math.cos(yaw * 0.5)
        sy = math.sin(yaw * 0.5)
        cp = math.cos(pitch * 0.5)
        sp = math.sin(pitch * 0.5)
        cr = math.cos(roll * 0.5)
        sr = math.sin(roll * 0.5)

        target_pose.orientation.w = cr * cp * cy + sr * sp * sy
        target_pose.orientation.x = sr * cp * cy - cr * sp * sy
        target_pose.orientation.y = cr * sp * cy + sr * cp * sy
        target_pose.orientation.z = cr * cp * sy - sr * sp * cy

        self.get_logger().info(f'末端位姿目标: pos=({x},{y},{z})')
        self.arm.set_pose_target(target_pose)
        success = self.arm.go(wait=True)
        self.arm.stop()
        return success

    def get_current_state(self):
        """获取当前末端位姿和关节角度"""
        pose = self.arm.get_current_pose().pose
        joints = self.arm.get_current_joint_values()
        return pose, joints

def main():
    rclpy.init()
    controller = ArmController()

    # === 示例运动序列 ===
    # 1. 回原点
    controller.move_to_named('home')

    # 2. 关节运动
    controller.move_to_joints([0.5, -0.3, 0.2, 0.0, 0.5, 0.0])

    # 3. 笛卡尔运动（末端移动到前方 0.4m 处）
    controller.move_to_pose(x=0.4, y=0.0, z=0.3)

    # 4. 回原点
    controller.move_to_named('home')

    # 5. 打印最终状态
    pose, joints = controller.get_current_state()
    print(f"末端位姿: ({pose.position.x:.3f}, {pose.position.y:.3f}, {pose.position.z:.3f})")
    print(f"关节角度: {[f'{j:.3f}' for j in joints]}")

    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### 31.9 完整启动命令汇总

```bash
# ===== 仅模型可视化 =====
ros2 launch my_arm_description display.launch.py

# ===== MoveIt2 运动规划（无 Gazebo） =====
ros2 launch my_arm_moveit_config demo.launch.py

# ===== Gazebo 仿真 + MoveIt2 =====
ros2 launch my_arm_gazebo gazebo.launch.py
ros2 launch my_arm_moveit_config move_group.launch.py

# ===== 运行控制脚本 =====
ros2 run my_arm_control move_to_pose.py
```

---


## 三十二、实操项目：视觉引导抓取全流程

> 🎯 目标：完成从相机采集→YOLO检测→手眼标定→抓取位姿→机器人执行的完整链路
> ⏱️ 预计时间：1-2 天（含标定）
> 🔧 硬件：UR/仿真机械臂 + RealSense D435 + ArUco 标记板

### 32.1 完整系统数据流

```
相机 (RealSense D435)
  → RGB 图像 (/camera/color/image_raw)
  ↓
  YOLO 检测节点
  ↓
  检测结果 (/detections)
  class: "bolt"  (物体类别)
  bbox: [x,y,w,h,angle]  (OBB 定向框)
  center_2d: [u, v]  (像素中心)
  ↓
  结合深度图 → 3D 坐标 (相机坐标系)
  ↓
  手眼变换矩阵 (camera→base)  ← 预先标定
  ↓
  物体在基座坐标系下的位姿
  ↓
  抓取位姿生成 (AnyGrasp / 几何计算)
  ↓
  MoveIt2 运动规划 → JointTrajectoryController
  ↓
  夹爪闭合 → 提起 → 移动到放置点 → 释放
  → 深度图 (/camera/depth/image_rect_raw)
  → 用于 3D 坐标计算
```

### 32.2 第一步：启动相机驱动

```bash
# === 安装 RealSense ROS2 驱动 ===
sudo apt install ros-humble-realsense2-camera ros-humble-realsense2-camera-msgs

# === 启动相机（RGB + Depth + 点云全开） ===
ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true \
  enable_depth:=true \
  enable_infra:=false \
  depth_module.profile:=640x480x30 \
  rgb_camera.profile:=640x480x30 \
  align_depth.enable:=true \
  pointcloud.enable:=true

# === 验证：查看图像 ===
ros2 run rqt_image_view rqt_image_view /camera/color/image_raw
```

### 32.3 第二步：YOLO 检测节点（Python 实现）

```python
#!/usr/bin/env python3
""" YOLO 检测 ROS2 节点 — OBB 定向框检测 """

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from vision_msgs.msg import Detection2DArray, Detection2D, BoundingBox2D
from geometry_msgs.msg import Pose2D
from cv_bridge import CvBridge
from ultralytics import YOLO
import numpy as np

class YOLODetector(Node):
    def __init__(self):
        super().__init__('yolo_detector')

        # 加载模型（使用 OBB 模型获取旋转框）
        self.model = YOLO('yolov11n-obb.pt')  # 或自定义训练模型
        self.bridge = CvBridge()

        # 订阅 RGB 图像
        self.rgb_sub = self.create_subscription(
            Image, '/camera/color/image_raw', self.image_callback, 10)

        # 订阅相机内参（用于 2D→3D 投影）
        self.camera_info_sub = self.create_subscription(
            CameraInfo, '/camera/color/camera_info', self.camera_info_callback, 10)

        # 发布检测结果
        self.det_pub = self.create_publisher(
            Detection2DArray, '/detections', 10)

        # 发布标注图像
        self.annotated_pub = self.create_publisher(
            Image, '/detections/annotated', 10)

        self.camera_matrix = None  # 3x3 内参矩阵
        self.get_logger().info('YOLO 检测器已就绪！')

    def camera_info_callback(self, msg):
        self.camera_matrix = np.array(msg.k).reshape(3, 3)

    def image_callback(self, msg):
        # ROS2 Image → OpenCV
        cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')

        # YOLO 推理（OBB 模式）
        results = self.model(cv_image, conf=0.5, verbose=False)

        # 构建检测结果消息
        det_array = Detection2DArray()
        det_array.header = msg.header

        annotated = cv_image.copy()

        for result in results:
            if result.obb is None:
                continue

            # OBB 格式: [x1,y1,x2,y2,x3,y3,x4,y4, conf, class]
            obb_data = result.obb.data.cpu().numpy()

            for det in obb_data:
                x1,y1,x2,y2,x3,y3,x4,y4, conf, cls = det
                cls_name = self.model.names[int(cls)]

                # 计算中心点
                cx = (x1 + x2 + x3 + x4) / 4.0
                cy = (y1 + y2 + y3 + y4) / 4.0

                # 计算旋转角度（长边方向）
                dx = x2 - x1
                dy = y2 - y1
                angle = np.arctan2(dy, dx)

                # 2D 检测结果
                det2d = Detection2D()
                det2d.bbox = BoundingBox2D()
                det2d.bbox.center = Pose2D(x=cx, y=cy, theta=angle)
                det2d.bbox.size_x = np.sqrt(dx*dx + dy*dy)
                det2d.bbox.size_y = np.sqrt((x4-x1)*(x4-x1) + (y4-y1)*(y4-y1))

                # 存储类别和置信度（通过 results 字段）
                det2d.results = [
                    {'class': cls_name, 'confidence': float(conf),
                     'center_px': [float(cx), float(cy)],
                     'angle_rad': float(angle)}
                ]
                det_array.detections.append(det2d)

                # 绘制可视化
                pts = np.array([[x1,y1],[x2,y2],[x3,y3],[x4,y4]], np.int32)
                cv2.polylines(annotated, [pts], True, (0,255,0), 2)
                cv2.putText(annotated, f'{cls_name} {conf:.2f}',
                           (int(cx), int(cy-10)),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 1)

        self.det_pub.publish(det_array)
        self.annotated_pub.publish(self.bridge.cv2_to_imgmsg(annotated, 'bgr8'))
```

### 32.4 第三步：2D 检测→3D 坐标（结合深度图）

```python
#!/usr/bin/env python3
""" 2D 检测结果 → 3D 相机坐标系坐标 """

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray
from geometry_msgs.msg import PoseStamped
import numpy as np
import cv2
from cv_bridge import CvBridge

class DetectionTo3D(Node):
    def __init__(self):
        super().__init__('detection_to_3d')

        self.bridge = CvBridge()
        self.camera_matrix = None
        self.current_depth = None

        # 同步订阅 RGB 检测结果 + 深度图
        from message_filters import ApproximateTimeSynchronizer, Subscriber
        det_sub = Subscriber(self, Detection2DArray, '/detections')
        depth_sub = Subscriber(self, Image, '/camera/depth/image_rect_raw')

        self.sync = ApproximateTimeSynchronizer(
            [det_sub, depth_sub], queue_size=10, slop=0.1)
        self.sync.registerCallback(self.sync_callback)

        # 发布 3D 物体位姿
        self.pose3d_pub = self.create_publisher(
            PoseStamped, '/object_poses_3d', 10)

    def sync_callback(self, det_msg, depth_msg):
        if self.camera_matrix is None:
            return

        depth = self.bridge.imgmsg_to_cv2(depth_msg, 'passthrough')  # 16UC1 mm

        for det in det_msg.detections:
            cx = det.bbox.center.x
            cy = det.bbox.center.y

            # 取中心 5x5 区域深度中值（鲁棒）
            x1 = max(0, int(cx) - 2)
            x2 = min(depth.shape[1], int(cx) + 3)
            y1 = max(0, int(cy) - 2)
            y2 = min(depth.shape[0], int(cy) + 3)
            d = np.median(depth[y1:y2, x1:x2]) / 1000.0  # mm → m

            if d <= 0 or np.isnan(d):
                continue

            # 像素坐标 → 相机 3D 坐标
            fx, fy = self.camera_matrix[0,0], self.camera_matrix[1,1]
            cx_i, cy_i = self.camera_matrix[0,2], self.camera_matrix[1,2]
            Xc = (cx - cx_i) * d / fx
            Yc = (cy - cy_i) * d / fy
            Zc = d

            # 发布 3D 位姿（相机坐标系）
            pose3d = PoseStamped()
            pose3d.header = det_msg.header
            pose3d.header.frame_id = 'camera_color_optical_frame'
            pose3d.pose.position.x = Xc
            pose3d.pose.position.y = Yc
            pose3d.pose.position.z = Zc
            # 朝向保持默认（后续可叠加 OBB 角度）

            self.pose3d_pub.publish(pose3d)
```

### 32.5 第四步：手眼标定（eye-in-hand 完整流程）

```bash
# === 准备工作 ===
# 1. 打印 ArUco 标记板（推荐 100mm x 100mm）
# 2. 将标记板固定在工作台面上
# 3. 相机安装在机械臂末端（eye-in-hand）

# === 启动标定程序 ===
ros2 launch easy_handeye2 calibrate.launch.py \
  robot_base_frame:=base_link \
  robot_effector_frame:=tool0 \
  tracking_base_frame:=camera_color_optical_frame \
  tracking_marker_frame:=aruco_marker_0

# === 标定步骤（GUI 引导） ===
# 1. 机械臂移动到第 1 个位姿 → 确保 ArUco 在视野中央
# 2. 点击 "Take Sample" 记录一组数据
# 3. 移动机械臂到不同位姿（角度变化 >20°，覆盖工作空间）
# 4. 重复 15-20 次
# 5. 点击 "Compute" → 检查重投影误差 (< 2px 为优秀)
# 6. 点击 "Save" → 保存 camera_to_ee 变换矩阵

# === 标定结果验证 ===
# 将标定矩阵发布到 TF2 树中
# 然后在另一个终端检测物体，确认物体在 base_link 系下坐标稳定
```

**手眼标定原理详解（AX=XB）：**

```
机器人末端执行器运动学链:
  T_base_to_ee(i) = 正向运动学(关节角度_i)        ← 已知 A_i
  相机检测 ArUco 位姿:
  T_camera_to_marker(i) = PnP(标记角点)           ← 已知 B_i

闭环约束（标记固定在世界中）:
  A_i · X · B_i⁻¹ = C  (C 是世界到标记的未知变换)
  → A_i · X = C · B_i
  → A₂⁻¹A₁ · X = X · B₂B₁⁻¹                   (消去 C)
  → AX = XB   ← 经典手眼标定方程

求解 X = T_camera_to_ee（相机在末端坐标系下的变换）:
  - Tsai 方法: 将旋转和平移解耦，先解旋转再解平移
  - Daniilidis 方法: 对偶四元数同时求解旋转+平移
  - Park 方法: 李代数方法
```

### 32.6 第五步：坐标系变换链

```
物体在 camera 坐标系:  P_obj_cam    (由 2D→3D 计算)
      ↓ 乘以 X_inv = T_ee_to_camera
物体在 ee 末端坐标系:  P_obj_ee = X⁻¹ · P_obj_cam
      ↓ 乘以 T_base_to_ee = FK(q)
物体在 base 基座坐标系: P_obj_base = FK(q) · X⁻¹ · P_obj_cam
      ↓
送给 AnyGrasp/MoveIt2 进行抓取规划
```

### 32.7 第六步：完整抓取节点（整合全流程）

```python
#!/usr/bin/env python3
""" 完整视觉引导抓取节点 """

import rclpy
from rclpy.node import Node
from tf2_ros import TransformListener, Buffer
from geometry_msgs.msg import PoseStamped

class VisionGuidedGrasp(Node):
    def __init__(self):
        super().__init__('vision_guided_grasp')

        # TF2 监听器
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        # 订阅 3D 物体位姿（相机坐标系）
        self.obj_sub = self.create_subscription(
            PoseStamped, '/object_poses_3d', self.obj_callback, 10)

        # MoveIt2 接口
        from moveit_commander import MoveGroupCommander
        self.arm = MoveGroupCommander('arm_group')
        self.gripper = MoveGroupCommander('gripper_group')

    def obj_callback(self, pose_cam):
        """收到物体在相机坐标系下的 3D 位姿"""

        # 1. 变换到 base_link 坐标系
        try:
            # 等待 TF 变换可用
            transform = self.tf_buffer.lookup_transform(
                'base_link',                    # 目标坐标系
                pose_cam.header.frame_id,       # 源坐标系 (camera)
                rclpy.time.Time())              # 最新

            # 应用变换
            from tf2_geometry_msgs import do_transform_pose
            pose_base = do_transform_pose(pose_cam, transform)

        except Exception as e:
            self.get_logger().error(f'TF 变换失败: {e}')
            return

        # 2. 生成预抓取位姿（物体上方 10cm）
        pre_grasp = PoseStamped()
        pre_grasp.header.frame_id = 'base_link'
        pre_grasp.pose.position.x = pose_base.pose.position.x
        pre_grasp.pose.position.y = pose_base.pose.position.y
        pre_grasp.pose.position.z = pose_base.pose.position.z + 0.10
        pre_grasp.pose.orientation = pose_base.pose.orientation  # 保持朝向

        # 3. 抓取位姿
        grasp = PoseStamped()
        grasp.header.frame_id = 'base_link'
        grasp.pose = pose_base.pose

        # 4. 执行运动
        self.get_logger().info('→ 移动到预抓取位姿...')
        self.arm.set_pose_target(pre_grasp)
        self.arm.go(wait=True)
        self.arm.stop()

        self.get_logger().info('→ 直线下降到抓取位姿...')
        # 笛卡尔直线路径
        from moveit_commander import MoveGroupCommander
        waypoints = []
        waypoints.append(pre_grasp.pose)
        waypoints.append(grasp.pose)
        (plan, fraction) = self.arm.compute_cartesian_path(waypoints, 0.01, 0.0)
        if fraction > 0.9:  # 90% 路径可执行
            self.arm.execute(plan, wait=True)

        self.get_logger().info('→ 闭合夹爪...')
        self.gripper.set_named_target('close')
        self.gripper.go(wait=True)

        self.get_logger().info('→ 提起物体...')
        lift_pose = PoseStamped()
        lift_pose.header.frame_id = 'base_link'
        lift_pose.pose = pre_grasp.pose
        lift_pose.pose.position.z += 0.05
        self.arm.set_pose_target(lift_pose)
        self.arm.go(wait=True)
        self.arm.stop()

        self.get_logger().info('✅ 抓取完成！')

def main():
    rclpy.init()
    node = VisionGuidedGrasp()
    rclpy.spin(node)
    rclpy.shutdown()
```

---


## 三十三、实操项目：工业 AOI 检测系统搭建

> 🎯 目标：搭建完整的工业视觉检测系统（相机触发→缺陷检测→PLC 联动→机器人分拣）
> ⏱️ 预计时间：1-2 天
> 🔧 硬件：工业相机 + Siemens S7-1200 PLC + 传送带 + 光源

### 33.1 系统架构

```
  光电传感器触发
  传送带    →    PLC
                        EtherNet/IP / Snap7
  GigE/USB3       GPIO触发
  工业相机   ←→   Jetson Orin   →   光源
  Basler      图像采集         (ROS2+AI)     ← 频闪控制
                    Snap7: 发送 OK/NG 到 PLC
  机器人
```

### 33.2 第一步：PLC 通信节点

```python
#!/usr/bin/env python3
""" PLC 通信节点 — Snap7 协议（Siemens S7） """

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String
import snap7
from snap7.util import set_bool, get_bool

class PLCBridge(Node):
    def __init__(self):
        super().__init__('plc_bridge')

        # PLC 连接参数
        self.declare_parameter('plc_ip', '192.168.0.1')
        self.declare_parameter('rack', 0)
        self.declare_parameter('slot', 1)

        plc_ip = self.get_parameter('plc_ip').value
        rack = self.get_parameter('rack').value
        slot = self.get_parameter('slot').value

        # 连接 PLC
        self.plc = snap7.client.Client()
        try:
            self.plc.connect(plc_ip, rack, slot)
            self.get_logger().info(f'✅ PLC 已连接: {plc_ip}')
        except Exception as e:
            self.get_logger().error(f'❌ PLC 连接失败: {e}')
            self.plc = None

        # 订阅 AOI 检测结果
        self.aoi_sub = self.create_subscription(
            String, '/aoi/result', self.aoi_callback, 10)

        # 定时读取 PLC 状态
        self.timer = self.create_timer(0.1, self.read_plc_status)  # 10Hz

        # 发布 PLC 状态
        self.status_pub = self.create_publisher(String, '/plc/status', 10)
        self.trigger_pub = self.create_publisher(Bool, '/camera/trigger', 10)

    def read_plc_status(self):
        """读取 PLC DB 块状态"""
        if self.plc is None:
            return
        try:
            # 读取 DB1: 偏移0，12字节
            # Byte0: 系统状态 (0=停止, 1=运行, 2=故障)
            # Byte1: 触发信号 (1=拍照)
            # Byte2: 传送带速度 (0-255 映射到 0-10m/s)
            data = self.plc.db_read(1, 0, 12)
            status = data[0]
            trigger = data[1]
            speed = data[2] / 255.0 * 10.0  # m/s

            self.get_logger().debug(
                f'PLC状态: status={status}, trigger={trigger}, speed={speed:.1f}m/s',
                throttle_duration_sec=2.0)

            # 触发信号 → 相机拍照
            if trigger == 1:
                self.trigger_pub.publish(Bool(data=True))
                # 复位触发（写 DB1 Byte1 = 0）
                self.plc.db_write(1, 1, b'\x00')

            # 发布状态
            msg = String()
            msg.data = f'status:{status},speed:{speed:.1f}'
            self.status_pub.publish(msg)

        except Exception as e:
            self.get_logger().error(f'读取 PLC 失败: {e}')

    def aoi_callback(self, msg):
        """AOI 检测结果 → 写入 PLC"""
        if self.plc is None:
            return
        try:
            result = msg.data  # "OK" or "NG"

            # 写入 DB2: Byte0 = 0(OK) 或 1(NG)
            value = b'\x01' if result == 'NG' else b'\x00'
            self.plc.db_write(2, 0, value)
            self.get_logger().info(f'→ PLC 写入: {result}')

            # 可选：写入缺陷详细信息到 DB
            # defect_info = msg.data[:50].ljust(50).encode()
            # self.plc.db_write(2, 2, defect_info)

        except Exception as e:
            self.get_logger().error(f'写入 PLC 失败: {e}')

    def destroy_node(self):
        if self.plc:
            self.plc.disconnect()
        super().destroy_node()
```

### 33.3 第二步：AOI 检测节点

```python
#!/usr/bin/env python3
""" AOI 异常检测节点 — 使用 PatchCore/Anomalib """

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Bool, String
from cv_bridge import CvBridge
import numpy as np
import cv2

# 使用 anomalib 进行异常检测
from anomalib.models import Patchcore
from anomalib.data.utils import read_image
import torch

class AOIDetector(Node):
    def __init__(self):
        super().__init__('aoi_detector')

        self.bridge = CvBridge()

        # 加载预训练模型
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = Patchcore(
            backbone='wide_resnet50_2',
            layers=['layer2', 'layer3'],
            coreset_sampling_ratio=0.1,
        )
        # 加载已训练好的权重
        checkpoint = torch.load('patchcore_mvtec.ckpt', map_location=self.device)
        self.model.load_state_dict(checkpoint)
        self.model.to(self.device)
        self.model.eval()

        # 触发拍照订阅
        self.trigger_sub = self.create_subscription(
            Bool, '/camera/trigger', self.trigger_callback, 10)

        # 图像订阅（软件触发模式）
        self.image_sub = self.create_subscription(
            Image, '/camera/image_raw', self.image_callback, 10)

        # 发布检测结果
        self.result_pub = self.create_publisher(String, '/aoi/result', 10)
        self.score_pub = self.create_publisher(Image, '/aoi/anomaly_map', 10)

        self.waiting_for_image = False
        self.get_logger().info('AOI 检测器已就绪！')

    def trigger_callback(self, msg):
        if msg.data:
            self.waiting_for_image = True
            self.get_logger().info('收到触发信号，等待图像...')

    def image_callback(self, msg):
        if not self.waiting_for_image:
            return

        # 图像预处理
        img = self.bridge.imgmsg_to_cv2(msg, 'rgb8')
        img_resized = cv2.resize(img, (256, 256))

        # 归一化
        img_tensor = torch.from_numpy(img_resized).permute(2,0,1).float() / 255.0
        img_tensor = img_tensor.unsqueeze(0).to(self.device)

        # 推理
        with torch.no_grad():
            output = self.model(img_tensor)

        # 获取异常分数和热力图
        anomaly_score = output['pred_score'].item()
        anomaly_map = output['anomaly_map'].squeeze().cpu().numpy()

        # 判断 OK/NG（阈值 0.5 可调）
        threshold = 0.5
        is_ng = anomaly_score > threshold

        # 发布结果
        result_msg = String()
        result_msg.data = 'NG' if is_ng else 'OK'
        result_msg.data += f'|score:{anomaly_score:.4f}'
        self.result_pub.publish(result_msg)

        # 发布热力图
        anomaly_heatmap = (anomaly_map * 255).astype(np.uint8)
        anomaly_heatmap_color = cv2.applyColorMap(anomaly_heatmap, cv2.COLORMAP_JET)
        self.score_pub.publish(
            self.bridge.cv2_to_imgmsg(anomaly_heatmap_color, 'bgr8'))

        self.get_logger().info(
            f'检测结果: {"❌ NG" if is_ng else "✅ OK"} (score={anomaly_score:.4f})')

        self.waiting_for_image = False  # 等待下次触发
```

---


## 三十四、实操项目：LeRobot 模仿学习全流程

> 🎯 目标：用 LeRobot 完成数据采集→训练→部署的完整模仿学习流程
> ⏱️ 预计时间：半天（数据采集 1h + 训练 2h + 部署 30min）
> 🔧 硬件：带 ROS2 驱动的机械臂 + 相机 + SpaceMouse（或 VR 手柄）

### 34.1 安装 LeRobot

```bash
# === 安装 ===
pip install lerobot

# === 验证安装 ===
python -c "import lerobot; print(lerobot.__version__)"
```

### 34.2 数据采集（遥操作）

```python
#!/usr/bin/env python3
""" LeRobot 数据采集 — 使用 SpaceMouse 遥操作 """

import time
import numpy as np
from lerobot.common.robot_devices.robots.factory import make_robot
from lerobot.common.robot_devices.control_utils import (
    record_episode, play_episode
)

# 1. 连接机器人（通过 ROS2 接口）
robot = make_robot('my_ros2_arm')  # 需要预先配置 ROS2 适配

# 2. 连接遥操作设备
from lerobot.common.robot_devices.control_utils import SpaceMouse
teleop = SpaceMouse()  # 3Dconnexion SpaceMouse

# 3. 开始录制
print('🎬 开始录制（按 SpaceMouse 按钮停止）')
episode = record_episode(
    robot=robot,
    teleop_device=teleop,
    fps=30,                      # 30Hz 录制
    episode_timeout=300,         # 最长 5 分钟
    camera_names=['cam_high'],   # 录制视角
)

# 4. 保存数据集
from lerobot.common.datasets.factory import make_dataset
dataset = make_dataset('my_pick_and_place')
dataset.add_episode(episode)
dataset.save()

print(f'✅ 录制完成: {len(episode)} 帧, {len(episode)/30:.1f} 秒')
```

### 34.3 训练 Diffusion Policy

```bash
# === LeRobot 内置训练脚本 ===
python -m lerobot.scripts.train \
  --policy.type diffusion \
  --dataset.repo_id my_pick_and_place \
  --output_dir ./outputs/diffusion_policy \
  --batch_size 64 \
  --steps 50000 \
  --log_freq 100 \
  --save_freq 5000

# 训练日志（Wandb + 控制台）:
# Step 100:  loss=0.0234  lr=1e-4
# Step 5000: loss=0.0089  lr=9.5e-5  ← 保存检查点
# ...
# Step 50000: loss=0.0012 ← 训练完成
```

### 34.4 部署到真实机器人

```python
#!/usr/bin/env python3
""" 部署 Diffusion Policy 到机器人 """

import torch
from lerobot.common.policies.diffusion.modeling_diffusion import DiffusionPolicy
from lerobot.common.robot_devices.robots.factory import make_robot

# 1. 加载训练好的策略
policy = DiffusionPolicy.from_pretrained('./outputs/diffusion_policy/checkpoint_50000')
policy.eval()

# 2. 连接机器人
robot = make_robot('my_ros2_arm')
robot.connect()

# 3. 推理循环
obs = robot.get_observation()  # 获取初始观测（相机+关节）
n_action_steps = policy.config.n_action_steps  # 预测块长度

print('🤖 开始执行策略...')
try:
    while True:
        # 获取最新观测
        obs = robot.get_observation()

        # 策略推理（预测未来 N 步动作）
        with torch.no_grad():
            actions = policy.predict_action(
                observation=obs,
                n_action_steps=n_action_steps
            )

        # 发送动作到机器人（取第一步，配合时序集成）
        action = actions[0]  # [joint_1, ..., joint_6, gripper]
        robot.send_action(action)

        # 控制频率（30Hz）
        time.sleep(1/30)

except KeyboardInterrupt:
    print('⏹️ 策略停止')

finally:
    robot.disconnect()
```

### 34.5 Isaac Lab 环境训练（高级方案）

```bash
# === 安装 Isaac Lab ===
git clone https://github.com/isaac-sim/IsaacLab.git
cd IsaacLab
./isaaclab.sh --install

# === 运行 Reach 任务训练 ===
python scripts/reinforcement_learning/rsl_rl/train.py \
  --task Isaac-Reach-Franka-v0 \
  --num_envs 4096 \
  --headless \
  --max_iterations 5000

# 训练完成后的检查点位置:
# logs/rsl_rl/Isaac-Reach-Franka-v0/<date>/model_5000.pt
```

---


## 三十五、常见问题排查指南

### 35.1 ROS2 环境问题

| 问题 | 原因 | 解决方法 |
|------|------|----------|
| `ros2: command not found` | 未 source setup.bash | `source /opt/ros/humble/setup.bash` |
| `package not found` | 未编译或未 source | `cd ~/ws && colcon build && source install/setup.bash` |
| 节点收不到消息 | Topic 名不匹配 / QoS 不兼容 | `ros2 topic list` + `ros2 topic info /topic` |
| DDS 发现失败 | 防火墙 / 多网卡 | `export ROS_LOCALHOST_ONLY=1`（单机）/ 配置 Cyclone DDS |
| TF 变换失败 | 坐标系名不匹配 / 时间戳过期 | `ros2 run tf2_tools view_frames` 生成 TF 树 |

### 35.2 YOLO 检测问题

| 问题 | 原因 | 解决方法 |
|------|------|----------|
| 检测不到物体 | 光照/角度/模型不匹配 | 用自定义数据微调模型 |
| 延迟 >100ms | 模型太大 / 无 GPU | 使用 nano 模型 + TensorRT FP16 |
| OBB 角度抖动 | 框太小 / 多帧不一致 | 加低通滤波 `angle = 0.8*prev + 0.2*curr` |
| 2D→3D 坐标不准 | 深度图噪声 / 标定偏差 | 取 ROI 中值深度 + 手眼标定重新做 |

### 35.3 MoveIt2 问题

| 问题 | 原因 | 解决方法 |
|------|------|----------|
| 规划失败(无解) | 目标不可达 / IK 无解 | 放宽 joint limits / 换初始位姿 |
| 运动抖动 | 路径点太多 / 加速度限制 | 增加 `max_acceleration_scaling_factor` |
| 碰撞检测误报 | 碰撞模型太保守 | 调整 URDF collision geometry padding |
| Cartesian path 失败 | 路径中有奇异点 | 分段规划 / 改变末端姿态 |

### 35.4 手眼标定问题

| 问题 | 原因 | 解决方法 |
|------|------|----------|
| 重投影误差大 (>5px) | 相机内参不准 / 样本不够 | 先做相机内参标定 / 增加 20+ 样本 |
| AX=XB 无解 | 旋转轴不充分 | 确保至少绕 2+ 个不同轴旋转 |
| 标定后抓取不准 | TF 时间戳不同步 | 用 `message_filters` 同步 |

### 35.5 性能优化速查表

```
降低延迟:
  ☐ YOLO: v11n (nano) + TensorRT FP16 → <10ms
  ☐ ROS2: Cyclone DDS + SHM zero-copy
  ☐ 相机: 降低分辨率 (1280→640×480)
  ☐ MoveIt: 降低 planning_time (5.0→2.0s)

提高精度:
  ☐ 相机标定: 用高质量棋盘格 + 20+ 角度
  ☐ 手眼标定: 15+ 样本 + 大角度覆盖
  ☐ 深度: 取 5×5 ROI 中值滤波
  ☐ YOLO: 自定义数据集微调 (100+ 张标注)

稳定性:
  ☐ PREEMPT_RT 实时内核
  ☐ ros2_control 线程 CPU 亲和性绑定
  ☐ use_sim_time:=True（仿真）/ False（真机）
  ☐ DDS 单机: export ROS_LOCALHOST_ONLY=1
```

