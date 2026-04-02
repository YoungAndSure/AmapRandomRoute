# 高德地图随机路线生成方案

## 目标
实现随机扩散的路线生成：从起点出发，在每个路口随机选择一条路前进，实现真正的随机游走，而不是最短路线。

## 实现思路

使用高德地图**周边搜索API**搜索附近的路口，**导航API**到达随机选择的路口：

```
当前位置 → 周边搜索(500米内路口) → 随机选择一个路口 → 导航到该路口
    → 到达新路口 → 重复以上步骤
```

## 实现步骤

| 步骤 | 操作 | 高德API |
|------|------|---------|
| 1 | 获取起始地的经纬度坐标 | 地理编码API `/v3/geocode/geo` |
| 2 | 周边搜索当前位置500米内的路口 | `/v3/place/around` (types=190302 路口名) |
| 3 | 随机选择一个路口 | 代码实现 |
| 4 | 调用导航API规划到该路口的路线 | `/v3/direction/driving` |
| 5 | 沿着路线走到该路口 | 解析返回的polyline |
| 6 | 重复直到到达目的地 | 检查与目的地的距离 |

## 关键技术点

### 1. 周边搜索路口
使用 `types=190302` 搜索路口类型POI：
```python
params = {
    "key": API_KEY,
    "location": current_location,
    "keywords": "路口",
    "types": "190302",
    "radius": 500,
    "extensions": "all"
}
```

返回示例：
```json
{
  "pois": [{
    "name": "北四环东路与望和桥交叉口",
    "location": "116.436243,39.989147",
    "distance": "340"
  }]
}
```

### 2. 路口选择
从搜索结果中随机选择一个路口。可以设置优先选择距离适中的路口（如100-400米），避免太近或太远的路口。

### 3. 路线导航
使用导航API获取从当前位置到选定路口的完整路线，解析polyline获取所有途经点。

### 4. 到达判断
当当前位置与目的地距离小于200米时，认为已到达。

## API信息

### 周边搜索API
- **接口**: `https://restapi.amap.com/v3/place/around`
- **必填参数**:
  - `key` - API密钥
  - `location` - 中心点经纬度 (格式: `经度,纬度`)
  - `types` - POI类型代码，路口为 `190302`
  - `radius` - 搜索半径（米）

### 导航API
- **接口**: `https://restapi.amap.com/v3/direction/driving`
- **必填参数**:
  - `key` - API密钥
  - `origin` - 起点经纬度 (格式: `经度,纬度`)
  - `destination` - 终点经纬度 (格式: `经度,纬度`)

### API限流
- 路径规划：3次/秒
- 周边搜索：3次/秒
- 代码中已实现 `time.sleep(0.34)` 限速

## 数据流

```
当前位置
    ↓
周边搜索(500米) → 获取路口列表
    ↓
随机选择一个路口
    ↓
导航API(当前位置 → 选中路口)
    ↓
解析polyline获取路线点
    ↓
将路线点加入轨迹
    ↓
更新当前位置为路口坐标
    ↓
检查是否到达目的地 → 是:结束 / 否:继续循环
```

## 路线导出

生成的路线可导出为GPX格式，在高德App中使用。

### GPX格式
```xml
<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="AmapRandomRoute">
  <trk>
    <name>随机路线</name>
    <trkseg>
      <trkpt lat="39.986452" lon="116.435551"/>
      <trkpt lat="39.986854" lon="116.435578"/>
    </trkseg>
  </trk>
</gpx>
```

### 使用方法

| 步骤 | 操作 |
|------|------|
| 1 | 运行程序生成路线，导出为`.gpx`文件 |
| 2 | 将GPX文件传到手机（微信/QQ/邮件/AirDrop等） |
| 3 | 在手机上直接点击GPX文件，高德App会自动打开并显示路线轨迹 |

## 文件结构

```
AmapRandomRoute/
├── README.md          # 方案文档
├── random_route.py    # 随机路线生成器
├── config.py          # 配置文件
├── gpx_export.py      # GPX导出模块
├── requirements.txt   # Python依赖
└── output/            # 导出文件目录
    └── routes/        # 生成的GPX文件
```

## 使用说明

```bash
# 安装依赖
pip install requests

# 修改 config.py 中的 ORIGIN, DESTINATION 为你的起终点坐标

# 运行
python random_route.py
```

生成的GPX文件在 `output/routes/` 目录下。
