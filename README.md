# 🗺️ INTP游牧选址交叉比对器：反内卷生存参数推演

一个基于Streamlit的交互式Web应用，帮助INTP人群选择最适合的游牧城市。

## ✨ 功能特点

- 🌡️ **气候抗熵增指数**：恒温、不潮湿得分高
- 🏥 **生命兜底基建**：离三甲近、物流快得分高
- 💰 **物价指数**：物价越低得分越高
- 🏠 **1500元租房防御力**：1500元能租到优质高层江景/山景的概率
- 🏔️ **风景指数**：风景越美得分越高

## 🚀 快速开始

### 本地运行

1. 克隆仓库
```bash
git clone <your-repo-url>
cd cyber
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 运行应用
```bash
streamlit run app.py
```

4. 在浏览器中打开 `http://localhost:8501`

## 📊 数据说明

- 包含50+个中国城市数据
- 所有得分基于客观指标计算
- 支持自定义权重筛选

## 🌐 在线访问

部署后访问：[你的部署URL]

## 📖 部署指南

详细部署说明请查看 [DEPLOY.md](DEPLOY.md)

## 🛠️ 技术栈

- **前端框架**: Streamlit
- **数据处理**: Pandas, NumPy
- **可视化**: Plotly
- **语言**: Python 3.9+

## 📝 文件说明

- `app.py` - 主应用文件
- `city_scores.py` - 城市得分计算逻辑
- `requirements.txt` - Python依赖包
- `DEPLOY.md` - 部署指南

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License
