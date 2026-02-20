import sys
import os
import time
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QPushButton, QTextEdit, 
                             QFileDialog, QTabWidget, QSpinBox, QMessageBox, QProgressBar)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QIcon
# ✅ 新版写法 (Python 3.12+ 必须用这个)
from moviepy import VideoFileClip

# === 工作线程：在后台处理视频，防止界面卡死 ===
# === 工作线程：在后台处理视频，防止界面卡死 ===
class VideoWorker(QThread):
    log_signal = pyqtSignal(str)    # 发送日志
    finish_signal = pyqtSignal()    # 任务结束
    
    def __init__(self, mode, file_path, **kwargs):
        super().__init__()
        self.mode = mode  # 'cut' 或 'split'
        self.file_path = file_path
        self.kwargs = kwargs

    def run(self):
        try:
            self.log_signal.emit(f"⏳ 正在加载视频: {os.path.basename(self.file_path)}...")
            # 加载视频
            video = VideoFileClip(self.file_path)
            total_duration = video.duration
            
            dir_name = os.path.dirname(self.file_path)
            file_name = os.path.basename(self.file_path)
            name, ext = os.path.splitext(file_name)

            # === 模式 1: 精准剪切 ===
            if self.mode == 'cut':
                start = self.kwargs.get('start', 0)
                end = self.kwargs.get('end', total_duration)
                
                if end > total_duration: end = total_duration
                if start >= end:
                    self.log_signal.emit("❌ 错误：开始时间必须小于结束时间")
                    return

                output_path = os.path.join(dir_name, f"{name}_cut_{int(start)}-{int(end)}{ext}")
                self.log_signal.emit(f"✂️ 正在剪切: {start}s -> {end}s")
                
                # 🔴 修复点 1: subclip -> subclipped
                sub_clip = video.subclipped(start, end)
                sub_clip.write_videofile(output_path, codec="libx264", audio_codec="aac", logger=None)
                
                self.log_signal.emit(f"✅ 保存成功: {output_path}")

            # === 模式 2: 等分切片 ===
            elif self.mode == 'split':
                parts = self.kwargs.get('parts', 2)
                part_duration = total_duration / parts
                
                self.log_signal.emit(f"🔪 正在将视频切分为 {parts} 段，每段约 {part_duration:.2f} 秒")

                for i in range(parts):
                    t_start = i * part_duration
                    t_end = (i + 1) * part_duration
                    if i == parts - 1: t_end = total_duration 
                    
                    output_path = os.path.join(dir_name, f"{name}_part{i+1}{ext}")
                    self.log_signal.emit(f"   -> 正在处理第 {i+1}/{parts} 段...")
                    
                    # 🔴 修复点 2: subclip -> subclipped
                    sub_clip = video.subclipped(t_start, t_end)
                    sub_clip.write_videofile(output_path, codec="libx264", audio_codec="aac", logger=None)
                
                self.log_signal.emit(f"✅ 所有分段处理完成！")

            video.close()
            
        except Exception as e:
            self.log_signal.emit(f"❌ 发生错误: {str(e)}")
        finally:
            self.finish_signal.emit()

# === 主界面 ===
class VideoSlicerApp(QWidget):
    def __init__(self):
        super().__init__()
        self.video_path = ""
        self.initUI()

    def initUI(self):
        self.setWindowTitle('VideoSlicer - 视频手术刀')
        self.resize(600, 450)
        
        # 样式美化
        self.setStyleSheet("""
            QWidget { background-color: #2d3436; color: white; font-family: 'Segoe UI'; font-size: 14px; }
            QLineEdit, QSpinBox { background-color: #353b48; border: 1px solid #555; padding: 5px; color: #dfe6e9; border-radius: 4px; }
            QPushButton { background-color: #0984e3; color: white; border: none; padding: 8px 15px; border-radius: 4px; font-weight: bold; }
            QPushButton:hover { background-color: #74b9ff; }
            QPushButton#btn_file { background-color: #636e72; }
            QTabWidget::pane { border: 1px solid #444; }
            QTabBar::tab { background: #353b48; padding: 8px 20px; color: #b2bec3; }
            QTabBar::tab:selected { background: #2d3436; color: white; border-top: 2px solid #0984e3; }
            QTextEdit { background-color: #1e272e; border: 1px solid #333; color: #00cec9; font-family: Consolas; font-size: 12px; }
        """)

        layout = QVBoxLayout()

        # 1. 顶部：文件选择
        file_layout = QHBoxLayout()
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("请选择要处理的视频文件 (.mp4, .avi, .mov...)")
        self.path_input.setReadOnly(True)
        
        btn_select = QPushButton("📂 选择视频")
        btn_select.setObjectName("btn_file")
        btn_select.clicked.connect(self.select_file)
        
        file_layout.addWidget(self.path_input)
        file_layout.addWidget(btn_select)
        layout.addLayout(file_layout)

        # 2. 中间：功能选项卡
        self.tabs = QTabWidget()
        
        # Tab 1: 剪切
        self.tab_cut = QWidget()
        self.init_cut_tab()
        self.tabs.addTab(self.tab_cut, "✂️ 提取片段")
        
        # Tab 2: 分割
        self.tab_split = QWidget()
        self.init_split_tab()
        self.tabs.addTab(self.tab_split, "🔪 等分切片")
        
        layout.addWidget(self.tabs)

        # 3. 底部：日志输出
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        layout.addWidget(self.log_box)

        self.setLayout(layout)
        self.show()

    def init_cut_tab(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        tip = QLabel("请输入时间点 (格式：秒，或者 HH:MM:SS)")
        tip.setStyleSheet("color: #b2bec3; font-size: 12px;")
        layout.addWidget(tip)

        form_layout = QHBoxLayout()
        
        self.input_start = QLineEdit("0")
        self.input_start.setPlaceholderText("开始 (如 0 或 00:01:30)")
        
        self.input_end = QLineEdit("10")
        self.input_end.setPlaceholderText("结束 (如 60 或 00:02:00)")
        
        form_layout.addWidget(QLabel("开始时间:"))
        form_layout.addWidget(self.input_start)
        form_layout.addWidget(QLabel("结束时间:"))
        form_layout.addWidget(self.input_end)
        layout.addLayout(form_layout)
        
        btn_run = QPushButton("▶ 开始剪切")
        btn_run.setFixedHeight(40)
        btn_run.clicked.connect(self.run_cut)
        layout.addWidget(btn_run)
        
        layout.addStretch()
        self.tab_cut.setLayout(layout)

    def init_split_tab(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        form_layout = QHBoxLayout()
        self.spin_parts = QSpinBox()
        self.spin_parts.setRange(2, 50)
        self.spin_parts.setValue(2)
        
        form_layout.addWidget(QLabel("将视频平均切分为:"))
        form_layout.addWidget(self.spin_parts)
        form_layout.addWidget(QLabel("段"))
        layout.addLayout(form_layout)
        
        btn_run = QPushButton("▶ 开始分割")
        btn_run.setFixedHeight(40)
        btn_run.clicked.connect(self.run_split)
        layout.addWidget(btn_run)
        
        layout.addStretch()
        self.tab_split.setLayout(layout)

    # === 逻辑处理 ===
    def select_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, '选择视频', '', 'Video files (*.mp4 *.avi *.mov *.mkv)')
        if fname:
            self.video_path = fname
            self.path_input.setText(fname)
            self.log_box.append(f"📂 已选中: {fname}")

    def parse_time(self, time_str):
        """将 00:01:30 或 90 解析为秒数"""
        try:
            if ":" in time_str:
                parts = time_str.split(":")
                if len(parts) == 2: # MM:SS
                    return int(parts[0]) * 60 + int(parts[1])
                elif len(parts) == 3: # HH:MM:SS
                    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            return float(time_str)
        except:
            return -1

    def run_cut(self):
        if not self.video_path:
            QMessageBox.warning(self, "提示", "请先选择视频文件")
            return
        
        s_str = self.input_start.text()
        e_str = self.input_end.text()
        
        start = self.parse_time(s_str)
        end = self.parse_time(e_str)
        
        if start < 0 or end < 0:
            QMessageBox.warning(self, "错误", "时间格式不正确！\n请输入纯数字(秒) 或 HH:MM:SS")
            return

        self.start_thread('cut', start=start, end=end)

    def run_split(self):
        if not self.video_path:
            QMessageBox.warning(self, "提示", "请先选择视频文件")
            return
        
        parts = self.spin_parts.value()
        self.start_thread('split', parts=parts)

    def start_thread(self, mode, **kwargs):
        self.tabs.setEnabled(False) # 锁定界面
        self.log_box.clear()
        
        self.worker = VideoWorker(mode, self.video_path, **kwargs)
        self.worker.log_signal.connect(self.update_log)
        self.worker.finish_signal.connect(self.on_finished)
        self.worker.start()

    def update_log(self, text):
        self.log_box.append(text)
        # 自动滚动到底部
        cursor = self.log_box.textCursor()
        cursor.movePosition(cursor.End)
        self.log_box.setTextCursor(cursor)

    def on_finished(self):
        self.tabs.setEnabled(True)
        self.log_box.append("-" * 30)
        self.log_box.append("🏁 任务完成！")
        QMessageBox.information(self, "完成", "视频处理已完成！\n文件保存在原视频同级目录。")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    gui = VideoSlicerApp()
    sys.exit(app.exec_())