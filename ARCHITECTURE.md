# 架构说明

## 总览

`Raman Autofocus` 采用分层式 Python 后端架构，目标是把自动对焦算法、硬件适配、接口交付和外部集成彼此解耦。这样后续无论是更换位移台、接入新的拉曼设备，还是增加前端界面，都尽量只影响局部模块。

当前主要分层如下：

- `core/`：自动对焦核心算法、预处理、评价指标、峰值精修、配置加载辅助
- `devices/`：位移台和拉曼设备抽象接口、mock 设备、厂商适配层
- `services/`：设备生命周期编排、自动对焦任务管理、会话状态组织
- `api/`：FastAPI REST API 与 WebSocket 推送
- `schemas/`：Pydantic 数据模型，定义配置、请求、状态、结果的稳定契约
- `storage/`：自动对焦过程和结果的文件系统落盘
- `sdk/`：供其他 Python 软件调用的轻量客户端
- `tests/`：单元测试与 mock 集成测试

## 分层职责

### `core/`

负责真正的业务规则，不应该依赖 FastAPI 或任何厂商私有 API。

- `autofocus.py`：组织 Z 扫描、采集重试、评价计算、结果保存和最佳焦点回位
- `metrics.py`：焦点评价指标策略，可插拔扩展
- `preprocessing.py`：光谱预处理流水线
- `peak_refinement.py`：峰值选择、平滑和局部抛物线精修
- `config_loader.py`：YAML 配置加载与简单环境变量覆盖

这层是项目的“业务中枢”。未来如果换硬件，理论上不应该大量修改这里。

### `devices/`

负责硬件抽象，把“项目怎么用设备”与“厂商 API 怎么调用”隔开。

- `interfaces.py`：定义 `StageController` 和 `RamanAcquisitionDevice`
- `mocks/`：无硬件时可运行的模拟设备
- `hardware/`：真实硬件适配器和厂商接入骨架

业务层只依赖抽象接口，不直接碰具体 DLL、SDK 或串口命令。

### `services/`

负责应用层编排，把 API 请求和核心逻辑串起来，但不承载底层业务算法。

- `DeviceManager`：连接/断开设备、应用运行时配置、提供基础控制能力
- `AutofocusService`：后台任务生命周期管理、最新结果/历史管理、协作式停止、事件发送

这层的作用是减少路由层和核心层直接耦合。

### `api/`

负责对外暴露接口。

- `routes.py`：REST 路由和 `/ws/status`
- `websocket_manager.py`：连接管理和广播

原则上这层应尽量保持轻量，只做输入校验、调用服务、把异常映射成 HTTP 语义。

### `schemas/`

负责稳定的数据契约，是前端、SDK、服务层之间的共同语言。

当前包含：

- 配置模型
- 自动对焦请求和结果模型
- API 请求/响应模型
- 运行状态快照

如果未来要接 GUI 或其他主控软件，这层的稳定性非常重要。

### `storage/`

负责运行结果落盘。

当前实现会保存：

- `config_snapshot.json`
- `result.json`
- `scan_points.csv`
- `metrics_plot_data.csv`
- `spectra/*.npy`

未来如果需要数据库、对象存储或远程文件系统，可以在这一层替换，而不必重写算法层。

## 运行时流程

一次典型运行大致如下：

1. FastAPI 应用启动，创建 `DeviceManager`、`AutofocusService` 和 `WebSocketManager`
2. `DeviceManager` 根据配置连接 mock 或真实设备，并应用运行参数
3. 外部客户端通过 REST 发送自动对焦请求，构造 `AutofocusRunConfig`
4. `AutofocusService` 启动后台任务，并广播 `autofocus.started`
5. `AutofocusEngine` 按扫描策略遍历 Z 点，在每个位置采集光谱、做预处理、计算评价值、保存中间结果
6. 进度事件通过 `AutofocusService` 转发给 WebSocket 客户端
7. 扫描完成后，保存最终结果，把位移台移动到最佳焦点，广播 `autofocus.completed` 或 `autofocus.failed`

## 扩展点

当前代码已经为下列扩展预留了明确位置：

- 新的自动对焦搜索模式：`core/autofocus.py`
- 新的焦点评价指标：`core/metrics.py`
- 新的预处理步骤：`core/preprocessing.py`
- 新的厂商设备接入：`devices/hardware/*.py`
- 更丰富的任务持久化或会话管理：`services/autofocus_service.py`
- GUI、主控软件或脚本集成：REST、WebSocket、`sdk/client.py`

## 当前边界

当前实现有意保持保守，以下能力尚未完全落地：

- `pause / resume` 任务控制
- 事件历史的持久化保存
- 运行时配置的长期持久化
- 拉曼真机适配
- TANGO 位移台的安全 homing / calibration 完整策略

这并不是架构缺陷，而是后续最自然的工程增量。现有结构已经把这些扩展点隔离出来，后续继续推进的成本会比较低。
