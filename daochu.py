import os
import sys
from bs4 import BeautifulSoup
import markdownify

def convert_html_to_md(html_file_path, output_md_path):
    """
    核心转换函数：读取特定的 HTML 结构并输出为 Markdown
    """
    print("==================================================")
    print(f"🚀 启动解析引擎...\n📂 正在尝试读取文件路径:\n{html_file_path}")
    print("==================================================\n")
    
    # 【防御性编程】第一层拦截：检查目标文件是否真实存在于物理路径中
    if not os.path.exists(html_file_path):
        print(f"❌ 致命错误：在此路径下找不到名为 '{os.path.basename(html_file_path)}' 的文件。")
        print("💡 解决建议：请确保 HTML 文件与本 Python 脚本存放在同一个文件夹中，且文件名拼写完全一致。")
        return

    # 【防御性编程】第二层拦截：处理文件读取与编码异常
    try:
        # 强制使用 utf-8 编码读取，防止中文生僻字或特殊符号导致解码崩溃
        with open(html_file_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f, 'html.parser')
    except Exception as e:
        print(f"❌ 读取文件时发生底层系统错误: {e}")
        return

    # 【数据定位】在 DOM 树中寻找对话块节点
    # 注：此处的 class_ 字符串依赖于当前导出工具的默认规则。若未来导出格式变动，需调整此处。
    target_class = 'content-cell mdl-cell mdl-cell--6-col mdl-typography--body-1'
    cells = soup.find_all('div', class_=target_class)
    
    if not cells:
        print("⚠️ 警告：文件读取成功，但未能在 HTML 中匹配到任何有效的对话数据区块。")
        print("这可能是因为导出工具更新了页面底层结构，或者提供的并非标准的活动记录文件。")
        return

    success_count = 0
    print(f"🔍 成功检索到 {len(cells)} 个潜在的对话数据节点，开始逐一清洗与格式转换...\n")
    
    # 【数据清洗与写入】
    try:
        with open(output_md_path, 'w', encoding='utf-8') as f_out:
            # 写入 Markdown 文件的全局头部元数据
            f_out.write("# 个人智能对话活动归档库\n\n")
            f_out.write("> 本文档由自动化脚本从原生 HTML 提取、清洗，并重新格式化为 Markdown 语法。\n\n---\n\n")
            
            for idx, cell in enumerate(cells):
                contents = cell.contents
                
                # 结构校验：一个完整的记录单元至少包含 用户提问、时间换行符、AI回答 等数个子节点
                if len(contents) < 3:
                    continue
                
                try:
                    # 1. 提取用户提问 (Prompt)
                    # 原始 HTML 中通常带有 "Prompted " 的硬编码前缀和不间断空格(\xa0)，需要将其剥离
                    prompt_text = str(contents[0]).replace("Prompted\xa0", "").replace("Prompted ", "").strip()
                    
                    # 2. 提取交互时间戳
                    date_text = str(contents[2]).strip()
                    
                    # 3. 提取 AI 回答的富文本区域
                    # 索引 [4:] 囊括了该节点下剩余的所有 HTML 元素（即完整的回答结构）
                    response_html = "".join([str(c) for c in contents[4:]])
                    
                    # 4. 降维转换：将复杂的 HTML 逆向编译为纯文本 Markdown
                    # heading_style="ATX" 确保标题使用标准的 # 语法
                    response_md = markdownify.markdownify(response_html, heading_style="ATX").strip()
                    
                    # 5. 按照统一规范写入输出文件
                    f_out.write(f"## 🙋‍♂️ 提问: {prompt_text}\n")
                    f_out.write(f"> **时间**: {date_text}\n\n")
                    f_out.write(f"**🤖 回答**:\n\n{response_md}\n\n")
                    f_out.write("---\n\n")
                    
                    success_count += 1
                except Exception as e:
                    print(f"⚠️ 解析第 {idx + 1} 条记录时遭遇局部数据损坏或结构异常，已静默跳过。详细原因: {e}")
                    continue
                
        print("==================================================")
        print(f"✅ 知识库重构完美结束！")
        print(f"📊 统计：共成功提取并转换了 {success_count} 条高质量对话记录。")
        print(f"📁 最终成果文件已安全保存至:\n{output_md_path}")
        print("==================================================")
        
    except Exception as e:
         print(f"❌ 在将内容写入 Markdown 文件时发生 I/O 错误: {e}")

if __name__ == "__main__":
    # 【核心：动态绝对路径解析架构】
    # __file__ 获取当前脚本自身的路径
    # os.path.abspath 将其转化为绝对路径 (例如 C:\Users\xxx\script.py)
    # os.path.dirname 剔除文件名，获取脚本所在的父级目录 (例如 C:\Users\xxx)
    script_directory = os.path.dirname(os.path.abspath(__file__))
    
    # os.path.join 根据当前操作系统的特性（Windows为 \，Mac/Linux为 /），安全地拼接文件名
    input_file_name = os.path.join(script_directory, '我的活动记录.html')
    output_file_name = os.path.join(script_directory, 'Clean_History_Record.md')
    
    # 启动主程序
    convert_html_to_md(input_file_name, output_file_name)