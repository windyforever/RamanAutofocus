# 接口参考

基础地址：`http://127.0.0.1:8000`

## REST API

### `GET /health`

返回服务健康状态。

响应示例：

```json
{"status": "ok"}
```

### `POST /devices/connect`

连接位移台和拉曼设备。

说明：

- 在 mock 模式下，会连接模拟设备
- 在真实硬件模式下，会尝试连接厂商适配器

### `POST /devices/disconnect`

断开位移台和拉曼设备连接。

### `GET /devices/status`

返回当前设备状态快照。

通常会包含：

- 位移台连接状态
- Raman 设备连接状态
- 当前运行模式是 mock 还是真机

### `GET /stage/position`

返回当前 Z 轴位置。

响应示例：

```json
{"position": 0.0}
```

### `POST /stage/move`

将位移台移动到指定绝对 Z 位置。

请求示例：

```json
{"z": 1.25}
```

错误语义：

- `400`：请求的 Z 超出软件限位
- `503`：位移台未连接或不可用

### `POST /raman/acquire`

在当前 Z 位置采集一次平均后的 Raman 光谱。

请求示例：

```json
{
  "integration_time_ms": 10,
  "average_count": 2
}
```

响应字段：

- `axis`：光谱坐标轴数组
- `spectrum`：强度数组
- `z_position`：采集时的 Z 位置

错误语义：

- `503`：Raman 设备未连接或不可用

### `POST /autofocus/start`

启动后台自动对焦任务。

最小请求示例：

```json
{
  "mode": "coarse_scan",
  "scan": {
    "z_start": -1.0,
    "z_end": 1.0,
    "step_size": 0.1,
    "settle_time_ms": 0
  },
  "acquisition": {
    "integration_time_ms": 1,
    "average_count": 1
  },
  "metric": {
    "name": "total_intensity"
  }
}
```

响应示例：

```json
{
  "task_id": "abc123",
  "state": "running",
  "message": null
}
```

说明：

- 当前支持 `coarse_scan` 和 `coarse_to_fine`
- 任务以后台方式运行，适合前端轮询状态或通过 WebSocket 订阅进度

### `POST /autofocus/stop`

请求协作式停止当前自动对焦任务。

说明：

- 这不是强制杀线程
- 服务会在安全检查点停止任务，并尽量保留已有结果

### `GET /autofocus/status`

返回当前自动对焦任务状态。

响应字段：

- `task_id`
- `state`：`idle | running | completed | failed | stopped`
- `run_id`
- `latest_event`
- `progress`
- `error`

### `GET /autofocus/result`

返回最近一次已完成或已终止的自动对焦结果。

错误语义：

- `404`：当前还没有可返回的自动对焦结果

### `GET /autofocus/history`

返回内存中保留的近期自动对焦结果历史。

说明：

- 当前历史记录主要保存在进程内存中
- 后续可扩展为文件索引、数据库或其他持久化方式

### `GET /config`

返回当前运行时配置对象。

### `POST /config`

应用一份局部运行时配置补丁。

请求示例：

```json
{
  "devices": {
    "raman": {
      "integration_time_ms": 5,
      "average_count": 2
    }
  }
}
```

说明：

- 这是局部覆盖，不要求一次提交完整配置
- 更适合前端界面或主控软件动态调整参数

## WebSocket

### `WS /ws/status`

推送运行时状态消息。建议客户端在任务执行期间保持连接。

当前事件名称包括：

- `autofocus.started`
- `autofocus.progress`
- `autofocus.completed`
- `autofocus.failed`
- `autofocus.stopped`

进度事件示例：

```json
{
  "event": "autofocus.progress",
  "task_id": "abc123",
  "stage": "coarse",
  "z": 0.5,
  "metric_value": 228123.4,
  "completed_points": 7
}
```

前端可以据此实时显示：

- 当前 Z 位置
- 已完成采样点数
- 当前评价值
- 当前最佳值
- 粗扫 / 精扫阶段
- 任务结束或失败状态

## Python SDK

主入口：`raman_autofocus.sdk.client.RamanAutofocusClient`

使用示例：

```python
from raman_autofocus.sdk.client import RamanAutofocusClient

client = RamanAutofocusClient(base_url="http://127.0.0.1:8000")
client.get_health()
client.get_device_status()

task = client.start_autofocus(
    {
        "mode": "coarse_scan",
        "scan": {
            "z_start": -1.0,
            "z_end": 1.0,
            "step_size": 0.1,
            "settle_time_ms": 0,
        },
        "acquisition": {"integration_time_ms": 1, "average_count": 1},
        "metric": {"name": "total_intensity"},
    }
)

status = client.get_autofocus_status()
if status["state"] == "completed":
    result = client.get_autofocus_result()
```

## 对接建议

如果要接前端界面：

- 使用 REST 发送控制命令
- 使用 WebSocket 订阅进度和事件

如果要接其他 Python 软件：

- 优先直接使用 SDK
- 或者直接调用 REST API，便于跨进程和跨语言集成

如果要接主控软件：

- 建议把自动对焦作为独立后端服务
- 主控程序只负责下发任务、监听状态、读取结果
