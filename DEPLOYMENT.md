# 彩票数据分析系统部署指南

## 项目结构
```
d:\trae\05_caipiao\
├── app.py           # 主应用文件
├── requirements.txt # 依赖项列表
├── start.bat        # 启动脚本
├── update_log.txt   # 数据更新日志
├── 双色球_history.csv # 双色球历史数据
└── 大乐透_history.csv # 大乐透历史数据
```

## 环境要求
- Python 3.8+
- pip 20.0+
- 网络连接（用于API数据获取）

## 部署步骤

### 1. 准备环境
1. 确保已安装Python 3.8+
2. 克隆或复制项目到目标服务器

### 2. 安装依赖
使用提供的启动脚本自动安装依赖：
```bash
# Windows
start.bat

# Linux/Mac（需要手动安装）
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. 启动应用
- **Windows**: 直接运行 `start.bat`
- **Linux/Mac**:
  ```bash
  source venv/bin/activate
  streamlit run app.py --server.port 8501 --server.address 0.0.0.0
  ```

### 4. 访问应用
应用启动后，可通过以下地址访问：
- 本地访问：http://localhost:8501
- 网络访问：http://服务器IP:8501

## 配置说明

### 数据存储
- 历史数据存储在项目根目录的CSV文件中
- 首次启动会自动从API获取完整历史数据
- 后续启动会自动检查并增量更新数据

### 日志
- 数据更新日志保存在 `update_log.txt` 文件中
- 包含数据获取时间、操作类型、记录数量等信息

## 注意事项
1. **API限制**：部分API存在访问频率限制，系统已内置重试和延迟机制
2. **数据更新**：系统会在每日固定时间（21:10、21:15、22:00）自动检查更新
3. **安全**：应用仅从官方API获取数据，无外部写入操作
4. **性能**：首次启动数据加载可能需要1-2分钟，取决于网络速度

## 故障排查
- **数据获取失败**：检查网络连接和API可用性
- **页面加载缓慢**：首次启动数据初始化需要时间，后续访问会缓存
- **依赖安装失败**：确保网络连接正常，或使用国内镜像源

## 维护建议
- 定期备份CSV数据文件
- 监控日志文件大小，避免日志文件过大
- 根据服务器资源调整Streamlit配置参数
