# Raman Autofocus

基于拉曼信号本身的自动对焦后端项目骨架。

当前交付为阶段 1：

- 工程化目录结构
- 配置模型
- 设备抽象接口
- mock 位移台与 mock 拉曼设备
- 真机适配模板骨架
- 最小 FastAPI 运行入口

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
