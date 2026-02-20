import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QTextEdit, QFileDialog, QTabWidget, QMessageBox)
from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtCore import Qt
from PIL import Image

class SteganoEngine:
    """
    隐写术核心引擎
    负责将文字转换为二进制并嵌入图片像素
    """
    def __init__(self):
        self.delimiter = "#####" # 结束符，告诉程序读到这里就停止

    def text_to_bin(self, text):
        """将文字转换成二进制字符串"""
        # 1. 加个后缀，方便解码时定位结束
        text = text + self.delimiter
        # 2. 每个字符转ascii -> 转8位二进制
        bits = ''.join([format(ord(c), '08b') for c in text])
        return bits

    def bin_to_text(self, bits):
        """将二进制字符串转换回文字"""
        all_bytes = [bits[i:i+8] for i in range(0, len(bits), 8)]
        decoded_text = ""
        for byte in all_bytes:
            decoded_text += chr(int(byte, 2))
            if decoded_text.endswith(self.delimiter):
                return decoded_text[:-len(self.delimiter)] # 去掉后缀
        return decoded_text

    def encode(self, image_path, secret_text, output_path):
        img = Image.open(image_path)
        img = img.convert('RGB') # 确保是RGB模式
        width, height = img.size
        pixels = list(img.getdata())

        binary_text = self.text_to_bin(secret_text)
        data_len = len(binary_text)

        # 检查图片够不够大
        if data_len > width * height * 3:
            raise ValueError(f"文字太长了！这张图装不下。\n需要 {data_len} 位，图片只有 {width * height * 3} 位容量。")

        new_pixels = []
        data_index = 0

        # === 核心逻辑：修改像素 ===
        for pixel in pixels:
            r, g, b = pixel
            new_pixel = [r, g, b]

            # 依次修改 R, G, B 的最后一位
            for i in range(3):
                if data_index < data_len:
                    # 这里的位运算：
                    # & ~1 (把最后一位变成0)
                    # | int(...) (把数据位填进去)
                    new_pixel[i] = (new_pixel[i] & ~1) | int(binary_text[data_index])
                    data_index += 1
            
            new_pixels.append(tuple(new_pixel))

        # 保存新图片
        new_img = Image.new(img.mode, img.size)
        new_img.putdata(new_pixels)
        new_img.save(output_path, "PNG") # 必须是PNG！

    def decode(self, image_path):
        img = Image.open(image_path)
        img = img.convert('RGB')
        pixels = list(img.getdata())

        binary_data = ""
        for pixel in pixels:
            for color in pixel:
                # 提取最后一位
                binary_data += str(color & 1)

        # 尝试转换回文字
        try:
            text = self.bin_to_text(binary_data)
            # 简单的校验：如果解出来的字太乱或者没找到结束符
            if self.delimiter not in text and len(text) > 1000: 
                 return "❌ 提取失败：图片中似乎没有隐藏信息，或者格式已被破坏（如被压缩为JPG）。"
            return text
        except:
            return "❌ 提取失败：非法的编码格式。"

class CyberSecretApp(QWidget):
    def __init__(self):
        super().__init__()
        self.engine = SteganoEngine()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('CyberSecret - 图片隐写术 v1.0')
        self.resize(600, 500)
        
        layout = QVBoxLayout()
        
        # 标题
        title = QLabel("🕵️‍♂️ CyberSecret 赛博密信")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # 选项卡
        tabs = QTabWidget()
        self.tab_encrypt = QWidget()
        self.tab_decrypt = QWidget()
        
        self.init_encrypt_tab()
        self.init_decrypt_tab()
        
        tabs.addTab(self.tab_encrypt, "🔒 加密 (藏入)")
        tabs.addTab(self.tab_decrypt, "🔓 解密 (提取)")
        layout.addWidget(tabs)

        self.setLayout(layout)
        self.show()

    def init_encrypt_tab(self):
        layout = QVBoxLayout()
        
        self.lbl_path_enc = QLabel("未选择图片...")
        self.lbl_path_enc.setStyleSheet("color: gray;")
        btn_load = QPushButton("📂 1. 选择原始图片")
        btn_load.clicked.connect(self.load_image_enc)
        
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("在此输入你想隐藏的秘密文字...")
        
        btn_save = QPushButton("💾 2. 生成密信图片 (Save as PNG)")
        btn_save.setStyleSheet("background-color: #0984e3; color: white; font-weight: bold; padding: 10px;")
        btn_save.clicked.connect(self.save_secret_image)

        layout.addWidget(btn_load)
        layout.addWidget(self.lbl_path_enc)
        layout.addWidget(self.text_input)
        layout.addWidget(btn_save)
        self.tab_encrypt.setLayout(layout)

    def init_decrypt_tab(self):
        layout = QVBoxLayout()
        
        self.lbl_path_dec = QLabel("未选择图片...")
        self.lbl_path_dec.setStyleSheet("color: gray;")
        btn_load = QPushButton("📂 1. 选择密信图片")
        btn_load.clicked.connect(self.load_image_dec)
        
        self.text_output = QTextEdit()
        self.text_output.setPlaceholderText("点击提取后，隐藏的文字会出现在这里...")
        self.text_output.setReadOnly(True)
        
        btn_extract = QPushButton("🔍 2. 提取隐藏信息")
        btn_extract.setStyleSheet("background-color: #00b894; color: white; font-weight: bold; padding: 10px;")
        btn_extract.clicked.connect(self.extract_secret)

        layout.addWidget(btn_load)
        layout.addWidget(self.lbl_path_dec)
        layout.addWidget(btn_extract)
        layout.addWidget(self.text_output)
        self.tab_decrypt.setLayout(layout)

    # --- 逻辑处理 ---
    def load_image_enc(self):
        fname, _ = QFileDialog.getOpenFileName(self, '选择图片', '', 'Images (*.png *.jpg *.jpeg *.bmp)')
        if fname:
            self.lbl_path_enc.setText(fname)
            self.current_img_enc = fname

    def save_secret_image(self):
        if not hasattr(self, 'current_img_enc'):
            QMessageBox.warning(self, "提示", "请先选择一张原始图片！")
            return
        
        text = self.text_input.toPlainText()
        if not text:
            QMessageBox.warning(self, "提示", "请输入要隐藏的文字！")
            return

        save_path, _ = QFileDialog.getSaveFileName(self, '保存密信', 'secret_image.png', 'PNG Images (*.png)')
        if save_path:
            try:
                self.engine.encode(self.current_img_enc, text, save_path)
                QMessageBox.information(self, "成功", f"密信已生成！\n保存在: {save_path}\n\n注意：请不要用微信直接发原图，可能会被压缩导致信息丢失。建议发文件或邮件。")
            except Exception as e:
                QMessageBox.critical(self, "错误", str(e))

    def load_image_dec(self):
        fname, _ = QFileDialog.getOpenFileName(self, '选择密信图片', '', 'Images (*.png)')
        if fname:
            self.lbl_path_dec.setText(fname)
            self.current_img_dec = fname

    def extract_secret(self):
        if not hasattr(self, 'current_img_dec'):
            QMessageBox.warning(self, "提示", "请先选择一张密信图片！")
            return
        
        try:
            secret = self.engine.decode(self.current_img_dec)
            self.text_output.setText(secret)
        except Exception as e:
            self.text_output.setText(f"解析出错: {str(e)}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    gui = CyberSecretApp()
    sys.exit(app.exec_())