import os
import shutil
import subprocess

def clean_by_shutil(name, path):
    """物理清理文件夹内容"""
    if os.path.exists(path):
        try:
            # 删除整个目录并重建
            shutil.rmtree(path)
            os.makedirs(path)
            print(f"[√] 已排空: {name}")
        except Exception:
            print(f"[!] 跳过: {name} (文件可能正在被使用)")

def run_cmd(name, cmd):
    """执行命令清理"""
    try:
        subprocess.run(cmd, shell=True, check=True, capture_output=True)
        print(f"[√] 已执行: {name}")
    except Exception:
        print(f"[?] 失败: {name} (可能环境未安装)")

def main():
    user = os.environ.get('USERPROFILE')
    
    print("=== 开始 C 盘常规巡检与清理 ===\n")

    # 1. 开发者缓存 (回血大头)
    run_cmd("pip 缓存清理", "pip cache purge")
    run_cmd("npm 缓存清理", "npm cache clean --force")

    # 2. 应用垃圾路径清单
    garbage_map = {
        "用户临时文件": rf"{user}\AppData\Local\Temp",
        "Edge 浏览器缓存": rf"{user}\AppData\Local\Microsoft\Edge\User Data\Default\Cache",
        "微信小程序插件": rf"{user}\AppData\Roaming\Tencent\WeChat\XPlugin\Plugins\RadiumWMPF",
        "钉钉更新包": rf"{user}\AppData\Roaming\DingTalk\main_new_update",
        "T2GP 游戏日志": rf"{user}\AppData\Local\T2GP Launcher\logs",
        "系统临时目录": r"C:\Windows\Temp"
    }

    for name, path in garbage_map.items():
        clean_by_shutil(name, path)

    print("\n" + "="*30)
    print(f"清理完成！当前 C 盘状态已优化。")
    print("="*30)

if __name__ == "__main__":
    # 建议以管理员身份运行此 Python 脚本
    main()