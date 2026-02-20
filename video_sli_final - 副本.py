import sys
import os
import subprocess
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QPushButton, QTextEdit, 
                             QFileDialog, QInputDialog, QMessageBox, 
                             QSlider, QStyle, QCheckBox, QFrame)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtMultimediaWidgets import QVideoWidget

# === 核心库导入 ===
from moviepy.video.io.VideoFileClip import VideoFileClip
import imageio_ffmpeg

# ==========================================
# 1. 后台工作线程 (保持不变)
# ==========================================
class VideoWorker(QThread):
    log_signal = pyqtSignal(str)
    finish_signal = pyqtSignal()
    
    def __init__(self, mode, file_path, fast_mode=False, **kwargs):
        super().__init__()
        self.mode = mode
        self.file_path = file_path
        self.fast_mode = fast_mode
        self.kwargs = kwargs

    def run(self):
        try:
            ffmpeg_binary = imageio_ffmpeg.get_ffmpeg_exe()
            
            # 获取时长
            with VideoFileClip(self.file_path) as video:
                total_duration = video.duration
            
            dir_name = os.path.dirname(self.file_path)
            file_name = os.path.basename(self.file_path)
            name, ext = os.path.splitext(file_name)

            # --- 模式: 剪切 ---
            if self.mode == 'cut':
                start = self.kwargs.get('start', 0)
                end = self.kwargs.get('end', total_duration)
                
                output_path = os.path.join(dir_name, f"{name}_cut_{int(start)}-{int(end)}{ext}")
                self.log_signal.emit(f"✂️ 开始剪辑: {start:.2f}s -> {end:.2f}s")
                
                if self.fast_mode:
                    duration = end - start
                    cmd = [ffmpeg_binary, "-y", "-ss", str(start), "-i", self.file_path, 
                           "-t", str(duration), "-c", "copy", "-map", "0", output_path]
                    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                else:
                    with VideoFileClip(self.file_path) as video:
                        sub = video.subclipped(start, end)
                        sub.write_videofile(output_path, codec="libx264", audio_codec="aac", preset='ultrafast', logger=None)
                
                self.log_signal.emit(f"✅ 成功: {output_path}")

            # --- 模式: 等分 ---
            elif self.mode == 'split':
                parts = self.kwargs.get('parts', 2)
                part_duration = total_duration / parts
                self.log_signal.emit(f"🔪 切分为 {parts} 段...")

                for i in range(parts):
                    t_start = i * part_duration
                    cur_dur = part_duration
                    if i == parts - 1: cur_dur = total_duration - t_start
                    
                    output_path = os.path.join(dir_name, f"{name}_part{i+1}{ext}")
                    self.log_signal.emit(f"   -> 第 {i+1} 段...")
                    
                    if self.fast_mode:
                        cmd = [ffmpeg_binary, "-y", "-ss", str(t_start), "-i", self.file_path,
                               "-t", str(cur_dur), "-c", "copy", "-map", "0", output_path]
                        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                    else:
                        t_end = t_start + cur_dur
                        with VideoFileClip(self.file_path) as video:
                            sub = video.subclipped(t_start, t_end)
                            sub.write_videofile(output_path, codec="libx264", audio_codec="aac", preset='ultrafast', logger=None)
                
                self.log_signal.emit("✅ 分割完成！")

        except Exception as e:
            self.log_signal.emit(f"❌ 错误: {str(e)}")
        finally:
            self.finish_signal.emit()

# ==========================================
# 2. 主界面 (增加拖拽与关闭功能)
# ==========================================
class VideoSlicerUltra(QWidget):
    def __init__(self):
        super().__init__()
        self.video_path = ""
        self.duration_ms = 0
        self.start_point = 0.0
        self.end_point = 0.0
        self.initUI()

    def initUI(self):
        self.setWindowTitle('VideoSlicer Ultra - 拖拽 & 增强版')
        self.resize(900, 700)
        
        # [新增] 开启拖拽支持
        self.setAcceptDrops(True)
        
        self.setStyleSheet("""
            QWidget { background-color: #2d3436; color: white; font-family: 'Microsoft YaHei UI', sans-serif; }
            QFrame#VideoArea { background-color: black; border: 2px solid #444; }
            QPushButton { background-color: #636e72; border: none; padding: 8px; border-radius: 4px; font-weight: bold; }
            QPushButton:hover { background-color: #b2bec3; color: black; }
            QPushButton:disabled { background-color: #353b48; color: #7f8c8d; }
            QPushButton#ActionBtn { background-color: #0984e3; color: white; font-size: 14px; }
            QPushButton#ActionBtn:hover { background-color: #74b9ff; }
            QPushButton#CloseBtn { background-color: #d63031; color: white; }
            QPushButton#CloseBtn:hover { background-color: #ff7675; }
            QSlider::groove:horizontal { height: 6px; background: #636e72; border-radius: 3px; }
            QSlider::handle:horizontal { width: 16px; margin: -5px 0; border-radius: 8px; background: #00cec9; }
            QLineEdit { background-color: #353b48; border: 1px solid #555; padding: 4px; color: #dfe6e9; }
        """)

        # === 主布局 ===
        main_layout = QVBoxLayout()
        
        # 1. 顶部：视频预览区
        self.video_frame = QFrame()
        self.video_frame.setObjectName("VideoArea")
        self.video_frame.setMinimumHeight(400)
        video_layout = QVBoxLayout(self.video_frame)
        video_layout.setContentsMargins(0,0,0,0)
        
        self.video_widget = QVideoWidget()
        video_layout.addWidget(self.video_widget)
        
        self.player = QMediaPlayer(None, QMediaPlayer.VideoSurface)
        self.player.setVideoOutput(self.video_widget)
        self.player.durationChanged.connect(self.media_duration_changed)
        self.player.positionChanged.connect(self.media_position_changed)
        self.player.error.connect(self.handle_errors)

        main_layout.addWidget(self.video_frame)

        # 2. 播放控制条
        control_layout = QHBoxLayout()
        
        self.btn_play = QPushButton()
        self.btn_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.btn_play.clicked.connect(self.toggle_play)
        self.btn_play.setEnabled(False)
        
        self.lbl_current = QLabel("00:00")
        self.slider = QSlider(Qt.Horizontal)
        self.slider.sliderMoved.connect(self.set_position)
        self.slider.sliderPressed.connect(self.player.pause)
        self.slider.sliderReleased.connect(self.player.play)
        self.lbl_total = QLabel("00:00")

        control_layout.addWidget(self.btn_play)
        control_layout.addWidget(self.lbl_current)
        control_layout.addWidget(self.slider)
        control_layout.addWidget(self.lbl_total)
        main_layout.addLayout(control_layout)

        # 3. 剪辑控制区
        edit_layout = QHBoxLayout()
        edit_layout.setContentsMargins(0, 10, 0, 10)
        
        # 左侧：文件操作
        self.btn_file = QPushButton("📂 打开视频")
        self.btn_file.clicked.connect(self.select_file)
        edit_layout.addWidget(self.btn_file)
        
        # [新增] 关闭视频按钮
        self.btn_close = QPushButton("✖ 关闭视频")
        self.btn_close.setObjectName("CloseBtn")
        self.btn_close.clicked.connect(self.close_video)
        self.btn_close.setEnabled(False) # 初始不可用
        edit_layout.addWidget(self.btn_close)
        
        edit_layout.addStretch()

        # 中间：打点按钮
        self.btn_set_start = QPushButton("🚩 设为起点 (In)")
        self.btn_set_start.clicked.connect(self.set_mark_in)
        self.btn_set_start.setStyleSheet("color: #fab1a0;")
        
        self.input_start = QLineEdit("0.0")
        self.input_start.setFixedWidth(60)
        self.input_start.setAlignment(Qt.AlignCenter)
        
        edit_layout.addWidget(self.btn_set_start)
        edit_layout.addWidget(self.input_start)
        
        edit_layout.addWidget(QLabel("  ➜  "))
        
        self.input_end = QLineEdit("0.0")
        self.input_end.setFixedWidth(60)
        self.input_end.setAlignment(Qt.AlignCenter)
        
        self.btn_set_end = QPushButton("🏁 设为终点 (Out)")
        self.btn_set_end.clicked.connect(self.set_mark_out)
        self.btn_set_end.setStyleSheet("color: #fab1a0;")
        
        edit_layout.addWidget(self.input_end)
        edit_layout.addWidget(self.btn_set_end)
        
        edit_layout.addStretch()
        
        # 右侧：极速模式开关
        self.chk_fast = QCheckBox("⚡ 极速模式")
        self.chk_fast.setChecked(True)
        self.chk_fast.setToolTip("使用流复制技术，秒切，不重编码")
        edit_layout.addWidget(self.chk_fast)

        main_layout.addLayout(edit_layout)

        # 4. 底部大按钮和日志
        action_layout = QHBoxLayout()
        
        self.btn_cut = QPushButton("✂️ 执行剪切")
        self.btn_cut.setObjectName("ActionBtn")
        self.btn_cut.setMinimumHeight(40)
        self.btn_cut.clicked.connect(self.run_cut)
        self.btn_cut.setEnabled(False) # 没加载视频时不可用
        
        self.btn_split = QPushButton("🔪 分割模式")
        self.btn_split.setMinimumHeight(40)
        self.btn_split.clicked.connect(self.toggle_split_mode)
        self.btn_split.setEnabled(False) # 没加载视频时不可用
        
        action_layout.addWidget(self.btn_cut)
        action_layout.addWidget(self.btn_split)
        main_layout.addLayout(action_layout)

        self.log_box = QTextEdit()
        self.log_box.setMaximumHeight(100)
        self.log_box.setReadOnly(True)
        self.log_box.setStyleSheet("border: 1px solid #444; font-size: 12px; color: #aaa;")
        main_layout.addWidget(self.log_box)

        self.setLayout(main_layout)
        self.show()

    # === [新增] 拖拽事件处理 ===
    def dragEnterEvent(self, event):
        """当文件拖入窗口时触发"""
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        """当文件在窗口松开时触发"""
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        if files:
            file_path = files[0]
            # 简单检查后缀
            ext = os.path.splitext(file_path)[1].lower()
            if ext in ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']:
                self.load_video(file_path)
            else:
                self.log(f"❌ 不支持的文件格式: {ext}")

    # === 逻辑处理 ===

    def select_file(self):
        """打开文件对话框"""
        fname, _ = QFileDialog.getOpenFileName(self, '选择视频', '', 'Video (*.mp4 *.avi *.mov *.mkv *.wmv)')
        if fname:
            self.load_video(fname)

    def load_video(self, file_path):
        """[重构] 统一加载视频的逻辑"""
        self.video_path = file_path
        self.log(f"📂 加载视频: {file_path}")
        
        # 加载到播放器
        self.player.setMedia(QMediaContent(QUrl.fromLocalFile(file_path)))
        self.btn_play.setEnabled(True)
        self.player.play() # 自动播放一下以加载元数据
        self.player.pause()
        
        # 启用相关按钮
        self.btn_close.setEnabled(True)
        self.btn_cut.setEnabled(True)
        self.btn_split.setEnabled(True)

    def close_video(self):
        """[新增] 关闭当前视频，重置状态"""
        self.player.stop()
        self.player.setMedia(QMediaContent()) # 清空媒体源
        self.video_path = ""
        
        # 重置UI
        self.lbl_current.setText("00:00")
        self.lbl_total.setText("00:00")
        self.slider.setValue(0)
        self.slider.setRange(0, 0)
        self.input_start.setText("0.0")
        self.input_end.setText("0.0")
        
        # 禁用按钮
        self.btn_play.setEnabled(False)
        self.btn_close.setEnabled(False)
        self.btn_cut.setEnabled(False)
        self.btn_split.setEnabled(False)
        self.btn_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        
        self.log("🚫 视频已关闭，请加载新视频...")
        self.update() # 刷新界面

    def toggle_play(self):
        if self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()
            self.btn_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        else:
            self.player.play()
            self.btn_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))

    def media_duration_changed(self, duration):
        """视频加载完毕，获取总时长(ms)"""
        self.duration_ms = duration
        self.slider.setRange(0, duration)
        
        total_sec = duration // 1000
        m, s = divmod(total_sec, 60)
        self.lbl_total.setText(f"{m:02d}:{s:02d}")
        
        # 默认结束时间设为总时长
        self.end_point = total_sec
        self.input_end.setText(str(total_sec))

    def media_position_changed(self, position):
        if not self.slider.isSliderDown():
            self.slider.setValue(position)
        
        cur_sec = position // 1000
        m, s = divmod(cur_sec, 60)
        self.lbl_current.setText(f"{m:02d}:{s:02d}")

    def set_position(self, position):
        self.player.setPosition(position)

    def set_mark_in(self):
        if not self.video_path: return
        pos_ms = self.player.position()
        self.start_point = pos_ms / 1000.0
        self.input_start.setText(f"{self.start_point:.2f}")
        self.log(f"🚩 设定起点: {self.start_point:.2f} 秒")

    def set_mark_out(self):
        if not self.video_path: return
        pos_ms = self.player.position()
        self.end_point = pos_ms / 1000.0
        self.input_end.setText(f"{self.end_point:.2f}")
        self.log(f"🏁 设定终点: {self.end_point:.2f} 秒")

    def toggle_split_mode(self):
        if not self.video_path: return QMessageBox.warning(self, "提示", "请先选择视频")
        
        # [修复] 之前这里写成了 QSpinBox.getInt，修正为 QInputDialog.getInt
        num, ok = QInputDialog.getInt(self, "等分分割", "请输入要切成的段数:", 2, 2, 50, 1)
        if ok:
            self.start_worker('split', parts=num)

    def run_cut(self):
        if not self.video_path: return QMessageBox.warning(self, "提示", "请先选择视频")
        
        try:
            s = float(self.input_start.text())
            e = float(self.input_end.text())
        except:
            return QMessageBox.warning(self, "错误", "时间格式错误")
            
        if s >= e: return QMessageBox.warning(self, "错误", "起点必须小于终点")
        
        self.start_worker('cut', start=s, end=e)

    def start_worker(self, mode, **kwargs):
        self.btn_cut.setEnabled(False)
        self.btn_split.setEnabled(False)
        self.btn_close.setEnabled(False) # 正在处理时不允许关闭视频
        self.player.pause()
        
        self.worker = VideoWorker(mode, self.video_path, fast_mode=self.chk_fast.isChecked(), **kwargs)
        self.worker.log_signal.connect(self.log)
        self.worker.finish_signal.connect(self.on_worker_finished)
        self.worker.start()

    def on_worker_finished(self):
        """工作完成后恢复按钮"""
        self.btn_cut.setEnabled(True)
        self.btn_split.setEnabled(True)
        self.btn_close.setEnabled(True)

    def log(self, text):
        self.log_box.append(text)
        self.log_box.moveCursor(self.log_box.textCursor().End)

    def handle_errors(self):
        self.btn_play.setEnabled(False)
        self.log(f"播放器错误: {self.player.errorString()}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    gui = VideoSlicerUltra()
    sys.exit(app.exec_())