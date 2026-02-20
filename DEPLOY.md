# 🚀 部署指南：INTP游牧选址交叉比对器

本指南提供多种部署方案，让其他人也能访问你的应用。

## 📋 部署前准备

### 1. 确保文件完整
确保以下文件存在：
- `app.py` - 主应用文件
- `city_scores.py` - 计算逻辑模块
- `requirements.txt` - Python依赖包

### 2. 测试本地运行
```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## 🌟 方案一：Streamlit Cloud（推荐，最简单）

**优点：** 免费、简单、自动部署、无需服务器

### 步骤：

#### 1. 将代码上传到GitHub

1. 在GitHub创建新仓库（如：`nomad-city-selector`）
2. 将以下文件上传到仓库：
   - `app.py`
   - `city_scores.py`
   - `requirements.txt`
   - `README.md`（可选）

#### 2. 部署到Streamlit Cloud

1. 访问 [share.streamlit.io](https://share.streamlit.io)
2. 使用GitHub账号登录
3. 点击 "New app"
4. 选择你的仓库和分支
5. 设置：
   - **Main file path**: `app.py`
   - **App URL**: 自定义（如：`nomad-city-selector`）
6. 点击 "Deploy"

#### 3. 等待部署完成
- 首次部署需要几分钟
- 部署成功后，你会得到一个公开URL（如：`https://nomad-city-selector.streamlit.app`）

#### 4. 分享链接
将URL分享给其他人即可访问！

---

## 🐳 方案二：Docker部署（适合有服务器）

### 1. 创建Dockerfile

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

### 2. 创建.dockerignore

```
__pycache__
*.pyc
*.pyo
*.pyd
.Python
env/
venv/
.venv
.git
.gitignore
```

### 3. 构建和运行

```bash
# 构建镜像
docker build -t nomad-city-selector .

# 运行容器
docker run -p 8501:8501 nomad-city-selector
```

### 4. 访问应用
打开浏览器访问：`http://localhost:8501`

---

## ☁️ 方案三：Railway（简单云部署）

**优点：** 免费额度、自动部署、简单配置

### 步骤：

1. 访问 [railway.app](https://railway.app)
2. 使用GitHub登录
3. 点击 "New Project" → "Deploy from GitHub repo"
4. 选择你的仓库
5. Railway会自动检测并部署
6. 设置环境变量（如需要）
7. 获取公开URL

---

## 🚂 方案四：Render（免费云平台）

**优点：** 免费、简单、支持自动部署

### 步骤：

1. 访问 [render.com](https://render.com)
2. 注册账号（可用GitHub登录）
3. 点击 "New +" → "Web Service"
4. 连接你的GitHub仓库
5. 配置：
   - **Name**: `nomad-city-selector`
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0`
6. 点击 "Create Web Service"
7. 等待部署完成

---

## 🖥️ 方案五：自建服务器（VPS）

### 1. 服务器要求
- Ubuntu 20.04+ 或 CentOS 7+
- Python 3.9+
- 至少1GB RAM

### 2. 安装步骤

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装Python和pip
sudo apt install python3 python3-pip -y

# 安装nginx（可选，用于反向代理）
sudo apt install nginx -y

# 克隆或上传代码到服务器
cd /var/www
git clone <your-repo-url> nomad-city-selector
cd nomad-city-selector

# 安装依赖
pip3 install -r requirements.txt

# 使用screen或tmux运行（保持后台运行）
screen -S streamlit
streamlit run app.py --server.port=8501 --server.address=0.0.0.0
# 按 Ctrl+A 然后 D 退出screen
```

### 3. 配置Nginx反向代理（可选）

创建 `/etc/nginx/sites-available/streamlit`：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/streamlit /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 4. 使用systemd服务（推荐）

创建 `/etc/systemd/system/streamlit.service`：

```ini
[Unit]
Description=Streamlit App
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/nomad-city-selector
ExecStart=/usr/bin/streamlit run app.py --server.port=8501 --server.address=0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl daemon-reload
sudo systemctl enable streamlit
sudo systemctl start streamlit
sudo systemctl status streamlit
```

---

## 🔒 安全建议

### 1. 添加访问密码（Streamlit）

创建 `.streamlit/config.toml`：

```toml
[server]
headless = true
enableCORS = false
enableXsrfProtection = true

[server.port]
port = 8501
```

### 2. 使用环境变量存储敏感信息

```python
import os
SECRET_KEY = os.getenv('SECRET_KEY', 'default-secret')
```

---

## 📊 各方案对比

| 方案 | 难度 | 成本 | 推荐度 | 适用场景 |
|------|------|------|--------|----------|
| Streamlit Cloud | ⭐ 简单 | 免费 | ⭐⭐⭐⭐⭐ | 个人项目、快速部署 |
| Railway | ⭐⭐ 中等 | 免费额度 | ⭐⭐⭐⭐ | 需要更多控制 |
| Render | ⭐⭐ 中等 | 免费 | ⭐⭐⭐⭐ | 简单云部署 |
| Docker | ⭐⭐⭐ 中等 | 服务器费用 | ⭐⭐⭐ | 已有服务器 |
| VPS自建 | ⭐⭐⭐⭐ 较难 | 服务器费用 | ⭐⭐ | 需要完全控制 |

---

## 🎯 推荐流程

**最快部署（5分钟）：**
1. 将代码推送到GitHub
2. 使用Streamlit Cloud部署
3. 分享链接

**最灵活部署：**
1. 使用Railway或Render
2. 配置自定义域名
3. 设置自动部署

---

## ❓ 常见问题

### Q: Streamlit Cloud部署失败？
A: 检查：
- `requirements.txt` 是否正确
- `app.py` 是否在根目录
- 所有依赖是否都在requirements.txt中

### Q: 如何更新应用？
A: 
- Streamlit Cloud: 推送代码到GitHub，自动重新部署
- 其他平台: 类似，推送代码触发重新部署

### Q: 如何添加自定义域名？
A: 
- Streamlit Cloud: 不支持自定义域名（免费版）
- Railway/Render: 在设置中添加自定义域名
- VPS: 配置DNS指向服务器IP

### Q: 应用访问慢？
A: 
- 使用CDN加速
- 选择离用户近的服务器区域
- 优化代码性能

---

## 📝 部署检查清单

- [ ] 代码已推送到GitHub
- [ ] `requirements.txt` 包含所有依赖
- [ ] 本地测试通过
- [ ] 选择部署平台
- [ ] 配置部署设置
- [ ] 测试公开访问
- [ ] 分享链接给用户

---

## 🎉 完成！

部署成功后，你的应用就可以被全世界访问了！

如有问题，请查看：
- [Streamlit文档](https://docs.streamlit.io/)
- [Streamlit Cloud文档](https://docs.streamlit.io/streamlit-community-cloud)
