@echo off
chcp 65001 >nul
title 上传到 GitHub（新项目通用）

REM ========== 使用前必改：改成你这次要上传的仓库信息 ==========
set GITHUB_USER=otto28
set REPO_NAME=nomad-city-selector
REM ========== 改上面两行即可 ==========

echo.
echo 当前设置：
echo   GitHub用户: %GITHUB_USER%
echo   仓库名: %REPO_NAME%
echo.
if "%GITHUB_USER%"=="你的GitHub用户名" (
    echo [错误] 请先右键编辑本文件，把 GITHUB_USER 和 REPO_NAME 改成你的信息！
    pause
    exit /b 1
)

echo [1/5] 初始化 Git...
git init
echo.

echo [2/5] 添加所有文件...
git add .
git status
echo.

echo [3/5] 提交...
git commit -m "deploy"
if errorlevel 1 (
    echo 没有新文件需要提交，或已提交过。继续推送...
)
echo.

echo [4/5] 设置远程仓库...
git remote remove origin 2>nul
git remote add origin https://github.com/%GITHUB_USER%/%REPO_NAME%.git
git branch -M main
echo.

echo [5/5] 推送到 GitHub...
echo 提示输入密码时，请粘贴你的 Personal Access Token（不是GitHub登录密码）
echo.
git push -u origin main

echo.
echo ========================================
echo 若上面推送成功，下一步：
echo 1. 打开 https://share.streamlit.io
echo 2. New app - 选仓库 %GITHUB_USER%/%REPO_NAME%
echo 3. Main file path 填 app.py（或你的主文件名）
echo 4. 点 Deploy
echo ========================================
pause
