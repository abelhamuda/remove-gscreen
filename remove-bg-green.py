import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QFileDialog, QMessageBox
)
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt


def hex_to_hsv(hex_color, tolerance=20):
    """Convert HEX ke HSV + kasih toleransi range"""
    hex_color = hex_color.lstrip("#")
    r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    color_bgr = np.uint8([[[b, g, r]]])  # OpenCV pakai BGR
    hsv_color = cv2.cvtColor(color_bgr, cv2.COLOR_BGR2HSV)[0][0]

    lower = np.array([
        max(hsv_color[0] - tolerance, 0),
        max(hsv_color[1] - 80, 0),
        max(hsv_color[2] - 80, 0)
    ])
    upper = np.array([
        min(hsv_color[0] + tolerance, 179),
        min(hsv_color[1] + 80, 255),
        min(hsv_color[2] + 80, 255)
    ])
    return lower, upper


class GreenScreenApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GreenScreen Remover - #7ed957")
        self.setGeometry(200, 100, 1000, 600)

        self.image = None
        self.processed = None
        self.file_path = None

        # Label preview
        self.label_original = QLabel("Preview Original")
        self.label_original.setAlignment(Qt.AlignCenter)
        self.label_result = QLabel("Preview Hasil (GreenScreen Removed)")
        self.label_result.setAlignment(Qt.AlignCenter)

        # Tombol
        self.btn_upload = QPushButton("📂 Upload / Drag & Drop")
        self.btn_process = QPushButton("✨ Hapus GreenScreen")
        self.btn_save = QPushButton("💾 Simpan PNG")

        # Layout
        hbox = QHBoxLayout()
        hbox.addWidget(self.label_original)
        hbox.addWidget(self.label_result)

        vbox = QVBoxLayout()
        vbox.addWidget(self.btn_upload)
        vbox.addLayout(hbox)
        vbox.addWidget(self.btn_process)
        vbox.addWidget(self.btn_save)

        # Info/Petunjuk
        self.label_info = QLabel(
            "Petunjuk:\n"
            "- Pastikan background hijau sesuai palet #7ed957.\n"
            "- Resolusi foto tidak akan berubah.\n"
            "- Upload atau drag & drop file lalu tekan proses."
        )
        self.label_info.setAlignment(Qt.AlignCenter)
        vbox.addWidget(self.label_info)

        self.setLayout(vbox)

        # Events
        self.btn_upload.clicked.connect(self.load_image)
        self.btn_process.clicked.connect(self.remove_greenscreen)
        self.btn_save.clicked.connect(self.save_image)

        # Drag & drop enable
        self.setAcceptDrops(True)

    def load_image(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Pilih Gambar", "", "Images (*.png *.jpg *.jpeg)"
        )
        if file_name:
            self.file_path = file_name
            self.image = cv2.imread(file_name, cv2.IMREAD_UNCHANGED)
            self.show_image(self.image, self.label_original)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            self.file_path = event.mimeData().urls()[0].toLocalFile()
            self.image = cv2.imread(self.file_path, cv2.IMREAD_UNCHANGED)
            self.show_image(self.image, self.label_original)

    def show_image(self, img, label):
        # Preview dengan mempertahankan warna asli
        if img.shape[2] == 4:  # ada alpha
            if hasattr(QImage, "Format_BGRA8888"):
                qimg = QImage(img.data, img.shape[1], img.shape[0],
                              img.strides[0], QImage.Format_BGRA8888)
            else:  # fallback untuk PyQt5 lama
                qimg = QImage(img.data, img.shape[1], img.shape[0],
                              img.strides[0], QImage.Format_ARGB32)
        else:  # hanya BGR
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            qimg = QImage(rgb.data, rgb.shape[1], rgb.shape[0],
                          rgb.strides[0], QImage.Format_RGB888)

        pix = QPixmap.fromImage(qimg).scaled(400, 400, Qt.KeepAspectRatio)
        label.setPixmap(pix)

    def remove_greenscreen(self):
        if self.image is None:
            QMessageBox.warning(self, "Error", "Upload gambar dulu!")
            return

        # Pastikan gambar 3 channel (BGR) untuk proses HSV
        if self.image.shape[2] == 4:
            bgr = cv2.cvtColor(self.image, cv2.COLOR_BGRA2BGR)
        else:
            bgr = self.image

        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

        # Range dari hex #7ed957
        lower, upper = hex_to_hsv("#7ed957")

        mask = cv2.inRange(hsv, lower, upper)
        mask_inv = cv2.bitwise_not(mask)

        # Split BGR → tambahkan alpha
        b, g, r = cv2.split(bgr)
        alpha = mask_inv  # bagian hijau jadi transparan

        rgba = cv2.merge([b, g, r, alpha])

        self.processed = rgba
        self.show_image(rgba, self.label_result)

    def save_image(self):
        if self.processed is None:
            QMessageBox.warning(self, "Error", "Belum ada hasil untuk disimpan!")
            return

        save_path, _ = QFileDialog.getSaveFileName(
            self, "Simpan Gambar", "hasil.png", "PNG Files (*.png)"
        )
        if save_path:
            # langsung simpan PNG transparan
            cv2.imwrite(save_path, self.processed)
            QMessageBox.information(self, "Sukses", f"Gambar disimpan di {save_path}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = GreenScreenApp()
    window.show()
    sys.exit(app.exec_())