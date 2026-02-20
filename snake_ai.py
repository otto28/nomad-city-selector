import sys
import random
import os
from collections import deque
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QFrame, QListWidget)
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QPalette
from PyQt5.QtCore import QTimer, Qt, QPoint

# === 全局配置 ===
BLOCK_SIZE = 25    
BOARD_W = 32       
BOARD_H = 24       
SPEED = 70         

# === 赛博朋克配色 ===
COLOR_BG = QColor(20, 20, 30)        
COLOR_GRID = QColor(60, 60, 80)      # 调亮了一点网格，防止看不见
COLOR_WALL = QColor(0, 255, 255)     
COLOR_SNAKE_HEAD = QColor(0, 255, 128)
COLOR_SNAKE_BODY = QColor(0, 200, 100)
COLOR_FOOD = QColor(255, 50, 100)    
COLOR_TEXT = QColor(220, 220, 220)   
COLOR_ACCENT = QColor(0, 255, 255)   

class HighScoreManager:
    def __init__(self, filename="highscore.txt"):
        self.filename = filename
        self.scores = self.load_scores()

    def load_scores(self):
        if not os.path.exists(self.filename): return [0] * 5
        try:
            with open(self.filename, "r") as f:
                scores = [int(line.strip()) for line in f.readlines()]
            scores.sort(reverse=True)
            return scores[:5]
        except: return [0] * 5

    def save_score(self, new_score):
        self.scores.append(new_score)
        self.scores.sort(reverse=True)
        self.scores = self.scores[:5]
        try:
            with open(self.filename, "w") as f:
                for score in self.scores: f.write(f"{score}\n")
        except: pass

class SnakeGamePro(QWidget):
    def __init__(self):
        super().__init__()
        self.score_manager = HighScoreManager()
        self.initUI()
        
        # 初始化顺序修复
        self.reset_game() 
        self.set_manual_mode() 
        
    def initUI(self):
        self.setWindowTitle('Cyber Snake AI Pro')
        palette = QPalette()
        palette.setColor(QPalette.Window, COLOR_BG)
        palette.setColor(QPalette.WindowText, COLOR_TEXT)
        self.setPalette(palette)
        
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # === 左侧游戏区 ===
        self.game_frame = QFrame()
        self.game_frame.setFixedSize(BOARD_W * BLOCK_SIZE + 4, BOARD_H * BLOCK_SIZE + 4)
        
        # 🔴【核心修复】：将背景色改为 transparent (透明)，只保留边框
        # 这样主窗口上画的蛇就能透出来被看见了！
        self.game_frame.setStyleSheet(f"border: 2px solid {COLOR_WALL.name()}; background-color: transparent;")
        
        self.offset_x = self.game_frame.x() + 2
        self.offset_y = self.game_frame.y() + 2

        main_layout.addWidget(self.game_frame)

        # === 右侧侧边栏 ===
        sidebar_layout = QVBoxLayout()
        sidebar_layout.setSpacing(15)

        title_lbl = QLabel("CYBER SNAKE")
        title_lbl.setFont(QFont("Impact", 24, QFont.Bold))
        title_lbl.setStyleSheet(f"color: {COLOR_ACCENT.name()}; letter-spacing: 2px;")
        title_lbl.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(title_lbl)
        
        status_panel = QFrame()
        status_panel.setStyleSheet("background-color: #2a2a3a; border-radius: 10px; padding: 15px;")
        status_layout = QVBoxLayout(status_panel)

        self.lbl_score = QLabel("SCORE: 0")
        self.lbl_score.setFont(QFont("Arial Black", 18))
        self.lbl_score.setStyleSheet(f"color: {COLOR_FOOD.name()};")
        self.lbl_score.setAlignment(Qt.AlignCenter)

        self.lbl_status = QLabel("Ready")
        self.lbl_status.setFont(QFont("Consolas", 11))
        self.lbl_status.setStyleSheet(f"color: {COLOR_ACCENT.name()};")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        
        status_layout.addWidget(self.lbl_score)
        status_layout.addWidget(self.lbl_status)
        sidebar_layout.addWidget(status_panel)

        btn_layout = QVBoxLayout()
        btn_style = """
            QPushButton {
                background-color: #333; color: white; font-weight: bold; 
                border: 2px solid #555; border-radius: 8px; padding: 12px; font-size: 14px;
            }
            QPushButton:hover { background-color: #444; border-color: cyan; }
            QPushButton:pressed { background-color: #222; }
        """
        
        self.btn_manual = QPushButton("🎮 手动操控 (Manual)")
        self.btn_manual.setStyleSheet(btn_style)
        self.btn_manual.clicked.connect(self.set_manual_mode)
        
        self.btn_ai = QPushButton("🤖 AI 接管 (Auto BFS)")
        self.btn_ai.setStyleSheet(btn_style.replace("#555", "#6c5ce7"))
        self.btn_ai.clicked.connect(self.set_ai_mode)
        
        self.btn_restart = QPushButton("🔄 重置游戏 (Reset)")
        self.btn_restart.setStyleSheet(btn_style.replace("#555", "#d63031"))
        self.btn_restart.clicked.connect(self.reset_game)
        
        btn_layout.addWidget(self.btn_manual)
        btn_layout.addWidget(self.btn_ai)
        btn_layout.addWidget(self.btn_restart)
        sidebar_layout.addLayout(btn_layout)

        sidebar_layout.addSpacing(20)
        hs_label = QLabel("🏆 HIGH SCORES")
        hs_label.setFont(QFont("Arial", 12, QFont.Bold))
        hs_label.setStyleSheet(f"color: {COLOR_ACCENT.name()}; border-bottom: 2px solid {COLOR_ACCENT.name()};")
        sidebar_layout.addWidget(hs_label)

        self.highscore_list = QListWidget()
        self.highscore_list.setFixedHeight(150)
        self.highscore_list.setStyleSheet("""
            QListWidget { background-color: #2a2a3a; border: none; border-radius: 5px; font-family: Consolas; font-size: 14px; }
            QListWidget::item { padding: 5px; color: #ddd; }
        """)
        self.update_highscore_display()
        sidebar_layout.addWidget(self.highscore_list)
        
        sidebar_layout.addStretch()
        main_layout.addLayout(sidebar_layout)
        self.setLayout(main_layout)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.game_loop)
        self.timer.start(SPEED)
        self.setFocusPolicy(Qt.StrongFocus)

    def update_highscore_display(self):
        self.highscore_list.clear()
        for i, score in enumerate(self.score_manager.scores):
            medal = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"][i]
            item_text = f"{medal}  {score:03d} Pts"
            self.highscore_list.addItem(item_text)

    def reset_game(self):
        cx, cy = BOARD_W // 2, BOARD_H // 2
        self.snake = [QPoint(cx, cy), QPoint(cx, cy+1), QPoint(cx, cy+2)]
        self.direction = QPoint(0, -1)
        self.new_direction = QPoint(0, -1)
        self.food = self.spawn_food()
        self.is_game_over = False
        self.score = 0
        self.lbl_score.setText(f"SCORE: 0")
        
        if hasattr(self, 'ai_mode') and self.ai_mode:
             self.lbl_status.setText("Mode: AI (BFS Running...)")
        else:
             self.lbl_status.setText("Mode: Manual Control")
             self.setFocus()
        self.update()

    def spawn_food(self):
        while True:
            x = random.randint(0, BOARD_W - 1)
            y = random.randint(0, BOARD_H - 1)
            pos = QPoint(x, y)
            collides = False
            for body_part in self.snake:
                if body_part.x() == x and body_part.y() == y:
                    collides = True; break
            if not collides: return pos

    def set_manual_mode(self):
        self.ai_mode = False
        self.lbl_status.setText("Mode: Manual Control")
        self.lbl_status.setStyleSheet(f"color: {COLOR_ACCENT.name()};")
        if not self.is_game_over: self.setFocus()

    def set_ai_mode(self):
        self.ai_mode = True
        self.lbl_status.setText("Mode: AI (BFS Running...)")
        self.lbl_status.setStyleSheet("color: #6c5ce7;")
        self.setFocus()

    def keyPressEvent(self, event):
        if self.ai_mode or self.is_game_over: return
        key = event.key()
        if (key == Qt.Key_W or key == Qt.Key_Up) and self.direction.y() != 1:
            self.new_direction = QPoint(0, -1)
        elif (key == Qt.Key_S or key == Qt.Key_Down) and self.direction.y() != -1:
            self.new_direction = QPoint(0, 1)
        elif (key == Qt.Key_A or key == Qt.Key_Left) and self.direction.x() != 1:
            self.new_direction = QPoint(-1, 0)
        elif (key == Qt.Key_D or key == Qt.Key_Right) and self.direction.x() != -1:
            self.new_direction = QPoint(1, 0)

    def game_loop(self):
        if self.is_game_over: return
        if hasattr(self, 'ai_mode') and self.ai_mode: self.run_ai_logic()

        self.direction = self.new_direction
        head = self.snake[0]
        new_head = QPoint(head.x() + self.direction.x(), head.y() + self.direction.y())

        if (new_head.x() < 0 or new_head.x() >= BOARD_W or
            new_head.y() < 0 or new_head.y() >= BOARD_H or
            new_head in self.snake):
            self.game_over()
            return

        self.snake.insert(0, new_head)
        if new_head == self.food:
            self.score += 1
            self.lbl_score.setText(f"SCORE: {self.score}")
            self.food = self.spawn_food()
        else: self.snake.pop()
        self.update()

    def game_over(self):
        self.is_game_over = True
        self.lbl_status.setText("💀 GAME OVER! Press Reset.")
        self.lbl_status.setStyleSheet("color: red; font-weight: bold;")
        self.score_manager.save_score(self.score)
        self.update_highscore_display()

    def run_ai_logic(self):
        start = (self.snake[0].x(), self.snake[0].y())
        target = (self.food.x(), self.food.y())
        obstacles = set((p.x(), p.y()) for p in self.snake[:-1])
        queue = deque([[start]]); visited = {start}; path_found = []

        while queue:
            path = queue.popleft(); node = path[-1]
            if node == target: path_found = path; break
            
            x, y = node
            directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]; random.shuffle(directions)
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                if (0 <= nx < BOARD_W and 0 <= ny < BOARD_H and (nx, ny) not in obstacles and (nx, ny) not in visited):
                    visited.add((nx, ny)); new_path = list(path); new_path.append((nx, ny)); queue.append(new_path)
        
        if path_found and len(path_found) > 1:
            next_step = path_found[1]
            self.new_direction = QPoint(next_step[0] - start[0], next_step[1] - start[1])
        else:
            for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                 nx, ny = start[0] + dx, start[1] + dy
                 if (0 <= nx < BOARD_W and 0 <= ny < BOARD_H and (nx, ny) not in obstacles):
                     self.new_direction = QPoint(dx, dy); break

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 实时获取 frame 位置，防止窗口拖动时错位
        base_x = self.game_frame.x() + 2
        base_y = self.game_frame.y() + 2
        
        # 1. 手动画一个黑色背景 (因为 frame 透明了，我们得自己画背景，否则就是窗口颜色)
        painter.fillRect(base_x, base_y, BOARD_W * BLOCK_SIZE, BOARD_H * BLOCK_SIZE, QColor(10, 10, 15))

        # 2. 画网格
        pen = QPen(COLOR_GRID)
        pen.setWidth(1)
        painter.setPen(pen)
        for x in range(BOARD_W + 1):
            painter.drawLine(base_x + x * BLOCK_SIZE, base_y, base_x + x * BLOCK_SIZE, base_y + BOARD_H * BLOCK_SIZE)
        for y in range(BOARD_H + 1):
            painter.drawLine(base_x, base_y + y * BLOCK_SIZE, base_x + BOARD_W * BLOCK_SIZE, base_y + y * BLOCK_SIZE)
        
        # 3. 画食物
        painter.setPen(Qt.NoPen); painter.setBrush(COLOR_FOOD); painter.setOpacity(0.4)
        painter.drawEllipse(base_x + self.food.x()*BLOCK_SIZE, base_y + self.food.y()*BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
        painter.setOpacity(1.0); margin = 4
        painter.drawEllipse(base_x + self.food.x()*BLOCK_SIZE+margin, base_y + self.food.y()*BLOCK_SIZE+margin, BLOCK_SIZE-margin*2, BLOCK_SIZE-margin*2)

        # 4. 画蛇
        for index, point in enumerate(self.snake):
            if index == 0: color = COLOR_SNAKE_HEAD; margin = 1
            else: green = max(100, 255 - index * 5); color = QColor(0, green, 150); margin = 2
            painter.setBrush(color)
            painter.drawRoundedRect(base_x + point.x()*BLOCK_SIZE+margin, base_y + point.y()*BLOCK_SIZE+margin, BLOCK_SIZE-margin*2, BLOCK_SIZE-margin*2, 5, 5)
            if index == 0:
                painter.setBrush(QColor(255, 255, 0)); es = 4
                painter.drawEllipse(base_x + point.x()*BLOCK_SIZE+5, base_y + point.y()*BLOCK_SIZE+6, es, es)
                painter.drawEllipse(base_x + point.x()*BLOCK_SIZE+BLOCK_SIZE-5-es, base_y + point.y()*BLOCK_SIZE+6, es, es)

if __name__ == '__main__':
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    game = SnakeGamePro()
    game.show()
    sys.exit(app.exec_())