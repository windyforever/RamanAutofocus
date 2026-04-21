# Raman Autofocus

`Raman Autofocus` 是一个基于拉曼信号本身进行自动对焦的 Python 后端项目。  
它的目标不是做一次性的实验脚本，而是提供一套可扩展、可维护、可测试、可对接前端界面和外部主控软件的工程化基础设施。

这个项目当前已经具备：

- 完整的 Python 工程骨架
- 自动对焦核心流程
- mock 硬件联调能力
- REST API 与 WebSocket 状态推送
- Python SDK
- 单元测试与集成测试
- 位移台 TANGO DLL 接入骨架与诊断脚本

如果后续由其他人接手，这份 README 的目的就是帮助对方快速理解：

- 这个项目是做什么的
- 代码现在到了什么阶段
- 哪些部分已经可用
- 哪些部分还是骨架或占位
- 下一步应该从哪里继续推进

## 一、项目目标

本项目用于控制以下两类设备：

- 位移台，至少包含 Z 轴控制
- 拉曼采集设备或拉曼相机

核心业务目标是：

1. 沿 Z 轴执行扫描
2. 在每个 Z 位置采集一帧或一组拉曼光谱
3. 根据可插拔的焦点评价指标计算当前焦点质量
4. 找到最佳焦点位置
5. 将位移台移动到最佳焦点
6. 保存完整的过程数据、结果数据和日志
7. 通过 HTTP API、WebSocket 和 Python SDK 对外提供调用能力

项目从一开始就按“后续还会继续长大”的前提设计，预留了后续扩展空间，例如：

- 更复杂的自动对焦搜索策略
- 更多拉曼焦点评价指标
- 显微镜图像辅助对焦
- Mapping 过程中的自动重对焦
- 与主控软件联动
- 真实硬件接入

## 二、当前完成情况

### 已完成

- 阶段 1：项目脚手架
  - 目录结构
  - 配置模型
  - 设备抽象接口
  - mock 位移台与 mock 拉曼设备
  - 真机模板骨架
- 阶段 2：自动对焦核心
  - 粗扫
  - 粗到细两阶段扫描
  - 预处理流水线
  - 焦点评价指标
  - 结果落盘
- 阶段 3：接口层
  - FastAPI REST API
  - WebSocket 状态广播
  - 后台 autofocus 任务管理
  - Python SDK
- 阶段 4：测试与文档
  - 单元测试
  - 集成测试
  - 架构文档
  - API 文档
  - 硬件接入文档
- 位移台真机接入第一阶段
  - TANGO DLL 适配骨架
  - 结构化连接配置
  - DLL 预检脚本
  - 非运动型连接诊断能力

### 尚未完成

- 真实拉曼设备适配
- TANGO 位移台的安全 homing / calibrate 流程
- 前端界面
- pause / resume 任务控制
- 更高级的 autofocus 策略
- 真实硬件联调后的参数收敛

## 三、项目结构

项目当前主要目录如下：

```text
raman_autofocus/
├─ api/          # FastAPI 路由、WebSocket 管理
├─ core/         # 自动对焦核心算法、预处理、指标、峰值精修
├─ devices/      # 设备抽象、mock、真实硬件适配层
├─ examples/     # mock 运行示例
├─ schemas/      # Pydantic 数据模型
├─ sdk/          # Python SDK
├─ services/     # 设备管理与 autofocus 任务管理
├─ storage/      # 结果落盘
└─ main.py       # 服务入口
```

### 各层职责

#### `core/`

这里放业务核心逻辑，不应该依赖 FastAPI 或具体厂商 API。

包括：

- autofocus 引擎
- 焦点评价指标
- 预处理流水线
- 峰值精修
- 配置加载辅助逻辑

#### `devices/`

这里是硬件抽象层，目标是把“业务逻辑”和“厂商 API”分开。

包括：

- 抽象接口 `StageController`
- 抽象接口 `RamanAcquisitionDevice`
- mock 设备
- 真机模板和适配骨架

#### `services/`

这里是应用服务层，负责把 API 调用、设备控制和核心算法串起来。

包括：

- `DeviceManager`
- `AutofocusService`

#### `api/`

这里是对外接口层。

包括：

- REST API
- WebSocket 状态广播

#### `schemas/`

这里是稳定的数据契约层，对前端、SDK、服务层都很重要。

包括：

- 配置模型
- autofocus 请求和结果模型
- API 请求/响应模型
- 运行状态模型

#### `sdk/`

这里提供给其他 Python 程序直接调用的轻量客户端。

## 四、核心能力说明

### 1. 自动对焦引擎

当前支持：

- `coarse_scan`
- `coarse_to_fine`

位置扫描、光谱采集、预处理、焦点评分、峰值选择、最佳位置回移已经串成完整流程。

### 2. 焦点评价指标

当前支持：

- 总强度积分
- 指定窗口积分
- 最大峰值强度
- 信噪比型指标
- 加权组合指标

设计上已经是可插拔策略模式，后面继续加新指标不会破坏现有结构。

### 3. 预处理流水线

当前支持：

- NaN / Inf 清理
- 波数裁剪
- Savitzky-Golay 平滑
- 简单基线校正
- 归一化

### 4. 数据保存

每次 autofocus 运行会保存：

- `config_snapshot.json`
- `result.json`
- `scan_points.csv`
- `metrics_plot_data.csv`
- `spectra/*.npy`

### 5. API 能力

当前已经提供：

- 设备连接 / 断开
- 设备状态查询
- 位移台位置读取 / 移动
- Raman 采集
- autofocus 启动 / 停止 / 状态 / 结果 / 历史
- 配置读取 / 更新
- WebSocket 状态事件推送

## 五、如何运行

### 1. 安装依赖

```bash
python -m pip install -e .[dev]
```

### 2. 启动服务

```bash
uvicorn raman_autofocus.main:app --reload
```

默认地址：

```text
http://127.0.0.1:8000
```

### 3. 运行测试

```bash
pytest -q
```

### 4. 运行 mock 示例

设备 mock 启动示例：

```bash
python -m raman_autofocus.examples.mock_bootstrap
```

mock 自动对焦示例：

```bash
python -m raman_autofocus.examples.mock_autofocus_run
```

## 六、主要接口概览

### REST API

- `GET /health`
- `POST /devices/connect`
- `POST /devices/disconnect`
- `GET /devices/status`
- `GET /stage/position`
- `POST /stage/move`
- `POST /raman/acquire`
- `POST /autofocus/start`
- `POST /autofocus/stop`
- `GET /autofocus/status`
- `GET /autofocus/result`
- `GET /autofocus/history`
- `GET /config`
- `POST /config`

### WebSocket

- `WS /ws/status`

用于推送：

- `autofocus.started`
- `autofocus.progress`
- `autofocus.completed`
- `autofocus.failed`
- `autofocus.stopped`

详细接口说明见：

- [API_REFERENCE.md](<c:\XJTU\自动对焦\API_REFERENCE.md:1>)

## 七、给接手者的重点说明

如果后续有人接手，这里有几件事需要优先知道。

### 1. 这个项目现在仍然以 mock 模式为主

也就是说：

- 业务主流程已经能跑通
- API 已经能调用
- 测试体系已经建立
- 但真实硬件仍然没有完全接通

因此接手时最优先的工作通常不是重构，而是继续完成真实设备接入。

### 2. 位移台接入当前最领先

当前已经基于 TANGO DLL 做了这些工作：

- DLL 调用骨架
- 结构化连接配置
- DLL 预检
- 非运动型连接诊断
- 可读错误码映射

相关文件：

- [stage_template.py](<c:\XJTU\自动对焦\raman_autofocus\devices\hardware\stage_template.py:1>)
- [tango_diagnostics.py](<c:\XJTU\自动对焦\raman_autofocus\devices\hardware\tango_diagnostics.py:1>)
- [tango_stage_diagnose.py](<c:\XJTU\自动对焦\scripts\tango_stage_diagnose.py:1>)

### 3. 当前最值得继续推进的工作

建议优先顺序：

1. 完成 TANGO 位移台真机连接与小步运动联调
2. 接入真实 Raman 设备
3. 确定实际目标峰窗口和评价指标参数
4. 加入更完整的安全策略与日志
5. 再开始做前端或主控联动

### 4. 不建议现在做的大改动

目前不建议优先做这些事情：

- 大规模重构目录
- 重写 API 层
- 推翻当前 autofocus 核心
- 过早引入数据库或消息中间件

原因很简单：项目当前的主要不确定性不在软件框架，而在真实硬件接入细节。

## 八、TANGO 位移台当前状态

当前推荐配置示例：

```yaml
devices:
  stage:
    mock: false
    connection_params:
      dll_path: "C:/Vendor/Tango_DLL.dll"
      interface_type: 1
      com_name: "COM5"
      baud_rate: 57600
      axis: 3
      show_protocol: false
      move_timeout_ms: 10000
```

当前真实位移台适配层已经支持的能力：

- 连接
- 断开
- Z 位置读取
- 绝对运动
- 相对运动
- 停止
- 软件限位设置
- 状态读取

当前尚未接入的关键能力：

- 安全 homing / calibration
- 限位开关极性与实际 wiring 参数确认
- 真实串口联调后的参数固化

### TANGO 最小 DLL 预检

```bash
python scripts/tango_stage_diagnose.py
```

这个脚本默认不会运动位移台。

它会做：

- DLL 路径解析
- 64/32 位匹配检查
- DLL 加载
- DLL 版本读取

如果配置了 `com_name`，它还会进一步尝试：

- `CreateLSID`
- `ConnectSimple`
- `GetStatus`
- `GetPosSingleAxis`
- `Disconnect`

也就是说，它可以做“只连接不运动”的控制器诊断。

## 九、文档入口

接手时建议按这个顺序阅读：

1. [README.md](<c:\XJTU\自动对焦\README.md:1>)
2. [ARCHITECTURE.md](<c:\XJTU\自动对焦\ARCHITECTURE.md:1>)
3. [API_REFERENCE.md](<c:\XJTU\自动对焦\API_REFERENCE.md:1>)
4. [HARDWARE_INTEGRATION.md](<c:\XJTU\自动对焦\HARDWARE_INTEGRATION.md:1>)

## 十、当前代码状态总结

一句话概括：

这是一个“业务流程已经成型、测试已经成网、真实硬件接入正在推进中”的自动对焦后端项目。

如果别人现在接手，最好的策略不是推翻重来，而是沿着现有架构继续把真实位移台和真实拉曼设备补上。
