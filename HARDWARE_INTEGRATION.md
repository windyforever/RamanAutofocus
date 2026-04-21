# 硬件接入说明

这个项目从一开始就把“真实硬件接入”和“自动对焦业务逻辑”分开了。这样当你后续补充厂商文档时，目标不是重写整套系统，而是把具体 API 填进适配层模板。

## 接入位置

### 位移台

优先看：

- [stage_template.py](<c:\XJTU\自动对焦\raman_autofocus\devices\hardware\stage_template.py:1>)
- [interfaces.py](<c:\XJTU\自动对焦\raman_autofocus\devices\interfaces.py:1>)

真实位移台适配器至少需要实现：

- `connect()`
- `disconnect()`
- `home()`
- `get_position()`
- `move_absolute(z)`
- `move_relative(dz)`
- `stop()`
- `is_busy()`
- `set_limits(lower, upper)`
- `get_status()`

### 拉曼设备

优先看：

- [raman_template.py](<c:\XJTU\自动对焦\raman_autofocus\devices\hardware\raman_template.py:1>)
- [interfaces.py](<c:\XJTU\自动对焦\raman_autofocus\devices\interfaces.py:1>)

真实 Raman 适配器至少需要实现：

- `connect()`
- `disconnect()`
- `configure_acquisition(integration_time_ms, average_count)`
- `acquire_spectrum(z_position=None)`
- `acquire_average(n, z_position=None)`
- `start_stream()`
- `stop()`
- `get_status()`

## 如何把厂商文档映射进项目

### 第一步：梳理设备生命周期

从厂商文档中先找出这些调用：

- 库初始化
- 设备枚举
- 连接或打开句柄
- 关闭或释放资源
- 状态查询

把这部分优先映射到：

- `connect`
- `disconnect`
- `get_status`

### 第二步：梳理运动或采集原语

位移台侧通常需要找出：

- 绝对运动
- 相对运动
- 当前位置读取
- 忙碌/空闲轮询
- 停止
- 限位设置

拉曼设备侧通常需要找出：

- 曝光或积分时间设置
- 采集触发
- 光谱坐标轴获取
- 强度数组获取
- 多次平均采集

### 第三步：统一输出格式

系统其他部分默认期望的数据形式是：

- 位移台位置：`float`
- 光谱坐标轴：`numpy.ndarray`
- 光谱强度：`numpy.ndarray`
- 设备状态：普通 `dict`

这些格式转换应放在适配层内部完成，不要把厂商特定数据结构泄漏到上层。

### 第四步：保留双重安全边界

即使真实位移台已经有硬件限位，也建议继续保留软件限位检查。这样有几个好处：

- API 层可以更早拒绝危险请求
- mock 和真机模式行为更接近
- 故障日志更容易理解

### 第五步：保持异步边界稳定

如果厂商 DLL 或 SDK 是同步阻塞式：

- 对外接口仍然保持 `async`
- 需要时用线程卸载包装阻塞调用
- 不要把阻塞式硬件调用直接塞进 FastAPI 路由

## 当前 TANGO 位移台映射

基于 `TANGO_DLL_Documentation_EN_171019.pdf`，当前位移台适配层已经完成的函数映射如下：

- `connect()` -> `LSX_CreateLSID`、`LSX_ConnectSimple`
- `disconnect()` -> `LSX_Disconnect`、`LSX_FreeLSID`
- `get_position()` -> `LSX_GetPosSingleAxis`
- `move_absolute(z)` -> `LSX_MoveAbsSingleAxis`
- `move_relative(dz)` -> `LSX_MoveRelSingleAxis`
- `stop()` -> `LSX_StopAxes`
- `is_busy()` -> `LSX_GetStatusAxis`
- `set_limits(lower, upper)` -> `LSX_SetLimit`、`LSX_SetLimitControl`
- `get_status()` -> `LSX_GetStatus`、`LSX_GetStatusAxis`、`LSX_GetError`

### 还未最终确认的部分

- `home()` / `calibration`
  - 大概率需要 `LSX_Calibrate` 或 `LSX_CalibrateEx`
  - 但必须先确认限位开关接线、方向和安全 homing 策略
- 高级控制器参数
  - 例如 `SetPitch`、`SetGear`、`SetDimensions`、`SetActiveAxes`、`SetAxisDirection`
- 开关极性和开关激活逻辑
  - 例如 `SetSwitchActive`、`SetSwitchPolarity`

现阶段建议先完成：

- `connect`
- `get_position`
- `move_absolute`
- `stop`
- `set_limits`

等确认机械行为安全后，再补 `home()` 和校准策略。

## 当前 TANGO 配置结构

位移台配置已经支持结构化的 TANGO 参数，位置在 `devices.stage.connection_params`：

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

字段含义：

- `dll_path`：`Tango_DLL.dll` 路径
- `interface_type`：`1` 表示显式串口连接
- `com_name`：串口号，例如 `COM5`
- `baud_rate`：控制器波特率，文档常见为 `57600`
- `axis`：自动对焦对应的控制器轴号，范围 `1..4`
- `show_protocol`：是否显示厂商协议或调试窗口
- `move_timeout_ms`：等待轴停止的超时时间

## 首次真机联调建议清单

第一次尝试真机时，建议严格按下面顺序来：

1. 确认配置里的 `dll_path` 在目标 Windows 机器上真实存在
2. 确认控制器确实连接在配置的 `com_name`
3. 确认 `axis` 对应的就是 Z 轴
4. 首次联调时设置很窄的软件限位
5. 测试顺序建议为：
   - 连接
   - 读取当前位置
   - 执行一个极小的相对运动
   - 停止
   - 再次读取位置
6. 在没有确认限位开关行为之前，不要贸然启用 homing / calibration

## 最小 DLL 诊断

在尝试连真机前，先运行：

```bash
python scripts/tango_stage_diagnose.py
```

预期结果：

- 脚本能找到项目内或配置中指定的 `Tango_DLL.dll`
- 当前 Python 位数与 DLL 位数匹配
- DLL 能被成功加载
- 能读取到 DLL 版本字符串

这是一个安全的第一步，因为它默认不会发送运动命令。

如果配置了 `com_name`，脚本还可以进一步尝试：

- `CreateLSID`
- `ConnectSimple`
- `GetStatus`
- `GetPosSingleAxis`
- `Disconnect`

也就是“只连接不运动”的控制器诊断。

## 推荐接入流程

建议按下面顺序推进真实硬件接入：

1. 先把模板文件里的厂商调用补全
2. 如果厂商提供模拟器或 stub，先补一份适配层测试
3. 把配置从 `mock: true` 切换到 `mock: false`
4. 先验证：
   - `POST /devices/connect`
   - `GET /devices/status`
   - `GET /stage/position`
   - `POST /raman/acquire`
5. 用非常小的扫描范围试跑一次 autofocus

## 后续还需要你提供什么

为了把真实硬件接入彻底做完，后续最好补充这些信息：

- 位移台 API 文档路径或命令参考
- Raman 设备 API 文档路径或 SDK 示例
- 两个设备各自的连接参数要求
- 实际光谱数据格式
- 目标拉曼峰窗口
- Z 轴机械安全约束

等这些信息补齐后，下一步就是把硬件模板里的 `NotImplementedError` 或占位逻辑替换为真实厂商调用，并补上对应的厂商适配测试。
