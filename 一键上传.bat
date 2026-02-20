@echo off
chcp 65001 >nul
echo ========================================
echo    INTP游牧选址交叉比对器 - 一键上传脚本
echo ========================================
echo.

echo [步骤1] 检查文件...
if not exist "app.py" (
    echo ❌ 错误：找不到 app.py 文件
    pause
    exit /b 1
)
if not exist "city_scores.py" (
    echo ❌ 错误：找不到 city_scores.py 文件
    pause
    exit /b 1
)
if not exist "requirements.txt" (
    echo ❌ 错误：找不到 requirements.txt 文件
    pause
    exit /b 1
)
echo ✅ 文件检查通过
echo.

echo [步骤2] 初始化 Git...
git init
echo.

echo [步骤3] 添加文件...
git add app.py city_scores.py requirements.txt
if exist "README.md" git add README.md
if exist "DEPLOY.md" git add DEPLOY.md
echo ✅ 文件已添加
echo.

echo [步骤4] 提交文件...
git commit -m "准备部署到Streamlit Cloud"
echo.

echo ========================================
echo ✅ 本地准备完成！
echo.
echo 📝 接下来需要：
echo    1. 在GitHub创建仓库
echo    2. 运行以下命令连接GitHub：
echo.
echo    git remote add origin https://github.com/你的用户名/仓库名.git
echo    git branch -M main
echo    git push -u origin main
echo.
echo    3. 访问 https://share.streamlit.io 部署
echo.
echo 📖 详细步骤请查看：新手部署教程.md
echo ========================================
pause
