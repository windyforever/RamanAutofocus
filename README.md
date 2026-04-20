# Raman Autofocus

基于拉曼信号本身的自动对焦后端项目。

当前已完成阶段 1-2：

- 工程化目录结构
- 配置模型与 YAML 加载
- 设备抽象接口、mock 设备、真机模板骨架
- 最小 FastAPI 运行入口
- 自动对焦核心引擎
- 光谱预处理流水线
- 可插拔焦点评价指标
- 单次粗扫与粗到细两阶段扫描
- 结果文件落盘与 mock 自动对焦示例

## Quick Start

```bash
python -m pip install -e .[dev]
uvicorn raman_autofocus.main:app --reload
```

访问：

- `GET /health`
- `GET /devices/status`

## Mock Example

```python
import asyncio

from raman_autofocus.schemas.config import AppConfig
from raman_autofocus.services.device_manager import DeviceManager


async def main() -> None:
    manager = DeviceManager.from_config(AppConfig())
    await manager.connect_all()
    print(await manager.get_device_status())
    await manager.disconnect_all()


asyncio.run(main())
```

## Mock Autofocus Run

```bash
python -m raman_autofocus.examples.mock_autofocus_run
```
