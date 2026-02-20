#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
部署前检查脚本
检查所有必需文件是否存在
"""

import os
import sys

def check_file_exists(filepath, description):
    """检查文件是否存在"""
    if os.path.exists(filepath):
        print(f"✅ {description}: {filepath}")
        return True
    else:
        print(f"❌ {description}: {filepath} (缺失)")
        return False

def main():
    print("🔍 检查部署文件...")
    print("=" * 50)
    
    required_files = [
        ("app.py", "主应用文件"),
        ("city_scores.py", "计算逻辑模块"),
        ("requirements.txt", "依赖包列表"),
    ]
    
    optional_files = [
        ("README.md", "说明文档"),
        ("DEPLOY.md", "部署指南"),
        (".streamlit/config.toml", "Streamlit配置"),
    ]
    
    all_ok = True
    
    print("\n📋 必需文件:")
    for filepath, desc in required_files:
        if not check_file_exists(filepath, desc):
            all_ok = False
    
    print("\n📋 可选文件:")
    for filepath, desc in optional_files:
        check_file_exists(filepath, desc)
    
    print("\n" + "=" * 50)
    
    if all_ok:
        print("✅ 所有必需文件检查通过！")
        print("\n📝 下一步:")
        print("1. 将代码推送到GitHub")
        print("2. 访问 https://share.streamlit.io")
        print("3. 连接GitHub仓库并部署")
        print("\n详细步骤请查看 DEPLOY.md")
        return 0
    else:
        print("❌ 部分必需文件缺失，请检查后重试")
        return 1

if __name__ == "__main__":
    sys.exit(main())
