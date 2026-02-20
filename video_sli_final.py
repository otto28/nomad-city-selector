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
# 1. 后台工作线程 (保持修复后的稳定版本)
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
            
            # [修复] 路径标准化
            norm_file_path = os.path.normpath(self.file_path)
            
            # 获取视频信息
            with VideoFileClip(norm_file_path) as video:
                total_duration = video.duration
            
            dir_name = os.path.dirname(norm_file_path)
            file_name = os.path.basename(norm_file_path)
            name, ext = os.path.splitext(file_name)

            # --- 模式: 剪切 ---
            if self.mode == 'cut':
                start = self.kwargs.get('start', 0)
                end = self.kwargs.get('end', total_duration)
                
                if end > total_duration: end = total_duration

                output_path = os.path.join(dir_name, f"{name}_cut_{int(start)}-{int(end)}{ext}")
                output_path = os.path.normpath(output_path)
                
                self.log_signal.emit(f"✂️ 准备剪辑: {start:.2f}s -> {end:.2f}s")
                
                success = False

                # 1. 尝试极速模式
                if self.fast_mode:
                    try:
                        duration = end - start
                        cmd = [ffmpeg_binary, "-y", "-ss", str(start), "-i", norm_file_path, 
                               "-t", str(duration), "-c", "copy", output_path]
                        
                        creationflags = 0
                        if os.name == 'nt': creationflags = subprocess.CREATE_NO_WINDOW
                        
                        self.log_signal.emit("🚀 尝试极速模式 (流复制)...")
                        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, creationflags=creationflags)
                        success = True
                        self.log_signal.emit(f"✅ 极速剪辑成功: {output_path}")
                    except subprocess.CalledProcessError as e:
                        self.log_signal.emit(f"⚠️ 极速模式失败 (错误码 {e.returncode})，自动切换到兼容模式...")
                    except Exception as e:
                        self.log_signal.emit(f"⚠️ 极速模式异常: {str(e)}，自动切换到兼容模式...")

                # 2. 兼容模式 (重编码)
                if not success:
                    self.log_signal.emit("🐢 正在进行精确重编码 (速度较慢)...")
                    with VideoFileClip(norm_file_path) as video:
                        sub = video.subclipped(start, end)
                        sub.write_videofile(output_path, codec="libx264", audio_codec="aac", preset='ultrafast', logger=None)
                    self.log_signal.emit(f"✅ 兼容模式剪辑成功: {output_path}")

            # --- 模式: 等分 ---
            elif self.mode == 'split':
                parts = self.kwargs.get('parts', 2)
                part_duration = total_duration / parts
                self.log_signal.emit(f"🔪 正在切分为 {parts} 段...")

                for i in range(parts):
                    t_start = i * part_duration
                    cur_dur = part_duration
                    if i == parts - 1: cur_dur = total_duration - t_start
                    
                    output_path = os.path.join(dir_name, f"{name}_part{i+1}{ext}")
                    output_path = os.path.normpath(output_path)
                    
                    self.log_signal.emit(f"   -> 处理第 {i+1} 段 ({t_start:.1f}s 开始)...")
                    
                    success = False
                    if self.fast_mode:
                        try:
                            cmd = [ffmpeg_binary, "-y", "-ss", str(t_start), "-i", norm_file_path,
                                   "-t", str(cur_dur), "-c", "copy", output_path]
                            creationflags = 0
                            if os.name == 'nt': creationflags = subprocess.CREATE_NO_WINDOW
                            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, creationflags=creationflags)
                            success = True
                        except Exception:
                            self.log_signal.emit(f"      ⚠️ 极速模式失败，转为重编码...")
                    
                    if not success:
                        t_end = t_start + cur_dur
                        with VideoFileClip(norm_file_path) as video:
                            sub = video.subclipped(t_start, t_end)
                            sub.write_videofile(output_path, codec="libx264", audio_codec="aac", preset='ultrafast', logger=None)
                
                self.log_signal.emit("✅ 所有分割任务完成！")

        except Exception as e:
            self.log_signal.emit(f"❌ 严重错误: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            self.finish_signal.emit()

# ==========================================
# 2. 主界面 (增加快进快退功能)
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
        self.setWindowTitle('VideoSlicer Ultra - 智能增强版')
        self.resize(900, 750)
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
            /* 新增快进快退按钮样式 */
            QPushButton#SeekBtn { background-color: #4b6584; min-width: 40px; }
            QPushButton#SeekBtn:hover { background-color: #778ca3; }
            
            QSlider::groove:horizontal { height: 6px; background: #636e72; border-radius: 3px; }
            QSlider::handle:horizontal { width: 16px; margin: -5px 0; border-radius: 8px; background: #00cec9; }
            QLineEdit { background-color: #353b48; border: 1px solid #555; padding: 4px; color: #dfe6e9; }
        """)

        # === 主布局 ===
        main_layout = QVBoxLayout()
        
        # 1. 顶部：视频预览区
        self.video_frame = QFrame()
        self.video_frame.setObjectName("VideoArea")
        self.video_frame.setMinimumHeight(450)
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

        # 2. 播放控制条 (修改了这里)
        control_layout = QHBoxLayout()
        
        # [新增] 快退按钮
        self.btn_rewind = QPushButton("⏪ -5s")
        self.btn_rewind.setObjectName("SeekBtn")
        self.btn_rewind.clicked.connect(self.seek_backward)
        self.btn_rewind.setEnabled(False)
        control_layout.addWidget(self.btn_rewind)
        
        # 播放/暂停按钮
        self.btn_play = QPushButton()
        self.btn_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self.btn_play.clicked.connect(self.toggle_play)
        self.btn_play.setEnabled(False)
        control_layout.addWidget(self.btn_play)
        
        # [新增] 快进按钮
        self.btn_forward = QPushButton("+5s ⏩")
        self.btn_forward.setObjectName("SeekBtn")
        self.btn_forward.clicked.connect(self.seek_forward)
        self.btn_forward.setEnabled(False)
        control_layout.addWidget(self.btn_forward)
        
        # 进度条区域
        self.lbl_current = QLabel("00:00")
        self.slider = QSlider(Qt.Horizontal)
        self.slider.sliderMoved.connect(self.set_position)
        self.slider.sliderPressed.connect(self.player.pause)
        self.slider.sliderReleased.connect(self.player.play)
        self.lbl_total = QLabel("00:00")

        control_layout.addWidget(self.lbl_current)
        control_layout.addWidget(self.slider)
        control_layout.addWidget(self.lbl_total)
        main_layout.addLayout(control_layout)

        # 3. 剪辑控制区
        edit_layout = QHBoxLayout()
        edit_layout.setContentsMargins(0, 10, 0, 10)
        
        # 左侧
        self.btn_file = QPushButton("📂 打开视频")
        self.btn_file.clicked.connect(self.select_file)
        edit_layout.addWidget(self.btn_file)
        
        self.btn_close = QPushButton("✖ 关闭视频")
        self.btn_close.setObjectName("CloseBtn")
        self.btn_close.clicked.connect(self.close_video)
        self.btn_close.setEnabled(False)
        edit_layout.addWidget(self.btn_close)
        
        edit_layout.addStretch()

        # 中间打点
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
        
        # 右侧
        self.chk_fast = QCheckBox("⚡ 极速模式")
        self.chk_fast.setChecked(True)
        self.chk_fast.setToolTip("优先尝试流复制，失败后自动转为重编码")
        edit_layout.addWidget(self.chk_fast)

        main_layout.addLayout(edit_layout)

        # 4. 底部操作区
        action_layout = QHBoxLayout()
        
        self.btn_cut = QPushButton("✂️ 执行剪切")
        self.btn_cut.setObjectName("ActionBtn")
        self.btn_cut.setMinimumHeight(40)
        self.btn_cut.clicked.connect(self.run_cut)
        self.btn_cut.setEnabled(False)
        
        self.btn_split = QPushButton("🔪 分割模式")
        self.btn_split.setMinimumHeight(40)
        self.btn_split.clicked.connect(self.toggle_split_mode)
        self.btn_split.setEnabled(False)
        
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

    # === 事件处理 ===
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        if files:
            file_path = files[0]
            ext = os.path.splitext(file_path)[1].lower()
            if ext in ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']:
                self.load_video(file_path)
            else:
                self.log(f"❌ 不支持的文件格式: {ext}")

    # === 核心逻辑 ===
    def select_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, '选择视频', '', 'Video (*.mp4 *.avi *.mov *.mkv *.wmv)')
        if fname:
            self.load_video(fname)

    def load_video(self, file_path):
        self.video_path = file_path
        self.log(f"📂 加载视频: {file_path}")
        
        self.player.setMedia(QMediaContent(QUrl.fromLocalFile(file_path)))
        self.btn_play.setEnabled(True)
        self.player.play()
        self.player.pause()
        
        # 启用所有按钮
        self.btn_close.setEnabled(True)
        self.btn_cut.setEnabled(True)
        self.btn_split.setEnabled(True)
        self.btn_rewind.setEnabled(True) # [新增]
        self.btn_forward.setEnabled(True) # [新增]

    def close_video(self):
        self.player.stop()
        self.player.setMedia(QMediaContent())
        self.video_path = ""
        
        self.lbl_current.setText("00:00")
        self.lbl_total.setText("00:00")
        self.slider.setValue(0)
        self.slider.setRange(0, 0)
        self.input_start.setText("0.0")
        self.input_end.setText("0.0")
        
        # 禁用所有按钮
        self.btn_play.setEnabled(False)
        self.btn_close.setEnabled(False)
        self.btn_cut.setEnabled(False)
        self.btn_split.setEnabled(False)
        self.btn_rewind.setEnabled(False) # [新增]
        self.btn_forward.setEnabled(False) # [新增]
        self.btn_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        
        self.log("🚫 视频已关闭")
        self.update()

    def toggle_play(self):
        if self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()
            self.btn_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        else:
            self.player.play()
            self.btn_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))

    # [新增] 快退逻辑
    def seek_backward(self):
        if self.player.state() == QMediaPlayer.StoppedState: return
        pos = self.player.position()
        new_pos = max(0, pos - 5000) # 减去5000毫秒，且不小于0
        self.player.setPosition(new_pos)
        self.log("⏪ 后退 5s")

    # [新增] 快进逻辑
    def seek_forward(self):
        if self.player.state() == QMediaPlayer.StoppedState: return
        pos = self.player.position()
        new_pos = min(self.duration_ms, pos + 5000) # 加上5000毫秒，且不大于总时长
        self.player.setPosition(new_pos)
        self.log("⏩ 前进 5s")

    def media_duration_changed(self, duration):
        self.duration_ms = duration
        self.slider.setRange(0, duration)
        
        total_sec = duration // 1000
        m, s = divmod(total_sec, 60)
        self.lbl_total.setText(f"{m:02d}:{s:02d}")
        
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
        self.btn_close.setEnabled(False)
        self.player.pause()
        
        self.worker = VideoWorker(mode, self.video_path, fast_mode=self.chk_fast.isChecked(), **kwargs)
        self.worker.log_signal.connect(self.log)
        self.worker.finish_signal.connect(self.on_worker_finished)
        self.worker.start()

    def on_worker_finished(self):
        self.btn_cut.setEnabled(True)
        self.btn_split.setEnabled(True)
        self.btn_close.setEnabled(True)
        self.log("✨ 任务结束")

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