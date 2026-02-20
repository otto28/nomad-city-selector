import sys
import os
import time
import subprocess
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QPushButton, QTextEdit, 
                             QFileDialog, QTabWidget, QSpinBox, QMessageBox, QProgressBar, QCheckBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QIcon

# === 核心库导入 ===
from moviepy import VideoFileClip
# 🔴 修复点 1：使用 imageio_ffmpeg 直接获取路径，不再依赖 moviepy.config
import imageio_ffmpeg 

# === 工作线程：后台处理 ===
class VideoWorker(QThread):
    log_signal = pyqtSignal(str)    # 发送日志
    finish_signal = pyqtSignal()    # 任务结束
    
    def __init__(self, mode, file_path, fast_mode=False, **kwargs):
        super().__init__()
        self.mode = mode          # 'cut' 或 'split'
        self.file_path = file_path
        self.fast_mode = fast_mode
        self.kwargs = kwargs

    def run(self):
        try:
            self.log_signal.emit(f"⏳ 正在加载视频信息: {os.path.basename(self.file_path)}...")
            
            # 🔴 修复点 2：直接获取 ffmpeg.exe 绝对路径
            ffmpeg_binary = imageio_ffmpeg.get_ffmpeg_exe()
            
            # 2. 获取视频总时长
            with VideoFileClip(self.file_path) as video:
                total_duration = video.duration
            
            dir_name = os.path.dirname(self.file_path)
            file_name = os.path.basename(self.file_path)
            name, ext = os.path.splitext(file_name)

            # ==========================
            # 模式 1: 精准剪切 (Cut)
            # ==========================
            if self.mode == 'cut':
                start = self.kwargs.get('start', 0)
                end = self.kwargs.get('end', total_duration)
                
                if end > total_duration: end = total_duration
                if start >= end:
                    self.log_signal.emit("❌ 错误：开始时间必须小于结束时间")
                    return

                output_path = os.path.join(dir_name, f"{name}_cut_{int(start)}-{int(end)}{ext}")
                self.log_signal.emit(f"✂️ 正在剪切: {start}s -> {end}s (极速模式: {'开启' if self.fast_mode else '关闭'})")
                
                if self.fast_mode:
                    # ⚡ 极速模式：调用 FFmpeg 直接流复制
                    duration = end - start
                    cmd = [
                        ffmpeg_binary, "-y",
                        "-ss", str(start),    # 关键：放在 -i 前面，极速定位
                        "-i", self.file_path,
                        "-t", str(duration),  # 持续时间
                        "-c", "copy",         # 核心：流复制，不转码
                        "-map", "0",          # 保留所有轨道
                        output_path
                    ]
                    # 调用命令行
                    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                else:
                    # 🐢 精准模式：MoviePy 重编码
                    with VideoFileClip(self.file_path) as video:
                        sub = video.subclipped(start, end)
                        sub.write_videofile(output_path, codec="libx264", audio_codec="aac", preset='ultrafast', logger=None)
                
                self.log_signal.emit(f"✅ 保存成功: {output_path}")

            # ==========================
            # 模式 2: 等分切片 (Split)
            # ==========================
            elif self.mode == 'split':
                parts = self.kwargs.get('parts', 2)
                part_duration = total_duration / parts
                
                self.log_signal.emit(f"🔪 正在切分为 {parts} 段 (极速模式: {'开启' if self.fast_mode else '关闭'})")

                for i in range(parts):
                    t_start = i * part_duration
                    current_duration = part_duration
                    if i == parts - 1:
                        current_duration = total_duration - t_start 

                    output_path = os.path.join(dir_name, f"{name}_part{i+1}{ext}")
                    self.log_signal.emit(f"   -> 处理第 {i+1}/{parts} 段...")
                    
                    if self.fast_mode:
                        # ⚡ 极速模式
                        cmd = [
                            ffmpeg_binary, "-y",
                            "-ss", str(t_start),
                            "-i", self.file_path,
                            "-t", str(current_duration),
                            "-c", "copy",
                            "-map", "0",
                            output_path
                        ]
                        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                    else:
                        # 🐢 精准模式
                        t_end = t_start + current_duration
                        with VideoFileClip(self.file_path) as video:
                            sub = video.subclipped(t_start, t_end)
                            sub.write_videofile(output_path, codec="libx264", audio_codec="aac", preset='ultrafast', logger=None)
                
                self.log_signal.emit(f"✅ 所有分段处理完成！")
            
        except subprocess.CalledProcessError as e:
            self.log_signal.emit(f"❌ FFmpeg 底层报错: 视频编码可能不兼容流复制，请取消勾选极速模式重试。")
        except Exception as e:
            self.log_signal.emit(f"❌ 发生未知错误: {str(e)}")
        finally:
            self.finish_signal.emit()

# === 主界面 ===
class VideoSlicerApp(QWidget):
    def __init__(self):
        super().__init__()
        self.video_path = ""
        self.initUI()

    def initUI(self):
        self.setWindowTitle('VideoSlicer Pro - 视频切割神器')
        self.resize(600, 520)
        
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
            QCheckBox { spacing: 8px; color: #fab1a0; font-weight: bold; }
            QCheckBox::indicator { width: 18px; height: 18px; }
        """)

        layout = QVBoxLayout()

        # 1. 顶部
        file_layout = QHBoxLayout()
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("请选择要处理的视频文件 (.mp4, .mkv, .mov...)")
        self.path_input.setReadOnly(True)
        btn_select = QPushButton("📂 选择视频")
        btn_select.setObjectName("btn_file")
        btn_select.clicked.connect(self.select_file)
        file_layout.addWidget(self.path_input)
        file_layout.addWidget(btn_select)
        layout.addLayout(file_layout)

        # 2. 选项
        opt_layout = QHBoxLayout()
        self.chk_fast = QCheckBox("⚡ 极速模式 (Stream Copy)")
        self.chk_fast.setChecked(True)
        self.chk_fast.setToolTip("开启后直接复制视频流，不重编码，速度极快！但剪切点可能在关键帧附近有微小误差。")
        opt_layout.addWidget(self.chk_fast)
        opt_layout.addStretch()
        layout.addLayout(opt_layout)

        # 3. 选项卡
        self.tabs = QTabWidget()
        self.tab_cut = QWidget()
        self.init_cut_tab()
        self.tabs.addTab(self.tab_cut, "✂️ 提取片段")
        
        self.tab_split = QWidget()
        self.init_split_tab()
        self.tabs.addTab(self.tab_split, "🔪 等分切片")
        layout.addWidget(self.tabs)

        # 4. 日志
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        layout.addWidget(self.log_box)

        self.setLayout(layout)
        self.show()

    def init_cut_tab(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        
        tip = QLabel("请输入时间点 (支持纯秒数如 90，或时间戳如 00:01:30)")
        tip.setStyleSheet("color: #b2bec3; font-size: 12px;")
        layout.addWidget(tip)

        form_layout = QHBoxLayout()
        self.input_start = QLineEdit("0")
        self.input_start.setPlaceholderText("开始时间")
        self.input_end = QLineEdit("10")
        self.input_end.setPlaceholderText("结束时间")
        form_layout.addWidget(QLabel("Start:"))
        form_layout.addWidget(self.input_start)
        form_layout.addWidget(QLabel("End:"))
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

    def select_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, '选择视频', '', 'Video files (*.mp4 *.avi *.mov *.mkv *.flv)')
        if fname:
            self.video_path = fname
            self.path_input.setText(fname)
            self.log_box.append(f"📂 已选中: {fname}")

    def parse_time(self, time_str):
        try:
            if ":" in time_str:
                parts = time_str.split(":")
                if len(parts) == 2: return int(parts[0]) * 60 + int(parts[1])
                elif len(parts) == 3: return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            return float(time_str)
        except: return -1

    def run_cut(self):
        if not self.video_path: return QMessageBox.warning(self, "提示", "请先选择视频")
        start = self.parse_time(self.input_start.text())
        end = self.parse_time(self.input_end.text())
        if start < 0 or end < 0: return QMessageBox.warning(self, "错误", "时间格式不正确")
        
        self.start_thread('cut', start=start, end=end)

    def run_split(self):
        if not self.video_path: return QMessageBox.warning(self, "提示", "请先选择视频")
        self.start_thread('split', parts=self.spin_parts.value())

    def start_thread(self, mode, **kwargs):
        self.tabs.setEnabled(False)
        self.log_box.clear()
        is_fast = self.chk_fast.isChecked()
        
        self.worker = VideoWorker(mode, self.video_path, fast_mode=is_fast, **kwargs)
        self.worker.log_signal.connect(self.update_log)
        self.worker.finish_signal.connect(self.on_finished)
        self.worker.start()

    def update_log(self, text):
        self.log_box.append(text)
        cursor = self.log_box.textCursor()
        cursor.movePosition(cursor.End)
        self.log_box.setTextCursor(cursor)

    def on_finished(self):
        self.tabs.setEnabled(True)
        self.log_box.append("-" * 30)
        self.log_box.append("🏁 任务完成！")
        QMessageBox.information(self, "完成", "视频处理已完成！\n保存在原文件夹下。")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    gui = VideoSlicerApp()
    sys.exit(app.exec_())