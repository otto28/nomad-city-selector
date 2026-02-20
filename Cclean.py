import os
from pathlib import Path

def get_dir_size(path):
    """
    递归计算文件夹大小，处理权限错误
    """
    total_size = 0
    try:
        # 使用 scandir 替代 walk，速度更快
        with os.scandir(path) as it:
            for entry in it:
                try:
                    if entry.is_file():
                        total_size += entry.stat().st_size
                    elif entry.is_dir(follow_symlinks=False):
                        total_size += get_dir_size(entry.path)
                except (PermissionError, OSError):
                    # 遇到无法访问的文件/文件夹，跳过
                    continue
    except (PermissionError, OSError):
        return 0
    return total_size

def analyze_disk_usage(start_path="C:\\"):
    print(f"正在深度分析 {start_path} 的空间分布，可能需要 1-2 分钟...\n")
    
    disk_usage = []
    
    # 1. 扫描根目录下的文件 (比如 pagefile.sys)
    root_files_size = 0
    try:
        with os.scandir(start_path) as it:
            for entry in it:
                if entry.is_file():
                    try:
                        size = entry.stat().st_size
                        root_files_size += size
                        # 如果是巨大的系统文件，单独打印出来
                        if size > 1024 * 1024 * 1000: # > 1GB
                             print(f"[根目录大文件] {entry.name}: {size / (1024**3):.2f} GB")
                    except Exception:
                        pass
    except PermissionError:
        print("警告：没有权限扫描根目录文件，请尝试以管理员运行。")

    disk_usage.append(("C:\\ (根目录文件总和)", root_files_size))

    # 2. 扫描一级子文件夹 (Windows, Users, Program Files 等)
    try:
        with os.scandir(start_path) as it:
            for entry in it:
                if entry.is_dir(follow_symlinks=False):
                    # 排除特定系统挂载点以防循环，但通常扫描 C 盘没问题
                    dir_name = entry.name
                    print(f"正在计算: {dir_name} ...")
                    size = get_dir_size(entry.path)
                    disk_usage.append((entry.path, size))
    except Exception as e:
        print(f"扫描出错: {e}")

    # 排序
    disk_usage.sort(key=lambda x: x[1], reverse=True)
    
    return disk_usage

if __name__ == "__main__":
    usage_data = analyze_disk_usage("C:\\")
    
    print("\n" + "="*50)
    print("【C盘空间分布报告】")
    print("="*50)
    
    total_scanned = 0
    for path, size in usage_data:
        gb_size = size / (1024**3)
        total_scanned += gb_size
        if gb_size > 0.1: # 只显示大于 100MB 的文件夹
            print(f"{gb_size:6.2f} GB  ->  {path}")
            
    print("-" * 50)
    print(f"本次扫描统计到的总空间: {total_scanned:.2f} GB")
    print("(注：如果此数值仍远小于实际占用，说明有系统级隐藏文件（如系统还原点）无法被Python读取)")